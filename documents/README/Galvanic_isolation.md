# Galvanic isolation of the RS485 connection

[![Badge License: GPLv3](https://img.shields.io/badge/License-GPLv3-brightgreen.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Badge Version](https://img.shields.io/github/v/release/Sleeper85/esphome-jk-rs485-bms?include_prereleases&color=yellow&logo=DocuSign&logoColor=white)](https://github.com/Sleeper85/esphome-jk-rs485-bms/releases/latest)
![GitHub stars](https://img.shields.io/github/stars/Sleeper85/esphome-jk-rs485-bms)
![GitHub forks](https://img.shields.io/github/forks/Sleeper85/esphome-jk-rs485-bms)
![GitHub watchers](https://img.shields.io/github/watchers/Sleeper85/esphome-jk-rs485-bms)

The RS485 bus shares its `GND` with the BMS, and on a JK-B this `GND` is the battery `B-`.
Without isolation, the ESP GND is tied to the battery. If the ESP GND is also connected to the
inverter or to a shunt, current can flow through the ESP wiring and bypass the BMS `P-`.

Three solutions separate the ESP from the bus, from the simplest to the most work:

- an ESP board with an isolated RS485 port, such as the Waveshare ESP32-S3-RS485-CAN;
- an isolated RS485 converter wired to the ESP;
- a non-isolated converter with a UART-TTL isolator.

## Boards with an isolated RS485 transceiver

These boards and units already include an isolated RS485 transceiver, so no extra isolator is
needed. This is the simplest solution, and the one most users choose, usually with the Waveshare
ESP32-S3-RS485-CAN.

| Board | Isolated RS485 ports | Isolation | Bus terminals | BMS GND (RJ45 pin 3) | 120 Ω termination |
| --- | --- | --- | --- | --- | --- |
| [Waveshare ESP32-S3-RS485-CAN](https://www.waveshare.com/esp32-s3-rs485-can.htm) | 1 | isolated power supply + optocouplers | `A+`, `B-` | no terminal: leave it unconnected | on the board, `120R` jumper |
| [LilyGo T-Connect](https://github.com/Xinyuan-LilyGO/T-Connect) | 3 (ports No.1 to No.3) | TD501D485H-A isolated transceiver modules | `SG`, `L` (A), `H` (B), `DG` | `DG` | external resistor between `L` and `H` |
| [M5Stack RS485-ISO unit (U094)](https://docs.m5stack.com/en/unit/iso485), with an AtomS3 / AtomS3R | 1 | CA-IS3082W, 1000 V RMS | `A`, `B`, `GND`, `+V` | `GND` | 120 Ω resistor supplied with the unit |

- **Bus ground.** On these boards, the bus-side ground (`DG` on the T-Connect, `GND` on the
  M5Stack unit) is isolated from the ESP. Connecting the BMS `GND` (RJ45 pin 3) to it keeps the
  isolation and gives the bus a common reference.
- **Never connect the BMS `GND` to a ground on the ESP side**, for example the power input, USB,
  GPIO header, SH1.0 or HY2.0 connector. That would bypass the isolation.
- **Waveshare:** the `GND` / `VCC` terminal is the DC 7–36 V power input. It is not the ground of
  the isolated RS485 side, so the RJ45 pin 3 stays unconnected.
- **LilyGo T-Connect:** `L` is RS485 **A** and `H` is RS485 **B**. Connect the cable shield, if
  any, to `SG` at one end only.
- **Only the RS485 (and CAN) ports are isolated.** The Waveshare SH1.0 UART, the M5Stack HY2.0
  port and the GPIO headers are not. A BMS connected there directly over UART-TTL needs its own
  isolator.

## Isolated RS485 transceiver

If your ESP board has no isolated RS485 port, add an isolated converter. It isolates its bus side
(`A`, `B`, `G2`) from its UART side (`V1`, `TX`, `RX`, `G1`) by itself: wire it as in the
[ESP32-S3 diagram](../../README.md#wiring) of the README, and never connect `G1` to `G2`.

| [M5Stack RS485 unit (isolated)](https://docs.m5stack.com/en/unit/iso485) |
| --- |
| <img src="../../images/RS485_M5Stack_SKU-U094_isolated_unit.png" width="400"> |

## Non-isolated converter with a UART-TTL isolator

A UART-TTL isolator is placed between the ESP and a non-isolated converter:

```
┌──────────┐       ┌───────────┐            ┌──────────────┐            ┌──────────┐
│          │       │           │<-VCC------>│V1          V2│<------3V3--│          │
│  JK BMS  │<--A-->│  TTL TO   │<-DI--------│AO UART-TTL AI│<-------TX--│  ESP32   │
│  RS485   │<--B-->│  RS485    │--RO------->│BI ISOLATOR BO│--------RX->│          │
│   bus    │<-GND->│ CONVERTER │<-GND------>│G1          G2│<------GND->│          │
└──────────┘       └───────────┘            └──────────────┘            └──────────┘
```

`V1` and the converter `VCC` share the isolated supply of the DC-DC isolator.

> [!CAUTION]
> `V1` and `V2` (3V3 or 5V) must be isolated from each other and cannot come from the same
> source. `V2` (ESP side) comes directly from the ESP `3V3`. `V1` (converter side) comes from the
> ESP `3V3` through a `DC-DC isolator` (**B0303S**, 3V3 to 3V3).

A UART-TTL isolator has two channels, which carry `TX` and `RX` only. Use a converter with
automatic direction control, or an isolator with a third channel for the talk pin.

Isolators available on the market (the second one has more clearance under the chip):

- [UART-TTL isolator 1](https://a.aliexpress.com/_EuXszn7)
- [UART-TTL isolator 2](https://a.aliexpress.com/_EItDRvX)
- [DC-DC isolator](https://a.aliexpress.com/_EIsPAoh)

![UART-TTL isolator example](../../images/UART-TTL_isolator_1.png)

| [UART-TTL isolator](https://a.aliexpress.com/_EItDRvX) | [DC-DC isolator](https://a.aliexpress.com/_EIsPAoh) |
| --- | --- |
| <img src="../../images/UART-TTL_isolator_2.png" width="400"> | <img src="../../images/DC-DC_3V3-to-3V3_isolator.png" width="400"> |
