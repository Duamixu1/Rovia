#include "max30102.h"
#include <string.h>
#include <math.h>
#include <stdlib.h>
#include "driver/i2c.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include "esp_log.h"

static const char *TAG = "max30102";

// ── 寄存器 ─────────────────────────────────────────────────
#define MAX30102_ADDR       0x57
#define MAX30102_PORT       I2C_NUM_0
#define MAX30102_FREQ       400000

#define REG_FIFO_WR_PTR     0x04
#define REG_OVF_COUNTER     0x05
#define REG_FIFO_RD_PTR     0x06
#define REG_FIFO_DATA       0x07
#define REG_FIFO_CONFIG     0x08
#define REG_MODE_CONFIG     0x09
#define REG_SPO2_CONFIG     0x0A
#define REG_LED1_PA         0x0C
#define REG_PART_ID         0xFF

// ── 算法参数 ────────────────────────────────────────────────
#define SAMPLE_RATE_HZ      100
#define IBI_BUF_SIZE        30      // 保留最近 30 个心跳间期
#define MIN_PEAK_DIST_MS    333     // 最高 180 BPM
#define MA_LEN              8       // 移动平均窗口（基线）
#define PEAK_RATIO          1.3f    // 峰值 = 基线 * 1.3

// ── 全局状态 ────────────────────────────────────────────────
static SemaphoreHandle_t s_mutex;
static hrv_metrics_t     s_metrics;

// ── I2C 底层 ────────────────────────────────────────────────
static esp_err_t write_reg(uint8_t reg, uint8_t val)
{
    uint8_t buf[2] = {reg, val};
    return i2c_master_write_to_device(MAX30102_PORT, MAX30102_ADDR,
                                      buf, 2, pdMS_TO_TICKS(50));
}

static esp_err_t read_reg(uint8_t reg, uint8_t *out, size_t len)
{
    return i2c_master_write_read_device(MAX30102_PORT, MAX30102_ADDR,
                                        &reg, 1, out, len, pdMS_TO_TICKS(50));
}

static uint32_t read_sample(void)
{
    uint8_t buf[3];
    uint8_t reg = REG_FIFO_DATA;
    if (i2c_master_write_read_device(MAX30102_PORT, MAX30102_ADDR,
                                     &reg, 1, buf, 3, pdMS_TO_TICKS(50)) != ESP_OK)
        return 0;
    return ((uint32_t)(buf[0] & 0x03) << 16) |
           ((uint32_t)buf[1] << 8) | buf[2];
}

// ── 传感器初始化 ────────────────────────────────────────────
bool max30102_init(int sda, int scl)
{
    i2c_driver_delete(MAX30102_PORT);
    i2c_config_t cfg = {
        .mode             = I2C_MODE_MASTER,
        .sda_io_num       = sda,
        .scl_io_num       = scl,
        .sda_pullup_en    = GPIO_PULLUP_ENABLE,
        .scl_pullup_en    = GPIO_PULLUP_ENABLE,
        .master.clk_speed = MAX30102_FREQ,
    };
    if (i2c_param_config(MAX30102_PORT, &cfg) != ESP_OK) return false;
    if (i2c_driver_install(MAX30102_PORT, cfg.mode, 0, 0, 0) != ESP_OK) return false;

    uint8_t id = 0;
    if (read_reg(REG_PART_ID, &id, 1) != ESP_OK || id != 0x15) {
        ESP_LOGE(TAG, "Part ID mismatch: 0x%02X", id);
        return false;
    }
    write_reg(REG_MODE_CONFIG, 0x40);   // 软复位
    vTaskDelay(pdMS_TO_TICKS(10));
    write_reg(REG_MODE_CONFIG, 0x02);   // 心率模式
    write_reg(REG_SPO2_CONFIG, 0x27);   // 100Hz, 411μs, 4096 量程
    write_reg(REG_LED1_PA,     0x24);   // 红光 ~7mA
    write_reg(REG_FIFO_CONFIG, 0x4F);   // 4 样本均值，rollover
    write_reg(REG_FIFO_WR_PTR, 0x00);
    write_reg(REG_OVF_COUNTER, 0x00);
    write_reg(REG_FIFO_RD_PTR, 0x00);
    ESP_LOGI(TAG, "MAX30102 init OK");
    return true;
}

// ── HRV 计算（从 IBI 数组）─────────────────────────────────
static hrv_metrics_t compute_hrv(float *ibis, int n)
{
    hrv_metrics_t m = {0};
    if (n < 4) return m;

    float sum = 0;
    for (int i = 0; i < n; i++) sum += ibis[i];
    float mean = sum / n;
    m.bpm = 60000.0f / mean;

    float sq = 0;
    for (int i = 0; i < n; i++) { float d = ibis[i] - mean; sq += d*d; }
    m.sdnn = sqrtf(sq / n);

    float rq = 0;
    for (int i = 0; i < n-1; i++) { float d = ibis[i+1]-ibis[i]; rq += d*d; }
    m.rmssd = sqrtf(rq / (n-1));

    // 专注度评分
    float hr_s  = (m.bpm  >= 68 && m.bpm  <= 85) ? 1.0f :
                  (m.bpm  <  68) ? (m.bpm -60)/8.0f :
                                   (95-m.bpm)/10.0f;
    float rv_s  = (m.rmssd >= 20 && m.rmssd <= 45) ? 1.0f :
                  (m.rmssd <  20) ? (m.rmssd-10)/10.0f :
                                    (80-m.rmssd)/35.0f;
    if (hr_s < 0.0f) hr_s = 0.0f;
    if (hr_s > 1.0f) hr_s = 1.0f;
    if (rv_s < 0.0f) rv_s = 0.0f;
    if (rv_s > 1.0f) rv_s = 1.0f;
    m.focus = (uint8_t)((hr_s * 0.4f + rv_s * 0.6f) * 100.0f);
    m.valid = true;
    return m;
}

// ── 后台采样任务 ────────────────────────────────────────────
static void sensor_task(void *arg)
{
    // 移动平均基线缓冲
    uint32_t ma_buf[MA_LEN] = {0};
    int      ma_idx = 0;
    uint32_t ma_sum = 0;
    bool     ma_full = false;

    // IBI 环形缓冲
    float    ibi_buf[IBI_BUF_SIZE];
    int      ibi_cnt = 0;

    // 峰值检测状态
    uint32_t last_peak_tick = 0;
    uint32_t prev    = 0, prev2 = 0;
    bool     in_peak = false;

    // 预热
    vTaskDelay(pdMS_TO_TICKS(1000));

    while (1) {
        // 读 FIFO 中可用的样本
        uint8_t wr, rd;
        read_reg(REG_FIFO_WR_PTR, &wr, 1);
        read_reg(REG_FIFO_RD_PTR, &rd, 1);
        int avail = (int)(wr - rd) & 0x1F;

        for (int i = 0; i < avail; i++) {
            uint32_t val = read_sample();

            // 更新移动平均基线
            ma_sum -= ma_buf[ma_idx];
            ma_buf[ma_idx] = val;
            ma_sum += val;
            ma_idx = (ma_idx + 1) % MA_LEN;
            if (ma_idx == 0) ma_full = true;

            if (!ma_full) { prev2 = prev; prev = val; continue; }

            uint32_t baseline  = ma_sum / MA_LEN;
            uint32_t threshold = (uint32_t)(baseline * PEAK_RATIO);
            uint32_t now_tick  = xTaskGetTickCount();

            // 局部极大值 + 阈值 + 最小间距
            bool is_local_max = (prev > prev2 && prev > val);
            bool above_thr    = (prev > threshold);
            uint32_t dist_ms  = (now_tick - last_peak_tick) * portTICK_PERIOD_MS;

            if (is_local_max && above_thr && !in_peak &&
                (last_peak_tick == 0 || dist_ms >= MIN_PEAK_DIST_MS)) {

                if (last_peak_tick != 0) {
                    float ibi = (float)dist_ms;
                    // 合理范围：300–2000ms（30–200 BPM）
                    if (ibi >= 300.0f && ibi <= 2000.0f) {
                        ibi_buf[ibi_cnt % IBI_BUF_SIZE] = ibi;
                        ibi_cnt++;

                        // 每 5 个新心跳更新一次 HRV
                        if (ibi_cnt >= 4 && ibi_cnt % 5 == 0) {
                            int n = (ibi_cnt < IBI_BUF_SIZE) ? ibi_cnt : IBI_BUF_SIZE;
                            // 取最近 n 个 IBI（按顺序）
                            float tmp[IBI_BUF_SIZE];
                            int start = (ibi_cnt >= IBI_BUF_SIZE) ?
                                        (ibi_cnt % IBI_BUF_SIZE) : 0;
                            for (int j = 0; j < n; j++)
                                tmp[j] = ibi_buf[(start + j) % IBI_BUF_SIZE];

                            hrv_metrics_t m = compute_hrv(tmp, n);
                            xSemaphoreTake(s_mutex, portMAX_DELAY);
                            s_metrics = m;
                            xSemaphoreGive(s_mutex);
                            ESP_LOGI(TAG, "BPM=%.1f RMSSD=%.1f Focus=%d",
                                     m.bpm, m.rmssd, m.focus);
                        }
                    }
                }
                last_peak_tick = now_tick;
                in_peak = true;
            }
            if (prev < (uint32_t)(baseline * 1.1f)) in_peak = false;

            prev2 = prev;
            prev  = val;
        }

        vTaskDelay(pdMS_TO_TICKS(10)); // 10ms 轮询
    }
}

// ── 公开接口 ────────────────────────────────────────────────
hrv_metrics_t max30102_get_metrics(void)
{
    hrv_metrics_t m;
    xSemaphoreTake(s_mutex, portMAX_DELAY);
    m = s_metrics;
    xSemaphoreGive(s_mutex);
    return m;
}

void max30102_start_task(void)
{
    s_mutex = xSemaphoreCreateMutex();
    memset(&s_metrics, 0, sizeof(s_metrics));
    xTaskCreate(sensor_task, "max30102", 4096, NULL, 5, NULL);
}
