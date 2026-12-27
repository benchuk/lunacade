# LUNACADE Rev 0.1 — SPICE Hardware Simulation Report

**Simulator:** `ngspice 44.2` (batch mode)  
**Reproducibility:** Run `python3 run_all_sims.py` inside `hardware/simulations/` to re-execute all 5 `.cir` netlists and regenerate all 6 PNG charts in `plots/`.

---

## Executive Summary & Pass/Fail Scorecard

| # | Subcircuit | Netlist | Key Measured SPICE Metrics | Spec / Target | Status |
|---|---|---|---|---|---|
| **01** | **USB-C / LiPo Load-Sharing Power Path** (`SS34` + `AO3401A`) | `01_power_path_load_share.cir` | Back-feed into LiPo: **0.020 µA** (zero). Unplug `VBAT_SYS` min: **2.963 V** w/ 100 kΩ (steady **3.610 V**); **3.639 V** w/ 10 kΩ (steady **3.653 V**). | Zero back-feed; `VBAT_SYS > 1.8 V` (`TPS63020` min) | **PASS*** (10 kΩ recommended for Rev 0.2) |
| **02** | **3.3 V Buck-Boost WiFi TX Transient** (`TPS63020`, 200→900 mA) | `02_3v3_wifi_transient.cir` | Droop: **-25.8 mV** (`Vmin = 3.274 V`); release overshoot: **+25.8 mV** (`Vmax = 3.326 V`). Even w/ 50% DC-bias derated caps (27 µF): **-25.9 mV**. | ESP32-S3: 3.0–3.6 V; target `< ±100 mV` | **PASS** (4× margin) |
| **03** | **20 kHz LCD Backlight PWM Driver** (`AO3400A`, 10 Ω `R_LIM`) | `03_backlight_pwm.cir` | Avg LED current @ 3.7 V: **22.4 / 44.5 / 70.9 mA** (25/50/80%). @ 4.2 V: **32.8 / 65.1 / 103.7 mA**. Worst-case MOSFET dissipation: **0.50 mW**. | Safe panel current (< 120 mA avg), clean 20 kHz edges, cool SOT-23 | **PASS** |
| **04** | **Battery Sense Divider & ADC1 Filter** (100 kΩ / 100 kΩ + 100 nF) | `04_vbatt_adc_filter.cir` | DC gain: **-6.02 dB** (0.500×); `f_-3dB`: **31.6 Hz**; 100 kHz attenuation: **-76.0 dB** (**-69.9 dB** rel. to DC). Settled ripple: **15.3 µVpp** (from 100 mVpp). Quiescent drain: **21.0 µA** @ 4.2 V. | Smooth ADC1 reading (< 1 LSB ripple), negligible sleep drain | **PASS** |
| **05** | **20 MHz i80 Parallel Bus Over 120 mm Hinge FFC** (`TOP_WR`) | `05_i80_ffc_signal_integrity.cir` | **0 Ω:** **4.88 V / -1.58 V** (+1.58 V overshoot, **FAIL**). **22 Ω:** **4.00 V / -0.70 V**. **33 Ω:** **3.68 V / -0.38 V**. **47 Ω:** **3.39 V / -0.09 V** (`t_r = 1.78 ns`, **PASS**). | ST7796S Abs Max: `-0.3 V to +3.6 V`; `t_WRL/H ≥ 15 ns` | **FIX RECOMMENDED** (Add 33–47 Ω series R in Rev 0.2) |

---

## Detailed Subcircuit Analysis

### 1. USB-C / LiPo Load-Sharing Power Path (`01_power_path_load_share.cir`)
- **Chart:** `plots/01_power_path_load_share.png`
- **Topology:** `VBUS_5V` (5.0 V USB-C, plugged in 0–5 ms, unplugged 5–10 ms, replugged 10–15 ms) feeds `VBAT_SYS` through `SS34` Schottky diode (`D1`). `AO3401A` P-MOSFET (`Q1`) connects `VBAT` (3.7 V LiPo, 60 mΩ internal ESR) to `VBAT_SYS` with Drain on `VBAT` and Source on `VBAT_SYS` so its intrinsic body diode blocks reverse current into the LiPo cell. Bulk decoupling is `22 µF + 10 µF` feeding a 400 mA system load.
- **Measured Results:**
  - **USB Connected (0–5 ms):** `VBAT_SYS = 4.667 V`, battery back-feed current = **0.020 µA** (complete isolation; TP4056 charges the LiPo cleanly without system load interference).
  - **USB Unplugged — Rev 0.1 (`R_GPD = 100 kΩ`):** `SS34` reverse leakage (~25 µA) flowing into the 100 kΩ pulldown holds `VBUS` (the `AO3401A` gate) at **2.525 V**. As a result, `VBAT_SYS` dips to **2.963 V** (body-diode conduction) before recovering only to **3.610 V** (marginally enhanced MOSFET). Although 2.96 V stays safely above `TPS63020`'s 1.8 V minimum, hot-board leakage at 60 °C could worsen this dip and waste ~280 mW in the body diode.
  - **USB Unplugged — Rev 0.2 Recommended (`R_GPD = 10 kΩ`):** `VBUS` discharges cleanly to **0.250 V** (`V_GS = -3.40 V`), snapping `AO3401A` fully ON. `VBAT_SYS` never dips to the body diode (**3.639 V** minimum, **3.653 V** steady-state). Cost: only 0.5 mA from USB-C when plugged in, and 0 µA from the battery when unplugged.

### 2. 3.3 V Buck-Boost Transient Under ESP32-S3 WiFi TX Burst (`02_3v3_wifi_transient.cir`)
- **Chart:** `plots/02_3v3_wifi_transient.png`
- **Topology:** State-space averaged current-mode model of `TPS63020` (`f_sw = 2.4 MHz`, `L1 = 1.5 µH` `ASPIAIG-F4020-1R5M-T`, Type-II compensated loop) feeding `2×22 µF + 10 µF` ceramic output capacitors (with realistic 10–15 mΩ ESR and 0.5 nH ESL) + `100 nF` HF bypass. Tested with a worst-case 200 mA → 900 mA step (700 mA WiFi TX burst while both LCDs and MAX98357A audio are active, 2 ms duration, 10 µs rise/fall).
- **Measured Results:**
  - **Nominal Cout (54 µF):** Steady `3.3000 V`, step droop **-25.8 mV** (`Vmin = 3.2742 V`), release overshoot **+25.8 mV** (`Vmax = 3.3258 V`), critically damped with zero ringing.
  - **DC-Bias Derated Cout (27 µF eff. for 0603 X5R @ 3.3 V):** Step droop **-25.9 mV** (`Vmin = 3.2741 V`), release overshoot **+25.9 mV**.
  - **Verdict:** **PASS** with ~4× margin inside the ±100 mV target and >270 mV above ESP32-S3's 3.00 V brownout threshold.

### 3. 20 kHz Backlight PWM MOSFET Driver (`03_backlight_pwm.cir`)
- **Chart:** `plots/03_backlight_pwm.png`
- **Topology:** `TOP_BL_PWM` (`GPIO41`, 3.3 V, 20 kHz) drives `AO3400A` N-MOSFET through `R_G = 100 Ω` and `R_PD = 10 kΩ`, low-side switching the 3.5" LCD backlight string (`Vf ≈ 3.0 V`) with `R_LIM = 10 Ω` from `VBAT_SYS`.
- **Measured Results (Exact 2-Cycle Averages):**
  - **`VBAT_SYS = 3.7 V` (Nominal LiPo):** 25% → **22.4 mA**, 50% → **44.5 mA**, 80% → **70.9 mA** (ON-pulse steady ~89 mA).
  - **`VBAT_SYS = 4.2 V` (Full LiPo):** 25% → **32.8 mA**, 50% → **65.1 mA**, 80% → **103.7 mA** (ON-pulse steady ~130 mA).
  - **Worst-Case MOSFET Power Dissipation (4.2 V, 80% duty):** **0.50 mW** (`V_DS(on) ≈ 4.5 mV`) — negligible compared to SOT-23's 1.4 W rating.
  - **Firmware Note:** When USB-C is plugged in, `VBAT_SYS` rises to ~4.67 V; firmware should cap `TOP_BL_PWM` duty cycle to ~65–70% on USB power (or read `VBATT_ADC` / USB presence) to keep backlight brightness and LED current uniform.

### 4. Battery Sense Divider & ADC1 Anti-Aliasing Filter (`04_vbatt_adc_filter.cir`)
- **Chart:** `plots/04_vbatt_adc_filter.png`
- **Topology:** `VBAT` (3.0–4.2 V + 100 mVpp 100 kHz switching ripple) → `100 kΩ / 100 kΩ` divider + `100 nF` capacitor → ESP32-S3 `GPIO6` (`ADC1_CH5`).
- **Measured Results:**
  - **AC Bode:** DC gain **-6.02 dB** (exact 0.500×), `f_-3dB` = **31.6 Hz** (theoretical `1/(2π·50k·100n) = 31.83 Hz`), 100 kHz attenuation = **-75.96 dB** (**-69.94 dB** relative to DC).
  - **Transient:** 3.0 V → 4.2 V step settles with `τ = 5.0 ms` (99% settled in 23 ms); 100 mVpp 100 kHz input ripple is crushed to **15.3 µVpp** — **52× smaller** than 1 LSB (~0.8 mV) of the ESP32-S3 12-bit ADC.
  - **Quiescent Battery Drain:** **21.0 µA** at 4.2 V (**18.5 µA** at 3.7 V) — would take >16 years to drain a 3000 mAh LiPo.

### 5. 20 MHz i80 8-Bit Parallel Bus Over 120 mm Hinge FFC (`05_i80_ffc_signal_integrity.cir`)
- **Chart:** `plots/05_i80_ffc_signal_integrity.png`
- **Topology:** ESP32-S3 `GPIO38` (`TOP_WR`, 20 MHz, 3.3 V, 2 ns rise/fall, ~25 Ω output impedance) driving a 120 mm 0.5 mm-pitch shielded hinge FFC modeled as an 8-section lumped RLC transmission line (`L = 80 nH`, `C = 14 pF`, `R = 0.6 Ω`, `Z_0 = 75.6 Ω`, `t_pd = 1.06 ns`) into `ST7796S` (`C_load = 5 pF`).
- **Measured Results:**

| Series Damping `R_ser` | Peak High (`Vmax`) | Overshoot | Peak Low (`Vmin`) | Undershoot | 10–90% Rise Time | ST7796S Abs Max (-0.3 to +3.6 V) |
|---|---:|---:|---:|---:|---:|---|
| **0 Ω (Rev 0.1 direct)** | **4.880 V** | +1580 mV | **-1.580 V** | -1580 mV | 1.23 ns | **FAIL** (heavy ESD clamp stress) |
| **22 Ω** | **4.002 V** | +702 mV | **-0.702 V** | -702 mV | 1.48 ns | Marginal (56% reduction) |
| **33 Ω** | **3.684 V** | +384 mV | **-0.384 V** | -384 mV | 1.58 ns | Near-pass |
| **47 Ω (Z₀ matched)** | **3.393 V** | +93 mV | **-0.093 V** | -93 mV | 1.78 ns | **PASS** (25 + 47 = 72 Ω ≈ 75.6 Ω) |

- **Timing Margin at 20 MHz (50 ns period, 25 ns high / 25 ns low):** With `47 Ω` series termination, `t_r = 1.78 ns` and `t_pd = 1.06 ns`, leaving **>21 ns** stable high/low pulse width against `ST7796S`'s 15 ns minimum (`t_WRL`, `t_WRH`) and >10 ns setup/hold margin!

---

## Rev 0.2 Implemented Fixes & Re-Verification Summary

1. **[IMPLEMENTED IN REV 0.2] Changed `R6` (`R_GPD`, P-MOSFET Gate Pulldown on `VBUS`) from `100 kΩ` (`C25803`) → `10 kΩ` (JLCPCB Basic LCSC `C25804`, in stock):**
   - Re-verified `ngspice` Rev 0.2 metrics: `V_SYS_min = 3.639 V` on USB unplug (up from 2.963 V), `VBUS_floor = 0.250 V` (down from 2.525 V), `V_SYS_batt = 3.653 V`, `I_BAT` during USB = `0.000 mA`.
   - Prevents `SS34` Schottky reverse leakage from holding `AO3401A`'s gate at ~2.5 V when USB-C is unplugged. Eliminates the 2.96 V body-diode dip completely (`V_SYS_min` improves from 2.96 V to 3.64 V) and speeds up switchover by 10× if `TP4056`'s 10 µF input cap is on `VBUS`.
2. **[IMPLEMENTED IN REV 0.2] Added 10× `47 Ω` 0603 ±1% Series Damping Resistors (`R22–R31`, JLCPCB Basic LCSC `C23182`, `0603WAF470JT5E`, in stock) on `TOP_D0..D7`, `TOP_WR`, and `TOP_DC`:**
   - Re-verified `ngspice` Rev 0.2 metrics at 20 MHz over 120 mm FFC: `V_peak = 3.393 V` (+93 mV overshoot vs +1582 mV undamped), `V_trough = -0.093 V` (-93 mV undershoot vs -1580 mV undamped), `t_r = 1.76 ns` (strictly inside `ST7796S` -0.3 V to +3.6 V limits). `TOP_LCD_CS` and `LCD_RST` come from `PCA9555` (slow I2C switching) and omit series damping.
   - Source-matching the 120 mm hinge FFC (`Z_0 ≈ 75.6 Ω`) eliminates the +1.58 V / -1.58 V ringing on `TOP_WR`, keeps signals strictly inside `ST7796S`'s -0.3 V to +3.6 V absolute maximum ratings, and dramatically lowers radiated EMI through the folding hinge.
3. **[FIRMWARE RECOMMENDATION — KEEP] Firmware Backlight Cap on USB Power:**
   - Limit `TOP_BL_PWM` to ≤70% duty when USB-C is connected (`VBAT_SYS ≈ 4.67 V`) so average LED current stays under 100 mA and screen brightness doesn't jump when plugging in the charger.
