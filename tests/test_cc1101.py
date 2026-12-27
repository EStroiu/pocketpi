import unittest

from pocketpi.drivers.cc1101 import CC1101


class FakeSPI:
    def __init__(self, reply=0):
        self.reply, self.sent = reply, []

    def xfer2(self, data):
        self.sent.append(list(data))
        return [0] + [self.reply] * (len(data) - 1)


class CC1101Test(unittest.TestCase):
    def test_rssi_conversion(self):
        self.assertEqual(CC1101(FakeSPI(0xDB)).rssi_dbm(), -92.5)

    def test_frequency_registers(self):
        spi = FakeSPI()
        CC1101(spi).receive(433.92)
        self.assertEqual(spi.sent[1:4], [[0x0D, 0x10], [0x0E, 0xB0], [0x0F, 0x71]])

    def test_missing_chip_is_reported(self):
        with self.assertRaises(RuntimeError):
            CC1101(FakeSPI(0x00)).reset()


if __name__ == "__main__":
    unittest.main()
