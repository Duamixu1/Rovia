#pragma once
#include <stdint.h>
#include <stdbool.h>

// HRV 指标（每秒更新一次）
typedef struct {
    float bpm;          // 心率
    float rmssd;        // ms，副交感指标
    float sdnn;         // ms
    uint8_t focus;      // 0–100 专注度评分
    bool valid;         // 数据是否有效（需要至少 6 个心跳）
} hrv_metrics_t;

// 初始化传感器，sda/scl 为 GPIO 编号
bool max30102_init(int sda, int scl);

// 获取最新 HRV 指标（由后台任务持续更新）
hrv_metrics_t max30102_get_metrics(void);

// 启动后台采样任务（在 app_main 里调用一次）
void max30102_start_task(void);
