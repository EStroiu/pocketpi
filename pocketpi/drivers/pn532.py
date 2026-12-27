"""Thin wrapper around Adafruit's PN532 I2C library.

These cheap I2C breakout boards occasionally glitch on a single command,
and this board's RSTO pin isn't wired to the Pi, so there's no hardware
reset available if the chip gets confused mid-session. Every call here
retries a couple of times before giving up, to ride out that flakiness.
"""
import time


class NFCReader:
    def __init__(self, attempts=3, delay=0.3):
        import board
        import busio
        from adafruit_pn532.i2c import PN532_I2C

        self.i2c = busio.I2C(board.SCL, board.SDA)
        self._init_chip(PN532_I2C, attempts, delay)

    def _init_chip(self, PN532_I2C, attempts, delay):
        last_error = None
        for _ in range(attempts):
            try:
                self.chip = PN532_I2C(self.i2c, debug=False)
                self.chip.SAM_configuration()
                return
            except Exception as error:
                last_error = error
                time.sleep(delay)
        raise RuntimeError(f"PN532 did not respond after {attempts} attempts: {last_error}")

    def _call(self, fn, *args, attempts=3, delay=0.15, **kwargs):
        last_error = None
        for _ in range(attempts):
            try:
                return fn(*args, **kwargs)
            except Exception as error:
                last_error = error
                time.sleep(delay)
        raise RuntimeError(f"PN532 command failed after {attempts} attempts: {last_error}")

    def firmware(self):
        _, version, revision, _ = self._call(lambda: self.chip.firmware_version)
        return f"{version}.{revision}"

    def read_uid_raw(self, timeout=0.5):
        """Return the UID as raw bytes, or None if no tag is present."""
        return self._call(self.chip.read_passive_target, timeout=timeout)

    def read_uid(self, timeout=0.5):
        """Return the UID as 'AA:BB:..', or None if no tag is present."""
        uid = self.read_uid_raw(timeout=timeout)
        return None if uid is None else ":".join(f"{b:02X}" for b in uid)

    def authenticate(self, uid, block, key, key_b=False):
        """Authenticate a block with a 6-byte key. True on success."""
        return self._call(self.chip.mifare_classic_authenticate_block, uid, block, 0x61 if key_b else 0x60, key)

    def read_block(self, block):
        return self._call(self.chip.mifare_classic_read_block, block)

    def write_block(self, block, data):
        return self._call(self.chip.mifare_classic_write_block, block, data)

    def read_ultralight_page(self, page):
        """Read a 4-byte Ultralight/NTAG page. No key needed."""
        return self._call(self.chip.ntag2xx_read_block, page)

    def write_ultralight_page(self, page, data):
        return self._call(self.chip.ntag2xx_write_block, page, data)

    def gen1a_unlock(self):
        """Attempt the Gen1a magic-card backdoor: a non-standard 7-bit
        0x40 command followed by a normal 0x43 command. If the card
        accepts it, every block -- including block 0 -- can be written
        with no authentication for the rest of this session.

        This is the sequence used by libnfc's nfc-mfclassic and widely
        reproduced for the PN532, but it is NOT verified against this
        hardware. A True return means the chip accepted sending it, not
        a guarantee the card is unlocked -- confirm with a real write.
        Some Gen1a batches need an extra HALT/CRC-disable step before
        this; if it reports success here but writes still fail, that's
        the next thing to add.
        """
        bitframing = [0x63, 0x3D]
        try:
            self._call(self.chip.call_function, 0x08, params=bitframing + [0x07], response_length=0)
            step1 = self._call(self.chip.call_function, 0x42, params=[0x40], response_length=1)
            self._call(self.chip.call_function, 0x08, params=bitframing + [0x00], response_length=0)
            if step1 is None:
                return False
            step2 = self._call(self.chip.call_function, 0x42, params=[0x43], response_length=1)
            return step2 is not None
        except Exception:
            return False

    def close(self):
        self.i2c.deinit()
