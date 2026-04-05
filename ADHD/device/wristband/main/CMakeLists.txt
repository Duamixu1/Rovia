idf_component_register(
    SRCS
        "main.c"
        "max30102.c"
        "ble_hrv.c"
    INCLUDE_DIRS "."
    REQUIRES
        driver
        nvs_flash
        bt
        freertos
)

target_link_libraries(${COMPONENT_LIB} PRIVATE m)
