import spidev
import time

spi = spidev.SpiDev()

spi.open(0, 0)
spi.max_speed_hz = 500000
spi.mode = 0

def read_status_register(address):
    response = spi.xfer2([address | 0xC0, 0x00])
    return response[1]

try:
    time.sleep(0.1)

    partnum = read_status_register(0x30)
    version = read_status_register(0x31)

    print(f"CC1101 PARTNUM: 0x{partnum:02X}")
    print(f"CC1101 VERSION: 0x{version:02X}")

finally:
    spi.close()
