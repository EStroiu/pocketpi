import spidev
import time

spi = spidev.SpiDev()
spi.open(0, 0)
spi.max_speed_hz = 100000
spi.mode = 0

def read_register(address):
    response = spi.xfer2([address | 0x80, 0x00])
    return response[1]

try:
    time.sleep(0.1)

    print("CC1101 Configuration Registers")
    print("-" * 35)

    for address in range(0x00, 0x2F):
        value = read_register(address)
        print(f"Register 0x{address:02X}: 0x{value:02X}")

finally:
    spi.close()
