import unittest

from pocketpi import nfc_clone


class UnlockableReader:
    def __init__(self):
        self.written = {}

    def gen1a_unlock(self):
        return True

    def write_block(self, block, data):
        self.written[block] = data
        return True


class RefusesUnlockReader:
    def gen1a_unlock(self):
        return False

    def write_block(self, block, data):
        raise AssertionError("should never be called if unlock failed")


class Gen1aTest(unittest.TestCase):
    def setUp(self):
        self.dump = {"uid": "19:DE:4E:14",
                     "blocks": {str(i): ("AB" * 16) for i in range(64)}}

    def test_writes_every_block_including_zero_when_unlocked(self):
        reader = UnlockableReader()
        unlocked, written, skipped = nfc_clone.write_gen1a(reader, self.dump)
        self.assertTrue(unlocked)
        self.assertEqual(len(written), 64)
        self.assertIn(0, written)
        self.assertEqual(skipped, [])

    def test_writes_nothing_and_reports_failure_when_unlock_refused(self):
        reader = RefusesUnlockReader()
        unlocked, written, skipped = nfc_clone.write_gen1a(reader, self.dump)
        self.assertFalse(unlocked)
        self.assertEqual(written, [])
        self.assertEqual(len(skipped), 64)


if __name__ == "__main__":
    unittest.main()
