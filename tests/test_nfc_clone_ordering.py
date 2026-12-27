import unittest

from pocketpi import nfc_clone

UID = bytes.fromhex("19DE4E14")
GOOD_KEY = bytes.fromhex("FFFFFFFFFFFF")


class CascadingTag:
    def __init__(self):
        self.blocks = {i: bytes(16) for i in range(64)}
        self.dead = False

    def authenticate(self, uid, block, key, key_b=False):
        return not self.dead and uid == UID and key == GOOD_KEY

    def read_block(self, block):
        return self.blocks[block]

    def write_block(self, block, data):
        if block == 0:
            self.dead = True
            return False
        self.blocks[block] = data
        return True


class OrderingTest(unittest.TestCase):
    def test_block_zero_failing_no_longer_takes_down_the_rest(self):
        source = {"uid": "19:DE:4E:14", "blocks": {str(i): ("00" * 16) if i else "FF" * 16
                                                    for i in range(64)}}
        tag = CascadingTag()
        written, skipped = nfc_clone.write(tag, UID, source)
        self.assertEqual(skipped, [0])
        self.assertEqual(len(written), 63)


if __name__ == "__main__":
    unittest.main()
