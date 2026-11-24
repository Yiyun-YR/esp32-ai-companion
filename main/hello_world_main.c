/*
 * SPDX-FileCopyrightText: 2010-2022 Espressif Systems (Shanghai) CO LTD
 *
 * SPDX-License-Identifier: CC0-1.0
 */

#include <stdio.h>
#include "driver/gpio.h"
#include "esp_err.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define BUTTON_GPIO GPIO_NUM_14
#define BUTTON_DEBOUNCE_MS 30
#define BUTTON_POLL_MS 10

void app_main(void)
{
    const gpio_config_t button_config = {
        .pin_bit_mask = 1ULL << BUTTON_GPIO,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&button_config));

    /* Use the startup level as the initial state; only report later changes. */
    int stable_level = gpio_get_level(BUTTON_GPIO);
    int last_level = stable_level;
    TickType_t last_change_tick = xTaskGetTickCount();
    const TickType_t debounce_ticks = pdMS_TO_TICKS(BUTTON_DEBOUNCE_MS);

    printf("Button ready on GPIO14\n");

    while (1) {
        vTaskDelay(pdMS_TO_TICKS(BUTTON_POLL_MS));

        int level = gpio_get_level(BUTTON_GPIO);
        TickType_t now = xTaskGetTickCount();

        /* Restart the debounce interval whenever the sampled level changes. */
        if (level != last_level) {
            last_level = level;
            last_change_tick = now;
        }

        if (level != stable_level &&
            (TickType_t)(now - last_change_tick) >= debounce_ticks) {
            stable_level = level;
            printf("%s\n", stable_level == 0 ? "Button pressed" : "Button released");
        }
    }
}
