#!/usr/bin/env python3
"""
ddm_reader.py - Live SFP DDM readout on the terminal.

Usage:
    python3 firmware/ddm_reader.py                 # update every 1 s
    python3 firmware/ddm_reader.py --interval 0.5  # faster refresh
    python3 firmware/ddm_reader.py --bus 1         # choose I2C bus
Press Ctrl+C to stop.
"""

import argparse
import sys
import time

from sfp_ddm import SFPReader


def fmt_dbm(value):
    return "  -inf" if value is None else f"{value:6.2f}"


def main():
    parser = argparse.ArgumentParser(description="Live SFP DDM readout")
    parser.add_argument("--bus", type=int, default=1, help="I2C bus number (default 1)")
    parser.add_argument("--interval", type=float, default=1.0, help="seconds between reads")
    args = parser.parse_args()

    try:
        reader = SFPReader(bus_number=args.bus)
    except FileNotFoundError:
        sys.exit(f"I2C bus {args.bus} not found. Enable I2C with raspi-config.")

    with reader:
        try:
            info = reader.identify()
        except OSError as err:
            sys.exit(f"Could not read SFP at 0x50 ({err}). Check seating and wiring; "
                     "run 'i2cdetect -y 1'.")

        print("=== SFP module ===")
        print(f"Vendor      : {info['vendor']}")
        print(f"Part number : {info['part_number']}")
        print(f"Serial no.  : {info['serial_number']}")
        print(f"Wavelength  : {info['wavelength_nm']} nm")
        print(f"DDM support : {info['ddm_implemented']}")
        if info["externally_calibrated"]:
            print("WARNING: module is externally calibrated; values below are uncalibrated.")
        print("\nPress Ctrl+C to stop.\n")

        header = (f"{'Time':>8} {'Temp(C)':>8} {'VCC(V)':>7} {'Bias(mA)':>9} "
                  f"{'TX(dBm)':>8} {'RX(dBm)':>8} {'TXF':>4} {'LOS':>4}")
        print(header)
        print("-" * len(header))

        start = time.time()
        try:
            while True:
                try:
                    d = reader.read_diagnostics()
                except OSError as err:
                    print(f"I2C read error: {err}")
                    time.sleep(args.interval)
                    continue
                print(f"{time.time() - start:8.1f} {d['temperature_c']:8.2f} "
                      f"{d['vcc_v']:7.3f} {d['tx_bias_ma']:9.3f} "
                      f"{fmt_dbm(d['tx_power_dbm']):>8} {fmt_dbm(d['rx_power_dbm']):>8} "
                      f"{int(d['tx_fault']):>4} {int(d['rx_los']):>4}")
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\nStopped.")


if __name__ == "__main__":
    main()
