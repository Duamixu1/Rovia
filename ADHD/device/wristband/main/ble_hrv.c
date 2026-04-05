#include "ble_hrv.h"
#include <string.h>
#include <stdbool.h>
#include "esp_log.h"
#include "nvs_flash.h"
#include "nimble/nimble_port.h"
#include "nimble/nimble_port_freertos.h"
#include "host/ble_hs.h"
#include "host/util/util.h"
#include "services/gap/ble_svc_gap.h"
#include "services/gatt/ble_svc_gatt.h"

static const char *TAG = "ble_hrv";

// ── UUID 定义 ───────────────────────────────────────────────
// Service:        4fafc201-1fb5-459e-8fcc-c5c9c331914b
// Characteristic: beb5483e-36e1-4688-b7f5-ea07361b26a8
static const ble_uuid128_t svc_uuid = BLE_UUID128_INIT(
    0x4b,0x91,0x31,0xc3, 0xc9,0xc5, 0xcc,0x8f,
    0xce,0x59, 0xb5,0x1f, 0x01,0xc2,0xaf,0x4f
);
static const ble_uuid128_t chr_uuid = BLE_UUID128_INIT(
    0xa8,0x26,0x1b,0x36, 0x07,0xea, 0xf5,0xb7,
    0x88,0x46, 0xe1,0x36, 0x3e,0x48,0xb5,0xbe
);

// ── 状态 ───────────────────────────────────────────────────
static uint16_t s_conn_handle = BLE_HS_CONN_HANDLE_NONE;
static uint16_t s_chr_val_handle;
static char     s_adv_name[32];

// ── GATT 特征值回调 ─────────────────────────────────────────
static int hrv_chr_access(uint16_t conn_handle, uint16_t attr_handle,
                           struct ble_gatt_access_ctxt *ctxt, void *arg)
{
    if (ctxt->op == BLE_GATT_ACCESS_OP_READ_CHR) {
        // App 主动读取时返回空串（数据通过 Notify 推送）
        os_mbuf_append(ctxt->om, "", 0);
        return 0;
    }
    return BLE_ATT_ERR_UNLIKELY;
}

// ── GATT 服务定义 ───────────────────────────────────────────
static const struct ble_gatt_svc_def s_gatt_svcs[] = {
    {
        .type = BLE_GATT_SVC_TYPE_PRIMARY,
        .uuid = &svc_uuid.u,
        .characteristics = (struct ble_gatt_chr_def[]) {
            {
                .uuid       = &chr_uuid.u,
                .access_cb  = hrv_chr_access,
                .val_handle = &s_chr_val_handle,
                .flags      = BLE_GATT_CHR_F_READ |
                              BLE_GATT_CHR_F_NOTIFY,
            },
            { 0 }
        },
    },
    { 0 }
};

// ── GAP 事件回调 ────────────────────────────────────────────
static int gap_event(struct ble_gap_event *event, void *arg)
{
    switch (event->type) {
    case BLE_GAP_EVENT_CONNECT:
        if (event->connect.status == 0) {
            s_conn_handle = event->connect.conn_handle;
            ESP_LOGI(TAG, "App 已连接 handle=%d", s_conn_handle);
        } else {
            s_conn_handle = BLE_HS_CONN_HANDLE_NONE;
            // 重新广播
            ble_hrv_init(s_adv_name);
        }
        break;
    case BLE_GAP_EVENT_DISCONNECT:
        ESP_LOGI(TAG, "App 已断开，重新广播...");
        s_conn_handle = BLE_HS_CONN_HANDLE_NONE;
        ble_hrv_init(s_adv_name);
        break;
    case BLE_GAP_EVENT_ADV_COMPLETE:
        ble_hrv_init(s_adv_name);
        break;
    default:
        break;
    }
    return 0;
}

// ── 开始广播 ────────────────────────────────────────────────
static void start_advertising(void)
{
    struct ble_gap_adv_params adv_params = {0};
    adv_params.conn_mode = BLE_GAP_CONN_MODE_UND;
    adv_params.disc_mode = BLE_GAP_DISC_MODE_GEN;

    struct ble_hs_adv_fields fields = {0};
    fields.flags                = BLE_HS_ADV_F_DISC_GEN | BLE_HS_ADV_F_BREDR_UNSUP;
    fields.name                 = (uint8_t *)s_adv_name;
    fields.name_len             = strlen(s_adv_name);
    fields.name_is_complete     = 1;

    ble_gap_adv_set_fields(&fields);
    ble_gap_adv_start(BLE_OWN_ADDR_PUBLIC, NULL, BLE_HS_FOREVER,
                      &adv_params, gap_event, NULL);
    ESP_LOGI(TAG, "BLE 广播中: %s", s_adv_name);
}

// ── NimBLE 就绪回调 ─────────────────────────────────────────
static void on_sync(void)
{
    ble_addr_t addr;
    ble_hs_id_infer_auto(0, &addr.type);
    start_advertising();
}

static void on_reset(int reason)
{
    ESP_LOGE(TAG, "BLE reset: %d", reason);
}

static void nimble_host_task(void *arg)
{
    nimble_port_run();
    nimble_port_freertos_deinit();
}

// ── 公开接口 ────────────────────────────────────────────────
void ble_hrv_init(const char *device_name)
{
    static bool initialized = false;
    strncpy(s_adv_name, device_name, sizeof(s_adv_name) - 1);

    if (!initialized) {
        nimble_port_init();
        ble_svc_gap_init();
        ble_svc_gatt_init();
        ble_gatts_count_cfg(s_gatt_svcs);
        ble_gatts_add_svcs(s_gatt_svcs);
        ble_svc_gap_device_name_set(s_adv_name);
        ble_hs_cfg.sync_cb  = on_sync;
        ble_hs_cfg.reset_cb = on_reset;
        nimble_port_freertos_init(nimble_host_task);
        initialized = true;
    } else {
        start_advertising();
    }
}

void ble_hrv_notify(const char *payload)
{
    if (s_conn_handle == BLE_HS_CONN_HANDLE_NONE) return;

    struct os_mbuf *om = ble_hs_mbuf_from_flat(payload, strlen(payload));
    if (!om) return;
    int rc = ble_gatts_notify_custom(s_conn_handle, s_chr_val_handle, om);
    if (rc != 0) {
        ESP_LOGW(TAG, "notify 失败: %d", rc);
    }
}

bool ble_hrv_connected(void)
{
    return s_conn_handle != BLE_HS_CONN_HANDLE_NONE;
}
