#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs_flash.h"
#include "esp_log.h"
#include "max30102.h"
#include "ble_hrv.h"

static const char *TAG = "main";

// MAX30102 接在 GPIO 2 (SDA) 和 GPIO 3 (SCL)
#define SDA_PIN 2
#define SCL_PIN 3

// 每 1 秒通过 BLE 推一次数据
#define NOTIFY_INTERVAL_MS 1000

static void notify_task(void *arg)
{
    char buf[128];

    while (1) {
        vTaskDelay(pdMS_TO_TICKS(NOTIFY_INTERVAL_MS));

        if (!ble_hrv_connected()) continue;

        hrv_metrics_t m = max30102_get_metrics();

        if (m.valid) {
            snprintf(buf, sizeof(buf),
                     "{\"bpm\":%.1f,\"rmssd\":%.1f,\"sdnn\":%.1f,\"focus\":%d}",
                     m.bpm, m.rmssd, m.sdnn, m.focus);
        } else {
            // 传感器还在预热，发送状态
            snprintf(buf, sizeof(buf), "{\"status\":\"warming_up\"}");
        }

        ble_hrv_notify(buf);
        ESP_LOGI(TAG, "→ BLE: %s", buf);
    }
}

void app_main(void)
{
    // NVS（BLE 需要）
    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES ||
        err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        nvs_flash_init();
    }

    // 初始化 MAX30102
    if (!max30102_init(SDA_PIN, SCL_PIN)) {
        ESP_LOGE(TAG, "MAX30102 初始化失败，检查接线");
        // 不退出，BLE 仍然启动，方便调试
    } else {
        max30102_start_task();
    }

    // 启动 BLE GATT Server
    ble_hrv_init("ZhiYa-Wristband");

    // 启动 BLE 推送任务
    xTaskCreate(notify_task, "notify", 4096, NULL, 4, NULL);

    ESP_LOGI(TAG, "系统启动完成");
}
