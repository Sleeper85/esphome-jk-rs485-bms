# JK BMS over RS485 for ESPHome

[![Badge License: GPLv3](https://img.shields.io/badge/License-GPLv3-brightgreen.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Badge Version](https://img.shields.io/github/v/release/Sleeper85/esphome-jk-rs485-bms?include_prereleases&color=yellow&logo=DocuSign&logoColor=white)](https://github.com/Sleeper85/esphome-jk-rs485-bms/releases/latest)
![GitHub stars](https://img.shields.io/github/stars/Sleeper85/esphome-jk-rs485-bms)
![GitHub forks](https://img.shields.io/github/forks/Sleeper85/esphome-jk-rs485-bms)
![GitHub watchers](https://img.shields.io/github/watchers/Sleeper85/esphome-jk-rs485-bms)
[![Badge Support](https://img.shields.io/badge/Support-JK_RS485_BMS-FFDD00?logo=buymeacoffee&logoColor=black)](#support)

These ESPHome external components let one ESP32 read and configure up to 16 Jikong BMS (15
when the ESP is the master). They use the `JK BMS RS485 Modbus V1.0` protocol over a single
RS485 bus:

- **JK-PB:** the ESP joins the internal RS485 network that already links the parallel batteries.
- **JK-B:** each BMS is put on the bus with the Jikong RS485 adapter.

The ESP connects to the bus through a TTL-to-RS485 converter, so each BMS's Bluetooth stays
free for the mobile app.

These components are maintained in
[Sleeper85/esphome-jk-rs485-bms](https://github.com/Sleeper85/esphome-jk-rs485-bms) and are used
by [YamBMS](https://github.com/Sleeper85/esphome-yambms). They are derived from
[txubelaxu/esphome-jk-bms](https://github.com/txubelaxu/esphome-jk-bms), which itself comes
from [syssi/esphome-jk-bms](https://github.com/syssi/esphome-jk-bms).

> [!CAUTION]
> Use at your own risk. Numbers and switches write to the BMS settings.

All changes, breaking changes included, are listed in the
[changelog](documents/README/changelog/Changelog.md).

## What's new in 1.2

- **Simpler talk pin handling.** The pin is configured before its first write, and every frame
  is sent by a single routine. `talk_pin` stays optional.
- **The `protocol_version` key has been removed.** The JK RS485 protocol has only one version.
  Delete this key from your configuration.
- **Unused entities have been removed.** These are entities that were declared but never
  published.
- **Two entities are now required.** Each BMS needs the `cell_count_real` sensor and the
  `cell_count_settings` number. Without them, the BMS never goes online.
- **Register addresses, units and scale factors have been checked against the Jikong register
  table:**
  - precharge time is in seconds;
  - short-circuit protection delay is in µs;
  - written values are rounded instead of truncated.
- **Safer writes:**
  - grouped registers are only rewritten once their current values have been read from the BMS;
  - `rs485_address` is limited to 0–15;
  - truncated frames are ignored;
  - unknown values are published as `NaN`.
- **Code comments are English only, and dead code inherited from the @syssi BLE/UART components has been
  removed.**

Full details in the [changelog](documents/README/changelog/Changelog.md).

## Supported devices

| BMS | Hardware / software | RS485 connection |
| --- | --- | --- |
| **JK-PB** (all models) | all versions | Built in: the two RS485-2 (UART2) ports on the right |
| **JK-B** | hardware `>= V11A` and software `>= V11` | UART1 (GPS) port + Jikong RS485 adapter |

Older JK-B BMS cannot change the protocol of their GPS port. To read them over UART-TTL
(one BMS per ESP UART), use [syssi/esphome-jk-bms](https://github.com/syssi/esphome-jk-bms).

> [!WARNING]
> There is a known bug with **JK-PB firmware >= V19.10**. Setting the DIP switch address to
> **1–15** does not always switch the **RS485-2 (UART2)** protocol to
> **001 - JK BMS RS485 Modbus V1.0**, and without this protocol the ESP cannot read the BMS.
> Users have fixed it with an [Erase History Data](#erase-history-data) from the JK app.

## Requirements

- A recent ESPHome version (tested with 2026.11).
- An ESP32 board (generic or S3).
- A TTL-to-RS485 converter, either with a DE/RE pin or with automatic direction control.
  Galvanic isolation is strongly recommended.
- **JK-PB:** a network cable with an RJ45 plug on the BMS side and 3 wires (A, B, GND) on the
  converter side.
- **JK-B:** one Jikong RS485 adapter per BMS (see [JK-B setup](#jk-b-setup)).

Some ESP32-S3 boards that already include an RS485 transceiver:

- [Waveshare ESP32-S3-RS485-CAN](https://www.waveshare.com/esp32-s3-rs485-can.htm): 1x RS485 and 1x CAN.
- [LilyGo T-Connect](https://github.com/Xinyuan-LilyGO/T-Connect): 3x RS485 and 1x CAN.
- [M5Stack AtomS3R](https://docs.m5stack.com/en/core/AtomS3R) with the isolated
  [RS485 unit](https://docs.m5stack.com/en/unit/iso485) (no soldering).

## How the RS485 network works

Only one device on the bus can be the master. Every other BMS needs its own address, from `0x01`
to `0x0F`:

- **JK-PB:** the address is set with the DIP switches, and `0x00` makes the BMS the master.
- **JK-B:** the address is set with the `Device Addr.` setting of the JK app. No master role
  is known for a JK-B: never give it the address `0x00`. It would not be read, and the sniffer
  would switch to Mode 2.

A JK-PB master with JK-B slaves may work, but has not been tested yet.

The ESP has no address. It listens to the bus, and the BMS declared in YAML (one
`rs485_address` each) must match the real addresses on the network.

A BMS at an address that no `jk_rs485_bms` declares is ignored. The ESP never scans, polls or
writes to it, a broadcast change does not reach it, and it does not appear in the
`network_nodes_available` text sensor.

The sniffer chooses one of two modes on its own, according to what it sees on the bus.

### Mode 1: a BMS is the master (address `0x00`)

The ESP mostly listens and decodes the traffic between the master and its slaves.

The master never broadcasts the device info frame. This frame contains the device name,
hardware and software versions, password, and charge/float times. The ESP requests it itself:

- **When:** from each slave declared in YAML after the slave appears, then once an hour.
- **Exception, the master BMS:** it neither broadcasts nor answers this request. Its device info
  entities therefore stay empty in this mode.

### Mode 2: all BMS are slaves (recommended)

If no master has spoken for 2 seconds, the ESP becomes the master:

- it scans for the declared addresses that are not yet available;
- it then polls each available BMS: cell info every 5 s, settings every 10 s, device info every
  hour.

If a real master appears again, the ESP detects it and goes back to Mode 1.

All information from every BMS is available in this mode. Entities follow the name you give them
in YAML, not the address. You can change a BMS's address (DIP switches or JK app, plus
`rs485_address`) without losing its history.

A BMS that misses 3 polls in a row is marked unavailable, which takes about 7.5 s with one BMS
and 30 s with 15. The scan finds it again as soon as it answers. In Mode 1, a BMS is marked
unavailable after 10 seconds without any frame.

### Talk pin

To transmit, the ESP must switch the converter to send mode:

- **Converter with DE/RE:** connect DE and RE together to a GPIO and declare it as `talk_pin`.
- **Converter with automatic direction control:** leave `talk_pin` out.

The [example YAMLs](#example-yamls) do not use `talk_pin`: they give the DE/RE pin to the
ESPHome `uart` component as its `flow_control_pin` (`uart_flow_control_pin` variable of the
sniffer package). The UART then switches the converter by itself.

Without any transmit path (no `talk_pin` on a DE/RE converter), the ESP can only listen:

- Mode 2 is impossible;
- device info is not read;
- numbers and switches have no effect.

## Galvanic isolation

The RS485 bus shares its `GND` with the BMS, and on a JK-B this `GND` is the battery `B-`.
Isolating the ESP from the bus is strongly recommended. The simplest way is a board with an
isolated RS485 port, such as the Waveshare ESP32-S3-RS485-CAN. An isolated RS485 converter or a
UART-TTL isolator also works: see [Galvanic isolation](documents/README/Galvanic_isolation.md).

## Wiring

Connect all the BMS in a chain, then connect the ESP and its converter at one end of the chain.

![RS485 chain of 3 JK-PB with a Waveshare ESP32-S3-RS485-CAN](images/BMS_JK-PB_RS485_chain_Waveshare.png)

> [!CAUTION]
> Galvanic isolation of the RS485 connection is strongly recommended. The diagrams below do not
> show it: see [Galvanic isolation](#galvanic-isolation).

> [!TIP]
> If the ESP cannot read the bus, add a `120 Ohm` resistor between the `A` and `B` wires at the
> converter. Some boards have a switch that enables this termination resistor. The M5Stack
> RS485 unit needs the resistor.

Generic diagram:

```
                              CONVERTER                          UART-TTL
┌──────────┐                ┌───────────┐                       ┌─────────┐
│          │<----- A  ----->│  SERIAL   │<-----------------Vcc--│         │<--Vcc
│  JK-BMS  │<----- B  ----->│  TTL TO   │                       │  ESP32  │
│          │                │  RS485    │--RO---------------RX->│         │
│          │                │           │<-DI---------------TX--│         │
│          │                │ CONVERTER │<-DE-----+             │         │
│          │                │           │<-RE-----└---TALK PIN--│         │
│          │                │           │                       │         │
│          │<------GND----->│           │<----------GND-------->│         │<--GND
└──────────┘                └───────────┘                       └─────────┘
```

AtomS3 with a non-isolated DE/RE converter (`talk_pin: GPIO8`):

```
┌──────────┐                 ┌───────────┐                       ┌──────────┐
│          │                 │   UART    │<-VCC--------------5V--│          │<---5V
│   BMS    │                 │    TO     │                       │   ESP32  │
│  JK-PB   │<-RJ45-P1-----B->│   RS485   │<-DI-----------TX--G1--│  Atom S3 │
│          │<-RJ45-P2-----A->│           │--RO-----------RX--G2->│          │
│  RS485   │                 │ CONVERTER │<-DE--+                │          │
│ NETWORK  │                 │           │<-RE--└--TALK PIN--G8--│          │
│          │<-RJ45-P3---GND->│           │<-GND-------------GND->│          │
└──────────┘                 └───────────┘                       └──────────┘
```

ESP32-S3 with an isolated converter with automatic direction control (no `talk_pin`):

```
┌──────────┐                 ┌───────────┐                       ┌──────────┐
│          │                 │   UART    │<-V1--------3V3 or 5V--│          │<---5V
│   BMS    │                 │    TO     │                       │          │
│  JK-PB   │<-RJ45-P1-----B->│   RS485   │<-RX-----------TX--17--│ ESP32-S3 │
│          │<-RJ45-P2-----A->│           │--TX-----------RX--18->│          │
│  RS485   │                 │ CONVERTER │                       │          │
│ NETWORK  │                 │           │                       │          │
│          │<-RJ45-P3----G2->│           │<-G1--------------GND->│          │
└──────────┘                 └───────────┘                       └──────────┘
```

## JK-PB setup

![JK-PB overview](images/BMS_JK-PB_Inverter_BMS.png)

![JK-PB communication connectors](images/BMS_JK-PB_communication_connectors.jpg)

Set the DIP switches of every BMS from `1` to `15` (Mode 2) and link the BMS with the
`RS485-2` network, on the **two ports at the right end**. The ESP connects to one of these two
ports.

| BMS | DIP switch address | `rs485_address` |
| --- | --- | --- |
| BMS 1 | 1 | `0x01` |
| BMS 2 | 2 | `0x02` |
| BMS 3 | 3 | `0x03` |
| ... | ... | ... |

The RS485 ports are the two connectors on the right (picture by
[TheSmartGerman](https://github.com/TheSmartGerman)):

![JK-PB RS485 ports](images/BMS_JK-PB_RS485_ports.png)

Both RS485 ports carry the same bus, and either one can be used:

```
┌─────────────────────────┐     ┌─────────────────────────┐     ┌─────────────────────────┐     ┌─────────────────────────┐
│ O  O  O  O  O  O  O  O  │ OR  │ O  O  O  O  O  O  O  O  │ OR  │ O  O  O  O  O  O  O  O  │ OR  │ O  O  O  O  O  O  O  O  │
│ 1  2  3  4  5  6  7  8  │     │ 9  10 11 12 13 14 15 16 │     │ 1  2  3  4  5  6  7  8  │     │ 9  10 11 12 13 14 15 16 │
└─────────────────────────┘     └─────────────────────────┘     └─────────────────────────┘     └─────────────────────────┘
  │  │  │                         │  │  │                                        │  │  │                         │  │  │
  │  │  └── GND                   │  │  └── GND                           GND ───┘  │  │                  GND ───┘  │  │
  │  └───── A                     │  └───── A                               A ──────┘  │                    A ──────┘  │
  └──────── B                     └──────── B                               B ─────────┘                    B ─────────┘
```

RJ45 pinout: [T568A](images/RJ45-Pinout-T568A.jpg),
[T568B](images/RJ45-Pinout-T568B.jpg).

![RJ45 pinout](images/BMS_JK-PB_RS485_RJ45_pinout.png)

### UART2 (RS485-2) protocol

> [!NOTE]
> The protocol of the UART2 ports cannot be selected in the JK app. The BMS sets it from its
> DIP switch address.

Only two protocols are available on the RS485-2 (UART2) ports:

- **001 - JK BMS RS485 Modbus V1.0:** DIP switch `1` to `15`. This is the protocol these
  components read.
- **015 - UART Protocol 015:** DIP switch `0`, the master BMS.

The `RS485-1 (UART1)` port can also be read, after selecting the
**001 - JK BMS RS485 Modbus V1.0** protocol for it in the JK app.

### Erase History Data

If the RS485-2 (UART2) port does not switch to the protocol that matches its DIP switch, this
procedure restores the normal behavior:

- DIP switch **0**: protocol **015**, dedicated to the master BMS;
- DIP switches **1 to 15**: protocol **001 - JK BMS RS485 Modbus V1.0**.

| 1. Generate a JK code | 2. Erase History Data | 3. Enter the code |
| --- | --- | --- |
| Go to [this page](https://mirofromdiro.github.io/JK-firmware-code/) to generate a new code valid for one hour. | In the JK smartphone app, tap the **Erase History Data** function. | Enter the **generated code**, then tap **Verify**. |
| <img src="images/BMS_JK-PB_Erase_History_Data_1.jpg" width="300"> | <img src="images/BMS_JK-PB_Erase_History_Data_2.png" width="300"> | <img src="images/BMS_JK-PB_Erase_History_Data_3.png" width="300"> |

## JK-B setup

A JK-B has no RS485 port. Its `UART1` port, labeled `GPS` and sometimes called `RS485`, is a
`3V3 UART-TTL` port (4-pin JST, 1.25 mm pitch):

```
┌─── ─────── ────┐
│                │
│ O   O   O   O  │
│GND  RX  TX VBAT│
└────────────────┘
  │   │   │   └ VBAT is the full battery voltage, e.g. 56V
  │   │   └──── TX
  │   └──────── RX
  └──────────── GND
```

![JK-B GPS port](images/JK-BMS_24S_GPS_port.png)

To put several JK-B BMS on the same RS485 bus (hardware `>= V11A`, software `>= V11.54`):

1. In the JK app, select the **001 - JK BMS RS485 Modbus V1.0** protocol for the UART1 port.
2. In the JK app, give each BMS its own address, from `1` to `15`, with the `Device Addr.`
   setting. Never use `0x00`. The ESP then acts as the master (Mode 2).
3. Plug a Jikong RS485 adapter into the GPS port of each BMS. Connect the adapter wires
   (yellow `A`, white `B`, black `GND`) to the RS485 bus.
4. In the YAML, set `bms_jk_model: 'B'` in the `vars:` of each JK-B (see
   [Example YAMLs](#example-yamls)). Without it, the BMS is read as a JK-PB.

<img src="images/BMS_JK_RS485_Modbus_protocol.png" width="600">

![Jikong RS485 adapter](images/BMS_JK_RS485_adapter.png)

```
              UART-TTL                  RS485              RS485-TTL
┌──────────┐            ┌───────────┐           ┌────────┐           ┌─────────┐
│          │<----TX---->│Y    JK   Y│<A------A+>│        │<TX-----RX>│16       │
│  JK-B    │<----RX---->│W  RS485  W│<B------B->│ RS485  │<RX-----TX>│17       │
│  BMS     │<----GND--->│B Adapter B│<---GND--->│To 3.3V │<---GND--->|         |
│          │<----VBAT-->│R          │           │        │<---3V3--->|  ESP32  |
└──────────┘            └───────────┘           └────────┘           └─────────┘
```

> [!CAUTION]
> The `GND` of the JK-B GPS port is connected directly to the battery `B-`. Even when the BMS is
> in protection or switched off, the full battery voltage is present between this `GND` and
> `B+`. Connecting it to an ESP whose GND is shared with the inverter or a shunt can bypass the
> BMS `P-`. Isolate the ESP galvanically: see [Galvanic isolation](#galvanic-isolation).

## Configuration

### Example YAMLs

Two complete examples are provided at the root of this repository. They load the
`packages/bms/jk/` packages of
[Sleeper85/esphome-packages](https://github.com/Sleeper85/esphome-packages): one sniffer
package, then one package per BMS: `jk_bms_rs485_standard.yaml` or `jk_bms_rs485_full.yaml`
(the full level adds the alarms, protection delays and release times). The BMS model is the
`bms_jk_model` var of each BMS: `'PB'` (default) or `'B'`. A JK-B and a JK-PB can share the same
bus.

| Example | Bus master | Addresses | Max BMS |
| --- | --- | --- | --- |
| [jk_bms_rs485_mode1.yaml](jk_bms_rs485_mode1.yaml) | a JK-PB at `0x00` | `0x00` to `0x0F` | 16 |
| [jk_bms_rs485_mode2.yaml](jk_bms_rs485_mode2.yaml) | the ESP | `0x01` to `0x0F` | 15 |

Each example declares 8 BMS. Uncomment your board, then remove the blocks of the BMS you do not
have, or add more with the next `bms_id` and address. If your converter has DE/RE, set `uart_flow_control_pin` in the sniffer package.

### Standalone minimal example

Two slave BMS (Mode 2), without any package:

```yaml
external_components:
  - source: github://Sleeper85/esphome-jk-rs485-bms@main
    refresh: 0s
    components: [jk_rs485_sniffer, jk_rs485_bms]

uart:
  - id: uart_0
    baud_rate: 115200
    rx_buffer_size: 384
    tx_pin: GPIO17
    rx_pin: GPIO16

jk_rs485_sniffer:
  - id: sniffer0
    uart_id: uart_0
    rx_timeout: 50ms        # optional, default 50ms
    talk_pin: GPIO4         # optional, only for a converter with DE/RE

jk_rs485_bms:
  - id: bms1
    jk_rs485_sniffer_id: sniffer0
    rs485_address: 0x01     # 0x01 to 0x0F in Mode 2, must match the BMS address
    update_interval: 5s
  - id: bms2
    jk_rs485_sniffer_id: sniffer0
    rs485_address: 0x02
    update_interval: 5s

sensor:
  - platform: jk_rs485_bms
    jk_rs485_bms_id: bms1
    cell_count_real:        # required
      name: "BMS1 cell count"
    battery_voltage:
      name: "BMS1 voltage"
    battery_current:
      name: "BMS1 current"
    battery_capacity_state_of_charge:
      name: "BMS1 SoC"
    cell_voltage_01:
      name: "BMS1 cell 01"
  - platform: jk_rs485_bms
    jk_rs485_bms_id: bms2
    cell_count_real:        # required
      name: "BMS2 cell count"

number:
  - platform: jk_rs485_bms
    jk_rs485_bms_id: bms1
    cell_count_settings:    # required
      name: "BMS1 cell count settings"
  - platform: jk_rs485_bms
    jk_rs485_bms_id: bms2
    cell_count_settings:    # required
      name: "BMS2 cell count settings"

binary_sensor:
  - platform: jk_rs485_bms
    jk_rs485_bms_id: bms1
    status_online:
      name: "BMS1 online"
```

Each `jk_rs485_bms` needs the `cell_count_real` sensor and the `cell_count_settings` number:
the component uses them to decode the cell info frames. `esphome config` refuses a configuration
that lacks one of them.

Other entities are created only for the keys you declare. The available keys are listed in
`components/jk_rs485_bms/`:

- [sensor.py](components/jk_rs485_bms/sensor.py)
- [binary_sensor.py](components/jk_rs485_bms/binary_sensor.py)
- [text_sensor.py](components/jk_rs485_bms/text_sensor.py)
- [number/\_\_init\_\_.py](components/jk_rs485_bms/number/__init__.py)
- [switch/\_\_init\_\_.py](components/jk_rs485_bms/switch/__init__.py)

The alarm register is 32 bits wide, and a JK-PB uses bits 16 to 28. To decode it, use the
`errors_bitmask_hex` text sensor (`0x` followed by 8 hexadecimal digits, `Offline` when the BMS is
unavailable). The `errors_bitmask` sensor is kept for compatibility, but it is a float and holds
only 24 bits exactly: when bit 24 or above is set, its low bits are rounded, which can hide an
alarm or show one that is not active.

### Migrating from 1.1

- Remove `protocol_version` from `jk_rs485_sniffer`.
- Declare the `cell_count_real` sensor and the `cell_count_settings` number for each BMS.
- Remove any entity that is no longer in the schemas listed above:
  - **switch:** `precharging`;
  - **text sensors:** `battery_type`, `operation_status`;
  - **sensors:** `actual_battery_capacity`, `alarm_low_volume`,
    `balancing_opening_pressure_difference`, `battery_capacity_remaining_derived`,
    `battery_strings`, `cell_pressure_difference_protection`, the
    `charging_`/`discharging_` `high`/`low_temperature_protection` and `..._recovery` sensors,
    `current_calibration`, `device_address`, `manufacturing_date`, `max_discharging_current`,
    `operation_mode_bitmask`, `protocol_version`, `sleep_wait_time`, `start_current_calibration`,
    `temperature_sensor_temperature_*`, `temperature_sensors`.
    The `current_calibration` and `max_discharging_current` **numbers** remain.

  `esphome config` reports each of them as an unknown key.

## Writing settings

Numbers and switches write to the BMS:

- **Availability:** the ESP sends a value only to a BMS it currently sees as available.
- **Timing:** writes are queued and sent one at a time, each after 250 ms of silence on the bus.
  A change broadcast to 15 BMS therefore takes a few seconds to reach all of them.
- **Switches that share one register** (heating, temperature sensors, GPS heartbeat, port
  selection, display always on, special charger, smart sleep, PCL module, timed stored data, float
  mode):
  - declare only those your BMS model offers: the others keep the value read from the BMS;
  - they can only be written after the BMS settings frame has been read, because the register is
    rewritten as a whole from that value.
- **Charge and float times** share another register. They can be written only after the device
  info frame has been read.
- **Broadcast:** `set_broadcast_changes_to_all_bms(true)`, called from a lambda, sends every
  change to all available BMS declared in YAML. In the [example YAMLs](#example-yamls), the
  sniffer package exposes it as the `Broadcasting BMS settings to all BMS` switch. The `charging`
  and `discharging` switches are never broadcast: they only act on their own BMS.

![Broadcasting settings to all BMS](images/BMS_JK-PB_RS485_Sniffer_Broadcast.png)

## Known limitations

- **Mode 1:** the master BMS does not provide its device info frame (see
  [Mode 1](#mode-1-a-bms-is-the-master-address-0x00)).
- **Writes in Mode 1:** they are sent during a bus silence, but RS485 has no collision
  detection. If the master starts talking at the same moment, the write can be lost. Mode 2 is
  more reliable for changing settings.

## Debugging

To see the frames on the bus, raise the log level:

```yaml
logger:
  level: DEBUG
  logs:
    jk_rs485_sniffer: DEBUG
    jk_rs485_bms: DEBUG
```

`VERBOSE` also dumps the receive buffer.

## References

- Jikong register table:
  [Jikong BMS RS485 modbus protocol V1.1.pdf](documents/RS485/Jikong%20BMS%20RS485%20modbus%20protocol%20V1.1.pdf)
- [Changelog](documents/README/changelog/Changelog.md)
- https://github.com/txubelaxu/esphome-jk-bms
- https://github.com/syssi/esphome-jk-bms

## Support

These components are free and open source, and will stay that way — no paid features,
no supporter-only functions, no locked code.

If they saved you time or money, a coffee is welcome. It doesn't buy anything — the project
stays exactly the same either way.

[!["Buy Me A Coffee"](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://www.buymeacoffee.com/sleeper85)
[!["PayPal"](https://img.shields.io/badge/PayPal-003087?logo=paypal&logoColor=white)](https://paypal.me/Sleeper85)
