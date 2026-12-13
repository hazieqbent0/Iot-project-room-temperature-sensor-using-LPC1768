# Smart Environment & Thermal Alert Monitor (LPC1768 + ThingSpeak)

A room temperature monitoring and alert system built on the **NXP LPC1768** running **Mbed OS**. The board reads temperature from an **LM75BD** sensor, compares it against adjustable high/low limits, and signals alerts with an RGB LED, a buzzer and an LCD. Readings are streamed over USB serial to a Python script, which logs them to CSV and uploads them to **ThingSpeak** for live charts.

## How It Works

```
LM75BD sensor --I2C--> LPC1768 (Mbed OS, 3 RTOS threads)
                          |  LCD, RGB LED, buzzer, joystick, pots
                          |
                          +--USB serial (9600 baud)--> iot.py (PC) --HTTP--> ThingSpeak
                                                          |
                                                          +--> telemetry_log.csv
```

- The firmware samples temperature every **500 ms** and streams a telemetry line every **1 s**.
- `iot.py` auto-detects the Mbed serial port, reads the telemetry, logs it, and uploads to ThingSpeak every **15 s** (the free-tier minimum).
- The firmware also has an optional **direct Ethernet mode** that uploads to ThingSpeak without a PC (see below).

## Features

**Firmware (Mbed OS)**

- Temperature sensing with the LM75BD over I2C (0.125 °C resolution)
- High and low alert limits set by two potentiometers (high: 15-40 °C, low: 10-35 °C), or remotely over serial
- Three states: `NORMAL`, `HIGH_ALERT`, `LOW_ALERT`, with a 0.5 °C hysteresis band to stop the state flickering near a limit
- RGB LED indication (green = normal, pulsing red = high, pulsing blue = low) and a 2 kHz buzzer alarm that can be muted
- 128x32 LCD with four pages: dashboard, thresholds, session min/max log, and a live trend graph with the limit lines
- Joystick navigation for pages, mute and log reset
- Multithreaded design using Mbed RTOS threads, a mutex for shared data, and tickers for timing
- Hardware watchdog (5 s) for fault recovery

**PC script (`iot.py`)**

- Auto-detects the Mbed serial port
- Logs all telemetry to `telemetry_log.csv`
- Uploads to ThingSpeak at a fixed interval
- Keyboard command loop on its own thread for sending commands to the board
- API key read from an environment variable, so no secrets are stored in the repo

## Hardware

| Component | Details |
|---|---|
| Microcontroller | NXP LPC1768 |
| Temperature sensor | LM75BD (I2C: SDA p28, SCL p27) |
| Display | C12832 128x32 SPI LCD |
| Inputs | 2 potentiometers (p19, p20), 4-way joystick (p13-p16) |
| Outputs | RGB LED (p23-p25), piezo buzzer (p26) |
| Connection to PC | USB serial, 9600 baud |

## Controls

**Joystick**

| Input | Action |
|---|---|
| Right / Left | Next / previous LCD page |
| Centre | Mute or unmute the active alarm |
| Up | Reset session min/max log |

**Serial commands** (sent from the PC)

| Command | Action |
|---|---|
| `M` | Toggle alarm mute |
| `R` | Reset min/max log |
| `S` | Print current status |
| `H<value>` | Set the high limit, e.g. `H32.5` (10-60 °C) |
| `L<value>` | Set the low limit, e.g. `L18` (0-50 °C) |

Setting a limit remotely overrides the potentiometers until you turn either knob again.

**Telemetry format** (sent once per second)

```
Temp: 24.5 C | Low: 20.0 C | High: 35.0 C | State: NORMAL
```

## ThingSpeak Channel Setup

Create a channel with four fields:

| Field | Data |
|---|---|
| Field 1 | Temperature |
| Field 2 | High threshold |
| Field 3 | Low threshold |
| Field 4 | State code (0 = NORMAL, 1 = HIGH_ALERT, 2 = LOW_ALERT) |

## Getting Started

### 1. Flash the firmware

1. Open the firmware in **Mbed Studio** (Mbed OS 6) and add the `C12832` library.
2. Build and flash it to the LPC1768.

### 2. Run the PC script

```powershell
git clone https://github.com/hazieqbent0/Iot-project-room-temperature-sensor-using-LPC1768.git
cd Iot-project-room-temperature-sensor-using-LPC1768

python -m venv .venv
.venv\Scripts\activate
pip install pyserial

$env:THINGSPEAK_WRITE_KEY="your_write_api_key"
python iot.py
```

Never hard-code your Write API key in the script or commit it to the repo.

### Optional: direct Ethernet upload

Set `USE_DIRECT_ETHERNET` to `1` in the firmware and the board will upload to ThingSpeak over its own Ethernet port using DHCP, with no PC needed. This mode needs the key inside the firmware, so keep it out of any commit.

## Project Structure

```
.
├── firmware/
│   └── main.cpp        # Mbed OS firmware (sensor, LCD, alarms, serial, optional Ethernet)
├── iot.py              # Serial reader, CSV logger and ThingSpeak uploader
├── telemetry_log.csv   # Generated at runtime (git-ignored)
├── .gitignore
└── README.md
```

## Results

[Add a screenshot of your ThingSpeak dashboard and a photo of your hardware setup here.]

## Tools Used

Mbed OS, Mbed Studio, C++, Python, pySerial, ThingSpeak, VS Code, Git/GitHub

## Possible Improvements

- Email or phone notifications when the state changes to an alert
- A local live-plotting dashboard on the PC
- Storing data to an SD card when the PC is disconnected

## Author

**Hazieq Danial** (Bento), Computer Engineering student at Universiti Teknologi PETRONAS

- GitHub: [hazieqbent0](https://github.com/hazieqbent0)
- LinkedIn: [hazieq-danial](https://linkedin.com/in/hazieq-danial-736842297)
