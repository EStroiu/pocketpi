import spidev

spi = spidev.SpiDev()
spi.open(0, 0)
spi.max_speed_hz = 100000
spi.mode = 0

def read_reg(address):
    return spi.xfer2([address | 0x80, 0x00])[1]

try:
    f2 = read_reg(0x0D)
    f1 = read_reg(0x0E)
    f0 = read_reg(0x0F)

    frequency_word = (f2 << 16) | (f1 << 8) | f0
    frequency = 26_000_000 * frequency_word / 65536

    print(f"FREQ2: 0x{f2:02X}")
    print(f"FREQ1: 0x{f1:02X}")
    print(f"FREQ0: 0x{f0:02X}")
    print(f"Calculated frequency: {frequency / 1e6:.4f} MHz")

finally:
    spi.close()
