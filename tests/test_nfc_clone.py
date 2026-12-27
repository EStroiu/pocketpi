import unittest

from pocketpi import nfc_clone

UID = bytes.fromhex("D081010B")
GOOD_KEY = bytes.fromhex("FFFFFFFFFFFF")


class FakeTag:
    def __init__(self, blocks=None):
        self.blocks = blocks or {i: bytes([i]) * 16 for i in range(64)}
        self.authed = set()

    def authenticate(self, uid, block, key, key_b=False):
        ok = uid == UID and key == GOOD_KEY
        if ok:
            self.authed.add(block // 4)
        return ok

    def read_block(self, block):
        return self.blocks.get(block) if block // 4 in self.authed else None

    def write_block(self, block, data):
        if block // 4 not in self.authed:
            return False
        self.blocks[block] = data
        return True


class LockedBlockZero(FakeTag):
    def write_block(self, block, data):
        if block == 0:
            return False
        return super().write_block(block, data)


class NFCCloneTest(unittest.TestCase):
    def test_dump_reads_every_block_with_the_default_key(self):
        data = nfc_clone.dump(FakeTag(), UID)
        self.assertTrue(all(v is not None for v in data["blocks"].values()))
        self.assertEqual(data["blocks"]["5"], bytes([5] * 16).hex().upper())

    def test_dump_reports_unreadable_sectors(self):
        tag = FakeTag()

        def fail_sector_two(uid, block, key, key_b=False):
            return False if block // 4 == 2 else FakeTag.authenticate(tag, uid, block, key, key_b)

        tag.authenticate = fail_sector_two
        data = nfc_clone.dump(tag, UID)
        self.assertIsNone(data["blocks"]["8"])
        self.assertIsNotNone(data["blocks"]["4"])

    def test_write_round_trip_onto_a_blank_tag(self):
        source = nfc_clone.dump(FakeTag(), UID)
        blank = FakeTag(blocks={i: bytes(16) for i in range(64)})
        written, skipped = nfc_clone.write(blank, UID, source)
        self.assertEqual(skipped, [])
        self.assertEqual(len(written), 64)
        self.assertEqual(blank.blocks[5], bytes([5] * 16))

    def test_block_zero_is_skipped_on_a_non_magic_tag(self):
        source = nfc_clone.dump(FakeTag(), UID)
        blank = LockedBlockZero(blocks={i: bytes(16) for i in range(64)})
        written, skipped = nfc_clone.write(blank, UID, source)
        self.assertIn(0, skipped)
        self.assertEqual(len(written), 63)


if __name__ == "__main__":
    unittest.main()
