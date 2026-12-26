<p align="center">
  <img src="docs/banner.svg" alt="Smart Chicken Coop That Scares Off Predators" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Raspberry_Pi-A22846?logo=raspberrypi&logoColor=white" alt="Raspberry Pi">
  <img src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white" alt="SQLite">
  <img src="https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/status-complete-22c55e" alt="Status">
</p>

<p align="center">
  A Raspberry Pi system that runs a chicken coop: it opens the door at sunrise and closes it at sunset,
  counts chickens with two sensors, and scares off predators at night with light, sound, water<br>
  and flapping wings. Events are logged to SQLite and shown on a Streamlit dashboard.
</p>

<p align="center">
  <i>TTU Microcontrollers Project Lab · Dennis Rivera · Saheel Faisal · Anish · Ontik</i>
</p>

---

## Status

This was a lab-tested prototype. We built the full-size coop and demonstrated it in the lab,
without live chickens.

In December 2026 this repo was merged with Saheel's final revision of the main program and cleaned
up. **The merged version is tested with simulated hardware only. It has not been re-run on the
real coop.** Check the pins in [`config.py`](config.py) before powering anything.

## How it works

| | Door | Chicken counter | Predator deterrents |
|---|---|---|---|
| **Day** | Open | On | Off |
| **Night** | Closed | Off | On |

- **Schedule:** gets live sunrise and sunset times. If the internet drops, it keeps using the last known times.
- **Counter:** a chicken counts only if the IR beam and the limit switch both trigger within 2 seconds.
- **Deterrents:** when the PIR sensor sees motion at night, it flashes a light, plays a random predator
  sound, sprays water and flaps a pair of wings.
- **Manual mode:** two physical switches change between auto/manual and day/night.
- **Test menu:** `manual_override.py` runs every sensor and actuator on its own.
- **Dashboard:** motion detections by date and hour, plus the chicken count over time.

```mermaid
flowchart LR
    SUN[Sunrise / sunset API] --> MAIN[main_system.py]
    SW[Auto/manual and day/night switches] --> MAIN
    MAIN -->|day| CNT[Counter: IR + limit switch]
    MAIN -->|door| DOOR[Actuator + stepper]
    MAIN -->|night| PIR[PIR motion sensor]
    PIR --> DET[Light, sound, sprayer, wings]
    CNT --> LOG[(SQLite)]
    PIR --> LOG
    DOOR --> LOG
    LOG --> DASH[Streamlit dashboard]
```

## Hardware

| Part | BCM pin |
|---|---|
| PIR motion sensor | 21 |
| IR break-beam | 22 |
| Limit switch | 23 |
| Auto/manual switch, day/night switch | 13, 4 |
| Actuator relays | 17, 27 |
| Stepper direction, step, power relay | 5, 6, 18 |
| Light relay | 16 |
| Sprayer servo (pulls a string on a spray bottle trigger) | 12 |
| Wing servos | 25, 24 |

The original sprayer code used GPIO 17, the same pin as actuator relay 1, so it is now set to 12.
If the door runs backwards, set `DOOR_REVERSED = True` in `config.py`.

## Files

```text
main_system.py             Main program
config.py                  Pins, timings and settings
sunset_sunrise_control.py  Day/night schedule
relay_polarity_control.py  Door actuator
relay_stepper_control.py   Door stepper
motion_sound_system.py     Motion sensing, light and sound
sprayer.py                 Water sprayer
wing_deterrent.py          Flapping wings
event_logger.py            SQLite log
manual_override.py         Hardware test menu
web/dashboard.py           Dashboard
tests/                     Automated tests with simulated hardware
archive/                   Earlier versions
```

## Setup

```bash
pip install -r requirements.txt
sudo pigpiod                          # needed for the sprayer and wing servos

python main_system.py                 # run the coop
python manual_override.py             # test each part by hand
streamlit run web/dashboard.py        # dashboard
```

The tests run on any computer, no Raspberry Pi needed:

```bash
pip install -r requirements-dev.txt
python -m pytest tests
```

## Team

| Who | What |
|---|---|
| **Dennis Rivera** | Door, relays, stepper code, motion sensing, light and sound, chicken counter, test menu, most of the integration |
| **Saheel Faisal** | SQLite logging, dashboard, wing servos, and the final revision of the main program |
| **Anish and Ontik** | Electronics |

The team also built the coop itself, sealed with epoxy, with a separate electronics compartment.
