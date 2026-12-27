import unittest

from pocketpi.drivers.pn532 import NFCReader


class FlakyChip:
    def __init__(self, fail_times):
        self.fail_times = fail_times
        self.calls = 0

    def read_passive_target(self, timeout=0.5):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise RuntimeError("Response frame preamble does not contain 0x00FF!")
        return bytes.fromhex("19DE4E14")


class AlwaysFailsChip(FlakyChip):
    def __init__(self):
        super().__init__(fail_times=999)


class PN532RetryTest(unittest.TestCase):
    def _bare_reader(self):
        return NFCReader.__new__(NFCReader)

    def test_recovers_after_transient_glitches(self):
        reader = self._bare_reader()
        reader.chip = FlakyChip(fail_times=2)
        uid = reader.read_uid_raw()
        self.assertEqual(uid.hex().upper(), "19DE4E14")
        self.assertEqual(reader.chip.calls, 3)

    def test_gives_up_after_repeated_failures(self):
        reader = self._bare_reader()
        reader.chip = AlwaysFailsChip()
        with self.assertRaises(RuntimeError):
            reader.read_uid_raw()


if __name__ == "__main__":
    unittest.main()
