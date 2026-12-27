import spidev
import time

# CC1101 configuration
FREQ2 = 0x0D
FREQ1 = 0x0E
FREQ0 = 0x0F

TARGET_FREQUENCY = 433.92
CRYSTAL_FREQUENCY = 26_000_000

spi = spidev.SpiDev()
spi.open(0, 0)
spi.max_speed_hz = 100000
spi.mode = 0

def write_register(address, value):
    spi.xfer2([address, value])

def read_register(address):
    return spi.xfer2([address | 0x80, 0x00])[1]

try:
    print("Resetting CC1101...")

    # Reset radio
    spi.xfer2([0x30])
    time.sleep(0.1)

    # Calculate frequency register value
    frequency_word = round(
        TARGET_FREQUENCY * 1_000_000
        * 65536 / CRYSTAL_FREQUENCY
    )

    registers = [
        (FREQ2, (frequency_word >> 16) & 0xFF),
        (FREQ1, (frequency_word >> 8) & 0xFF),
        (FREQ0, frequency_word & 0xFF),
    ]

    print("Writing frequency registers...")

    for address, value in registers:
        write_register(address, value)

    time.sleep(0.01)

    print("\nVerifying configuration:")

    for address, expected in registers:
        actual = read_register(address)

        print(
            f"Register 0x{address:02X}: "
            f"expected 0x{expected:02X}, "
            f"received 0x{actual:02X}"
        )

        if actual != expected:
            raise RuntimeError("Register verification failed")

    actual_word = (
        (read_register(FREQ2) << 16)
        | (read_register(FREQ1) << 8)
        | read_register(FREQ0)
    )

    actual_frequency = (
        CRYSTAL_FREQUENCY * actual_word / 65536
    )

    print(f"\nConfigured frequency: {actual_frequency / 1e6:.4f} MHz")
    print("Configuration verified successfully.")

finally:
    spi.close()
