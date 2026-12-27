"""Receive-only CC1101 driver (SPI0 CE0, 26 MHz crystal)."""
import time

XTAL_HZ = 26_000_000
# Config registers
IOCFG0, PKTCTRL0, FREQ2, MDMCFG2, MCSM0 = 0x02, 0x08, 0x0D, 0x12, 0x18
# Command strobes
SRES, SRX, SIDLE = 0x30, 0x34, 0x36
# Status registers
VERSION, RSSI, MARCSTATE = 0x31, 0x34, 0x35


class CC1101:
    def __init__(self, spi=None):
        if spi is None:
            import spidev
            spi = spidev.SpiDev()
            spi.open(0, 0)
            spi.max_speed_hz = 500_000
        self.spi = spi

    def strobe(self, command):
        self.spi.xfer2([command])

    def write(self, address, value):
        self.spi.xfer2([address, value])

    def status(self, address):
        return self.spi.xfer2([address | 0xC0, 0])[1]

    def reset(self):
        """Reset, check the chip answers, apply OOK receive settings."""
        self.strobe(SRES)
        time.sleep(0.01)
        version = self.status(VERSION)
        if version in (0x00, 0xFF):
            raise RuntimeError(f"CC1101 not responding (VERSION 0x{version:02X}), check wiring")
        self.write(IOCFG0, 0x0D)    # raw data out on GDO0
        self.write(PKTCTRL0, 0x32)  # asynchronous serial mode, FIFO unused
        self.write(MDMCFG2, 0x30)   # ASK/OOK, no sync word
        self.write(MCSM0, 0x18)     # calibrate on every IDLE -> RX
        return version

    def receive(self, mhz):
        """Tune to a frequency and enter receive mode."""
        if not any(lo <= mhz <= hi for lo, hi in ((300, 348), (387, 464), (779, 928))):
            raise ValueError("CC1101 range is 300-348, 387-464 or 779-928 MHz")
        self.strobe(SIDLE)
        word = round(mhz * 1e6 * 65536 / XTAL_HZ)
        for offset, shift in enumerate((16, 8, 0)):
            self.write(FREQ2 + offset, (word >> shift) & 0xFF)
        self.strobe(SRX)
        time.sleep(0.005)

    def state(self):
        return self.status(MARCSTATE) & 0x1F

    def rssi_dbm(self):
        raw = self.status(RSSI)
        return (raw - 256 if raw >= 128 else raw) / 2 - 74

    def close(self):
        self.strobe(SIDLE)
        self.spi.close()
