# LUNACADE Pinout Specification (Rev 0.2)

MCU: **ESP32-S3-WROOM-1-N16R8** (16 MB Quad Flash, 8 MB Octal PSRAM).

## Critical Hardware Constraints Enforced
1. **Octal PSRAM Reserved Pins:** `GPIO35`, `GPIO36`, and `GPIO37` (plus internal `GPIO33–34`) are **strictly unused** because the N16R8 module uses them internally for Octal PSRAM.
2. **WiFi + ADC2 Conflict Avoided:** All 5 analog inputs (4 joystick axes + battery voltage divider) use **ADC1** (`GPIO1, 2, 4, 5, 6`). Zero ADC2 pins are used for analog reads.
3. **Strapping Pins Respected:**
   - `GPIO0`: 10 kΩ pull-up + BOOT tact switch to GND.
   - `GPIO45`: 10 kΩ pull-down (drives `BOT_BL_PWM` gate; stays LOW at boot → VDD_SPI = 3.3 V).
   - `GPIO46`: 10 kΩ pull-down (drives `I2S_DOUT` to MAX98357A DIN; stays LOW at boot).

---

## 1. ESP32-S3-WROOM-1-N16R8 GPIO Map

| GPIO | Module Pin | Net Name | Function / Peripheral | Notes |
|---|---:|---|---|---|
| `GPIO0` | 27 | `BTN_BOOT` | Boot / Recovery button | Strapping pin, 10 kΩ pull-up + tact switch to GND |
| `GPIO1` | 39 | `STICK_LX` | Left Analog Stick X | `ADC1_CH0` |
| `GPIO2` | 38 | `STICK_LY` | Left Analog Stick Y | `ADC1_CH1` |
| `GPIO3` | 15 | `BOT_CS` | Bottom LCD SPI Chip Select | 10 kΩ pull-up (deselected at boot) |
| `GPIO4` | 4 | `STICK_RX` | Right Analog Stick X | `ADC1_CH3` |
| `GPIO5` | 5 | `STICK_RY` | Right Analog Stick Y | `ADC1_CH4` |
| `GPIO6` | 6 | `VBATT_ADC` | Battery voltage sense | `ADC1_CH5`, 100 kΩ / 100 kΩ divider + 100 nF cap |
| `GPIO7` | 7 | `HALL_LID` | Lid Hall-effect sensor (`DRV5032`) | `RTC_GPIO7` — deep-sleep wake on lid open |
| `GPIO8` | 12 | `I2C_SDA` | Shared I2C Data | 4.7 kΩ pull-up to 3V3 (PCA9555 + TSC2007) |
| `GPIO9` | 17 | `I2C_SCL` | Shared I2C Clock | 4.7 kΩ pull-up to 3V3 (PCA9555 + TSC2007) |
| `GPIO10` | 18 | `IO_INT` | `PCA9555` Interrupt (active-low) | `RTC_GPIO10` — wakes CPU on any button or touch |
| `GPIO11` | 19 | `BOT_DC` | Bottom LCD Data/Command | SPI3 control |
| `GPIO12` | 20 | `MCU_TOP_D0` → `R22 (47Ω)` → `TOP_D0` | Top LCD i80 Data 0 | Via 47Ω (`C23182`) + 24-pin FFC |
| `GPIO13` | 21 | `TOP_D1` | Top LCD i80 Data 1 | Via 24-pin FFC |
| `GPIO14` | 22 | `TOP_D2` | Top LCD i80 Data 2 | Via 24-pin FFC |
| `GPIO15` | 8 | `TOP_D3` | Top LCD i80 Data 3 | Via 24-pin FFC |
| `GPIO16` | 9 | `TOP_D4` | Top LCD i80 Data 4 | Via 24-pin FFC |
| `GPIO17` | 10 | `TOP_D5` | Top LCD i80 Data 5 | Via 24-pin FFC |
| `GPIO18` | 11 | `TOP_D6` | Top LCD i80 Data 6 | Via 24-pin FFC |
| `GPIO19` | 13 | `USB_D-` | Native USB 1.1 OTG D− | Via `USBLC6-2SC6` ESD |
| `GPIO20` | 14 | `USB_D+` | Native USB 1.1 OTG D+ | Via `USBLC6-2SC6` ESD |
| `GPIO21` | 23 | `TOP_D7` | Top LCD i80 Data 7 | Via 24-pin FFC |
| `GPIO35–37` | 28–30 | **NC (RESERVED)** | **Octal PSRAM internal** | **DO NOT CONNECT** |
| `GPIO38` | 31 | `MCU_TOP_WR` → `R30 (47Ω)` → `TOP_WR` | Top LCD i80 Write Strobe (20 MHz) | 47Ω (`C23182`) damped; shielded by GND on FFC pins 14 & 16 |
| `GPIO39` | 32 | `MCU_TOP_DC` → `R31 (47Ω)` → `TOP_DC` | Top LCD i80 Data/Command | 47Ω (`C23182`) damped; via 24-pin FFC |
| `GPIO40` | 33 | `SD_CS` | microSD SPI Chip Select | 10 kΩ pull-up |
| `GPIO41` | 34 | `TOP_BL_PWM` | Top LCD Backlight PWM | Drives `AO3400A` on top adapter, 10 kΩ pull-down |
| `GPIO42` | 35 | `SPI_SCK` | Shared SPI3 Clock | Bottom LCD + microSD |
| `GPIO43` | 37 | `I2S_BCLK` | Audio I2S Bit Clock | To `MAX98357A` BCLK |
| `GPIO44` | 36 | `I2S_LRCLK` | Audio I2S Word Select | To `MAX98357A` LRC |
| `GPIO45` | 26 | `BOT_BL_PWM` | Bottom LCD Backlight PWM | Strapping LOW (10 kΩ pull-down to GND) |
| `GPIO46` | 16 | `I2S_DOUT` | Audio I2S Data Out | Strapping LOW (10 kΩ pull-down), to `MAX98357A` DIN |
| `GPIO47` | 24 | `SPI_MOSI` | Shared SPI3 MOSI | Bottom LCD + microSD |
| `GPIO48` | 25 | `SPI_MISO` | Shared SPI3 MISO | microSD (+ optional bottom LCD SDO) |

---

## 2. PCA9555 I/O Expander Map (I2C Address `0x20`, A0=A1=A2=GND)

| PCA9555 Pin | Direction | Net Name | Function |
|---|---|---|---|
| `P0_0` | Input (active-low) | `BTN_UP` | D-Pad Up |
| `P0_1` | Input (active-low) | `BTN_DOWN` | D-Pad Down |
| `P0_2` | Input (active-low) | `BTN_LEFT` | D-Pad Left |
| `P0_3` | Input (active-low) | `BTN_RIGHT` | D-Pad Right |
| `P0_4` | Input (active-low) | `BTN_A` | Action A |
| `P0_5` | Input (active-low) | `BTN_B` | Action B |
| `P0_6` | Input (active-low) | `BTN_X` | Action X |
| `P0_7` | Input (active-low) | `BTN_Y` | Action Y |
| `P1_0` | Input (active-low) | `BTN_L` | Left Shoulder |
| `P1_1` | Input (active-low) | `BTN_R` | Right Shoulder |
| `P1_2` | Input (active-low) | `BTN_START` | Start / Menu |
| `P1_3` | Input (active-low) | `BTN_SELECT` | Select / Back |
| `P1_4` | Input (active-low) | `BTN_HOME` | Home / OS Overlay |
| `P1_5` | Input (active-low) | `TOUCH_INT` | `TSC2007` PENIRQ (triggers `IO_INT` on touch!) |
| `P1_6` | Output (active-low) | `TOP_LCD_CS` | Top 3.5" LCD Chip Select (asserted low) |
| `P1_7` | Output (active-low) | `LCD_RST` | Shared hardware reset for both displays |

---

## 3. 24-Pin 0.5 mm FFC Hinge Pinout (Type-A Same-Side Cable)

| Pin | Net | Purpose |
|---:|---|---|
| 1 | `GND` | Outer EMI shield |
| 2 | `3V3` | Top LCD logic power |
| 3 | `3V3` | Top LCD logic power (parallel) |
| 4 | `GND` | Return |
| 5 | `TOP_D0` | i80 Data 0 |
| 6 | `TOP_D1` | i80 Data 1 |
| 7 | `TOP_D2` | i80 Data 2 |
| 8 | `TOP_D3` | i80 Data 3 |
| 9 | `GND` | Inter-nibble return shield |
| 10 | `TOP_D4` | i80 Data 4 |
| 11 | `TOP_D5` | i80 Data 5 |
| 12 | `TOP_D6` | i80 Data 6 |
| 13 | `TOP_D7` | i80 Data 7 |
| 14 | `GND` | `TOP_WR` left shield |
| 15 | `TOP_WR` | 20 MHz Write Strobe |
| 16 | `GND` | `TOP_WR` right shield |
| 17 | `TOP_DC` | Data/Command |
| 18 | `TOP_LCD_CS` | Chip Select |
| 19 | `LCD_RST` | Hardware Reset |
| 20 | `GND` | Return |
| 21 | `TOP_BL_PWM` | Backlight PWM gate control |
| 22 | `VBAT_SYS` | Backlight LED anode rail (3.3–5.0 V) |
| 23 | `VBAT_SYS` | Backlight LED anode rail (parallel) |
| 24 | `GND` | Outer EMI shield / Backlight return |


> **Rev 0.2 i80 Series Termination Note:** All 10 ESP32-S3-driven top-display bus lines (`TOP_D0..D7`, `TOP_WR`, `TOP_DC`) pass through 47 Ω 0603 ±1% source-termination resistors (`R22–R31`, LCSC `C23182`) placed adjacent to `U1` (`MCU_TOP_*` → `TOP_*`). `TOP_LCD_CS` and `LCD_RST` are driven by the `PCA9555` I2C I/O expander (`U2`) at low I2C update speeds and intentionally omit series damping resistors. There is no `RD` line on the 24-pin hinge FFC.
