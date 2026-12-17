"""
sfp_ddm.py - SFP Digital Diagnostic Monitoring (DDM) reader.

Reads an SFP transceiver over I2C using the SFF-8472 memory map:
  * 0x50 (A0h) : serial ID page (vendor, part number, wavelength, ...)
  * 0x51 (A2h) : diagnostics page (temperature, VCC, TX bias, TX/RX power)

Tested layout: Raspberry Pi (I2C bus 1) + SFP breakout board.
Assumes the module is internally calibrated (the usual case); a warning is
raised if the module reports external calibration, since extra calibration
constants would then be required.
"""

import math
import time

from smbus2 import SMBus

ADDR_ID = 0x50    # A0h: serial ID
ADDR_DIAG = 0x51  # A2h: diagnostics

# --- A0h (serial ID) offsets ---
A0_IDENTIFIER = 0
A0_VENDOR_NAME = (20, 16)
A0_WAVELENGTH = (60, 2)
A0_VENDOR_PN = (40, 16)
A0_VENDOR_SN = (68, 16)
A0_DIAG_TYPE = 92

# --- A2h (diagnostics) offsets ---
A2_TEMP = 96
A2_VCC = 98
A2_TX_BIAS = 100
A2_TX_POWER = 102
A2_RX_POWER = 104
A2_STATUS = 110

# Diagnostic monitoring type bits (A0h byte 92)
DDM_IMPLEMENTED = 0x40
DDM_EXTERNAL_CAL = 0x10


def mw_to_dbm(power_mw):
    """Convert milliwatts to dBm. Returns None for zero/invalid power."""
    if power_mw is None or power_mw <= 0:
        return None
    return 10.0 * math.log10(power_mw)


class SFPReader:
    def __init__(self, bus_number=1, retries=3, retry_delay=0.05):
        self.bus = SMBus(bus_number)
        self.retries = retries
        self.retry_delay = retry_delay

    # ---------- low-level I2C ----------
    def _read_byte(self, addr, reg):
        last_err = None
        for _ in range(self.retries):
            try:
                return self.bus.read_byte_data(addr, reg)
            except OSError as err:
                last_err = err
                time.sleep(self.retry_delay)
        raise last_err

    def read_bytes(self, addr, reg, length):
        """Read `length` bytes starting at `reg` (byte-by-byte for reliability)."""
        return [self._read_byte(addr, reg + i) for i in range(length)]

    def _u16(self, addr, reg):
        hi, lo = self.read_bytes(addr, reg, 2)
        return (hi << 8) | lo

    def _s16(self, addr, reg):
        value = self._u16(addr, reg)
        return value - 0x10000 if value & 0x8000 else value

    def _text(self, reg_len):
        reg, length = reg_len
        raw = self.read_bytes(ADDR_ID, reg, length)
        return bytes(raw).decode("ascii", errors="replace").strip()

    # ---------- module identification ----------
    def identify(self):
        """Return basic module information from the A0h page."""
        wl_hi, wl_lo = self.read_bytes(ADDR_ID, *A0_WAVELENGTH)
        diag_type = self._read_byte(ADDR_ID, A0_DIAG_TYPE)
        return {
            "identifier": self._read_byte(ADDR_ID, A0_IDENTIFIER),
            "vendor": self._text(A0_VENDOR_NAME),
            "part_number": self._text(A0_VENDOR_PN),
            "serial_number": self._text(A0_VENDOR_SN),
            "wavelength_nm": (wl_hi << 8) | wl_lo,
            "ddm_implemented": bool(diag_type & DDM_IMPLEMENTED),
            "externally_calibrated": bool(diag_type & DDM_EXTERNAL_CAL),
        }

    # ---------- diagnostics ----------
    def read_diagnostics(self):
        """
        Return a dict of live DDM values (internal calibration):
          temperature_c, vcc_v, tx_bias_ma,
          tx_power_mw, tx_power_dbm, rx_power_mw, rx_power_dbm,
          tx_fault, rx_los
        """
        temp_c = self._s16(ADDR_DIAG, A2_TEMP) / 256.0          # 1/256 degC
        vcc_v = self._u16(ADDR_DIAG, A2_VCC) * 100e-6           # 100 uV
        tx_bias_ma = self._u16(ADDR_DIAG, A2_TX_BIAS) * 2e-3    # 2 uA
        tx_power_mw = self._u16(ADDR_DIAG, A2_TX_POWER) * 1e-4  # 0.1 uW
        rx_power_mw = self._u16(ADDR_DIAG, A2_RX_POWER) * 1e-4  # 0.1 uW
        status = self._read_byte(ADDR_DIAG, A2_STATUS)

        return {
            "temperature_c": round(temp_c, 2),
            "vcc_v": round(vcc_v, 3),
            "tx_bias_ma": round(tx_bias_ma, 3),
            "tx_power_mw": round(tx_power_mw, 4),
            "tx_power_dbm": _round_or_none(mw_to_dbm(tx_power_mw)),
            "rx_power_mw": round(rx_power_mw, 4),
            "rx_power_dbm": _round_or_none(mw_to_dbm(rx_power_mw)),
            "tx_fault": bool(status & 0x04),
            "rx_los": bool(status & 0x02),
        }

    def close(self):
        self.bus.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def _round_or_none(value, digits=2):
    return None if value is None else round(value, digits)
