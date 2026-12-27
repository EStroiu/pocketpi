import spidev
import time

spi = spidev.SpiDev()
spi.open(0, 0)
spi.max_speed_hz = 100000
spi.mode = 0

try:
    for i in range(5):
        partnum = spi.xfer2([0xF0, 0x00])
        version = spi.xfer2([0xF1, 0x00])

        print(f"PARTNUM raw: {partnum}")
        print(f"VERSION raw: {version}")

        time.sleep(0.2)

finally:
    spi.close()
