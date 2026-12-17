# FTTH-QoS-Predictive-Monitoring

**AI-Based Predictive FTTH QoS Monitoring with Custom Telemetry Hardware**

A final-year capstone project at VIT Bhopal University (B.Tech ECE) that reads optical telemetry from an SFP transceiver using a Raspberry Pi, and is designed to predict degradation in a fiber-to-the-home (FTTH) link using machine learning.

---

## Table of Contents
1. [Problem Statement](#problem-statement)
2. [Project Status](#project-status)
3. [System Overview](#system-overview)
4. [Hardware Used](#hardware-used)
5. [Phase I: Telemetry Acquisition (Complete)](#phase-i-telemetry-acquisition-complete)
6. [Design Journey](#design-journey)
7. [Phase II: QoS Prediction (In Progress)](#phase-ii-qos-prediction-in-progress)
8. [Getting Started](#getting-started)
9. [Repository Structure](#repository-structure)
10. [Roadmap](#roadmap)
11. [Team](#team)
12. [Acknowledgements](#acknowledgements)
13. [License](#license)

---

## Problem Statement
FTTH networks depend on the health of the optical link between the OLT and the subscriber's ONT. Faults such as fiber bends, dirty connectors, rising attenuation and temperature stress degrade service quality, usually before a complete outage occurs. Operators often notice these problems only after customers complain.

Optical transceivers (SFP modules) already expose **Digital Diagnostic Monitoring (DDM)** data: temperature, supply voltage, laser bias current, transmitted optical power and received optical power. This project builds a low-cost, self-contained telemetry unit that collects this data and uses it to detect and predict link degradation early.

Because real operator telemetry is not easily accessible, the project generates its own labeled dataset in the lab using a controlled closed optical loop with deliberate fault injection.

## Project Status
| Phase | Scope | Status |
|---|---|---|
| Phase I | Hardware setup and DDM data acquisition over I2C | Complete |
| Phase II | Fault-injection dataset, anomaly detection and QoS prediction | In progress |

## System Overview
```
 SFP module (1310 nm, single-mode)
        |  closed optical loopback (patch cable + attenuators)
        |
 SFP breakout board (I2C diagnostic board)
        |  I2C (addresses 0x50, 0x51)
        |
 Raspberry Pi 3 Model B
        |  Python (smbus2) readout
        |
 DDM telemetry: temperature, VCC, TX bias, TX power, RX power
        |
 [Phase II] dataset -> Isolation Forest + SMOTE -> degradation prediction
```

![System architecture](images/architecture.png)

## Hardware Used
| Component | Details |
|---|---|
| SFP module | Hanutech 1.25G single-mode dual-fiber LC, 1310 nm, 20 km, with DDM |
| Patch cable | Hanutech LC/PC-LC/PC single-mode duplex 9/125 µm, 5 m |
| Attenuators | Fixed LC attenuators: 3, 5, 10 and 15 dB |
| Controller | Raspberry Pi 3 Model B (1 GB RAM) |
| Breakout board | Open-source sysmocom SFP breakout board, modified into an SFP I2C diagnostic board |
| Power | 5 V 3 A AC adapter |

The entire optical path is **single-mode**.

## Phase I: Telemetry Acquisition (Complete)
Phase I covers the hardware bring-up and the live readout of diagnostic data from the SFP module.

**What works:**
- The SFP module is detected on the I2C bus at addresses `0x50` (serial ID page) and `0x51` (diagnostics page).
- Both pages can be dumped with `i2cdump`.
- A Python script using `smbus2` reads and prints, live:
  - Module temperature
  - Supply voltage (VCC)
  - TX bias current
  - TX optical power
  - RX optical power

**Evidence:**

| I2C detection | Register dump | Live readout |
|---|---|---|
| ![i2cdetect](images/i2cdetect.png) | ![i2cdump](images/i2cdump.png) | ![live readout](images/live_readout.png) |

*(Screenshots captured on 8 October 2026.)*

**Sample output:**
```
(paste a few lines of your live readout here)
```

## Design Journey
The project went through several redesigns, documented here honestly because they shaped the final system.

1. **Software-only concept.** The first idea was a BSNL telemetry dashboard. It was dropped because ONT telemetry history is not stored and could not be accessed, and because the project needed a stronger hardware component.
2. **Custom PCB.** A full custom board was designed in KiCad (schematic, routing, DRC-clean layout) around an SFP cage, with I2C pull-ups, decoupling capacitors and TX_FAULT / RX_LOS breakouts, and sent for fabrication.
3. **Footprint mismatch.** The fabricated board had a footprint that did not match the physical SFP connector, along with other issues, so it could not operate as intended.
4. **Final configuration.** The open-source sysmocom SFP breakout board was adopted as the baseline and modified into an SFP I2C diagnostic board. This is the hardware used for all Phase I results.

The original KiCad design is kept in `hardware/kicad/` for reference.

## Phase II: QoS Prediction (In Progress)
Phase II will turn the telemetry into a predictive system.

**Dataset generation.** A closed optical loop with controlled fault injection produces a self-labeled dataset:

| Fault | Method | Expected effect |
|---|---|---|
| Attenuation | 3, 5, 10, 15 dB fixed attenuators | Reduced RX power |
| Fiber bending | Controlled bends in the patch cable | Reduced RX power |
| Dirty connector | Contaminated LC connector | Reduced RX power, possible instability |
| Thermal stress | Controlled heating of the module | Changes in temperature, bias current and TX power |

**Modelling.**
- Isolation Forest for anomaly detection
- SMOTE to handle class imbalance in the fault data
- Evaluation of degradation prediction on the lab-generated dataset

No model results have been produced yet. This section will be updated as Phase II progresses.

## Getting Started
**Requirements:** Raspberry Pi with Raspberry Pi OS, SFP module on the breakout board, Python 3.

```bash
# 1. Enable I2C
sudo raspi-config        # Interface Options -> I2C -> Enable

# 2. Install dependencies
sudo apt update
sudo apt install i2c-tools python3-pip
pip install smbus2

# 3. Check that the SFP is detected (expect 0x50 and 0x51)
i2cdetect -y 1

# 4. Run the live readout
python3 firmware/ddm_reader.py
```

## Repository Structure
```
FTTH-QoS-Predictive-Monitoring/
├── README.md
├── LICENSE
├── .gitignore
├── docs/          Reports, architecture diagram, wiring guide
├── hardware/
│   ├── kicad/               Original custom PCB design
│   └── sysmocom-modified/   Modified breakout board files
├── firmware/      DDM readout script (Python, smbus2)
├── data/          Datasets (Phase II)
├── ml/            Models and notebooks (Phase II)
└── images/        Screenshots, setup photos, diagrams
```

## Roadmap
- [x] Select SFP module and design the telemetry architecture
- [x] Design custom PCB in KiCad
- [x] Identify PCB footprint issue and adopt sysmocom breakout as baseline
- [x] Detect SFP over I2C (0x50 / 0x51)
- [x] Live DDM readout (temperature, VCC, TX bias, TX power, RX power)
- [ ] Continuous data logging to CSV
- [ ] Controlled fault injection experiments
- [ ] Build and label the dataset
- [ ] Train Isolation Forest with SMOTE
- [ ] Evaluate and document results

## Team
- **Kevin John Sinoey**
- **Harshitha H**
- **Guide:** Dr. Deep Chandra, VIT Bhopal University

## Acknowledgements
This work builds on the open-source sysmocom SFP breakout board. See the original repository for its license and attribution.

## License
To be added.
