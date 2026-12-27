"""Thin wrapper around Adafruit's PN532 I2C library."""


class NFCReader:
    def __init__(self):
        import board
        import busio
        from adafruit_pn532.i2c import PN532_I2C

        self.i2c = busio.I2C(board.SCL, board.SDA)
        self.chip = PN532_I2C(self.i2c, debug=False)
        self.chip.SAM_configuration()

    def firmware(self):
        _, version, revision, _ = self.chip.firmware_version
        return f"{version}.{revision}"

    def read_uid(self, timeout=0.5):
        """Return the UID as 'AA:BB:..', or None if no tag is present."""
        uid = self.chip.read_passive_target(timeout=timeout)
        return None if uid is None else ":".join(f"{b:02X}" for b in uid)

    def close(self):
        self.i2c.deinit()
