#!/usr/bin/env python3
"""
ddm_logger.py - Log SFP DDM readings to a CSV file (dataset collection).

Use the --label option to tag each run with the fault condition being applied,
so the dataset is self-labeled for Phase II.

Examples:
    python3 firmware/ddm_logger.py --label normal --duration 300
    python3 firmware/ddm_logger.py --label atten_5dB --duration 300
    python3 firmware/ddm_logger.py --label fiber_bend --interval 0.5
Press Ctrl+C to stop early; data written so far is kept.
"""

import argparse
import csv
import os
import sys
import time
from datetime import datetime

from sfp_ddm import SFPReader

FIELDS = [
    "timestamp", "elapsed_s", "label",
    "temperature_c", "vcc_v", "tx_bias_ma",
    "tx_power_mw", "tx_power_dbm", "rx_power_mw", "rx_power_dbm",
    "tx_fault", "rx_los",
]


def main():
    parser = argparse.ArgumentParser(description="Log SFP DDM data to CSV")
    parser.add_argument("--bus", type=int, default=1, help="I2C bus number (default 1)")
    parser.add_argument("--interval", type=float, default=1.0, help="seconds between samples")
    parser.add_argument("--duration", type=float, default=0, help="stop after N seconds (0 = until Ctrl+C)")
    parser.add_argument("--label", default="unlabeled", help="fault/condition label for this run")
    parser.add_argument("--output", default="data/ddm_log.csv", help="CSV file (appended to)")
    args = parser.parse_args()

    out_dir = os.path.dirname(args.output)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    new_file = not os.path.exists(args.output) or os.path.getsize(args.output) == 0

    try:
        reader = SFPReader(bus_number=args.bus)
    except FileNotFoundError:
        sys.exit(f"I2C bus {args.bus} not found. Enable I2C with raspi-config.")

    samples = 0
    start = time.time()
    with reader, open(args.output, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        print(f"Logging to {args.output} (label='{args.label}'). Ctrl+C to stop.")
        try:
            while True:
                elapsed = time.time() - start
                if args.duration and elapsed >= args.duration:
                    break
                try:
                    d = reader.read_diagnostics()
                except OSError as err:
                    print(f"I2C read error, skipping sample: {err}")
                    time.sleep(args.interval)
                    continue
                row = {
                    "timestamp": datetime.now().isoformat(timespec="milliseconds"),
                    "elapsed_s": round(elapsed, 2),
                    "label": args.label,
                    **d,
                }
                writer.writerow(row)
                f.flush()
                samples += 1
                if samples % 10 == 0:
                    print(f"{samples} samples | RX {d['rx_power_dbm']} dBm | "
                          f"temp {d['temperature_c']} C")
                time.sleep(args.interval)
        except KeyboardInterrupt:
            pass
    print(f"Done. {samples} samples written to {args.output}.")


if __name__ == "__main__":
    main()
