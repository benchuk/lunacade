#ifndef LUNACADE_BOARD_PINS_H
#define LUNACADE_BOARD_PINS_H

/**
 * LUNACADE Rev 0.1 Pinout (Matches hardware/PINOUT.md 100%)
 * MCU: ESP32-S3-WROOM-1-N16R8 (16 MB Flash, 8 MB Octal PSRAM)
 * NOTE: GPIO35, GPIO36, GPIO37 are strictly unused (Octal PSRAM internal).
 */

/* --- Analog Inputs (ALL on ADC1 — zero WiFi/ADC2 conflict) --- */
#define PIN_STICK_LX       1   /* ADC1_CH0 */
#define PIN_STICK_LY       2   /* ADC1_CH1 */
#define PIN_STICK_RX       4   /* ADC1_CH3 */
#define PIN_STICK_RY       5   /* ADC1_CH4 */
#define PIN_VBATT_ADC      6   /* ADC1_CH5 (100k/100k divider) */

/* --- Lid Hall-Effect Sensor (DRV5032, RTC wake capable) --- */
#define PIN_HALL_LID       7

/* --- Shared I2C Bus (PCA9555 @ 0x20 + TSC2007 @ 0x48) --- */
#define PIN_I2C_SDA        8
#define PIN_I2C_SCL        9
#define PIN_IO_INT         10  /* PCA9555 active-low INT (RTC_GPIO10) */
#define I2C_ADDR_PCA9555   0x20
#define I2C_ADDR_TSC2007   0x48

/* --- Top 3.5" 480x320 ST7796S (8-bit Parallel i80 via 24-pin FFC) --- */
#define PIN_TOP_D0         12
#define PIN_TOP_D1         13
#define PIN_TOP_D2         14
#define PIN_TOP_D3         15
#define PIN_TOP_D4         16
#define PIN_TOP_D5         17
#define PIN_TOP_D6         18
#define PIN_TOP_D7         21
#define PIN_TOP_WR         38  /* 20 MHz write strobe (shielded on FFC) */
#define PIN_TOP_DC         39
#define PIN_TOP_BL_PWM     41  /* Drives AO3400A on top adapter */
/* TOP_LCD_CS = PCA9555 P1_6, shared LCD_RST = PCA9555 P1_7 */

/* --- Bottom 3.2" 320x240 ILI9341 + microSD (Shared SPI3) --- */
#define PIN_BOT_CS         3
#define PIN_BOT_DC         11
#define PIN_SD_CS          40
#define PIN_SPI_SCK        42
#define PIN_BOT_BL_PWM     45  /* Strapping pin: 10k pull-down LOW */
#define PIN_SPI_MOSI       47
#define PIN_SPI_MISO       48

/* --- I2S Audio (MAX98357A Class-D Amplifier) --- */
#define PIN_I2S_BCLK       43
#define PIN_I2S_LRCLK      44
#define PIN_I2S_DOUT       46  /* Strapping pin: 10k pull-down LOW */

/* --- Native USB-C OTG --- */
#define PIN_USB_DN         19
#define PIN_USB_DP         20

/* --- PCA9555 Port Bit Masks --- */
#define PCA_P1_TOUCH_INT   (1u << 13) /* P1_5 */
#define PCA_P1_TOP_LCD_CS  (1u << 14) /* P1_6 (active-low output) */
#define PCA_P1_LCD_RST     (1u << 15) /* P1_7 (active-low output) */

#endif /* LUNACADE_BOARD_PINS_H */
