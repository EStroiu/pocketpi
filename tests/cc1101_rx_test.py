
import time
from flipperpi.cc1101 import CC1101


radio = CC1101()

try:
    print("Resetting CC1101...")
    radio.reset()

    identity = radio.identify()

    print(f"PARTNUM: 0x{identity['partnum']:02X}")
    print(f"VERSION: 0x{identity['version']:02X}")

    if identity["partnum"] != 0x00:
        raise RuntimeError("Unexpected CC1101 PARTNUM")

    if identity["version"] == 0x00:
        raise RuntimeError("Invalid CC1101 VERSION")

    print("\nStarting receiver...")

    frequency = radio.start_rx(433.92)

    print(f"Frequency: {frequency / 1e6:.4f} MHz")
    print(f"MARCSTATE: 0x{radio.get_marcstate():02X}")

    print("\nListening for RF activity.")
    print("Press CTRL+C to stop.\n")

    while True:
        rssi_raw = radio.read_rssi_raw()
        rssi_dbm = radio.read_rssi_dbm()

        print(
            f"RSSI: {rssi_dbm:7.1f} dBm "
            f"(raw: 0x{rssi_raw:02X})",
            end="\r",
            flush=True
        )

        time.sleep(0.2)

except KeyboardInterrupt:
    print("\n\nStopping receiver...")

finally:
    try:
        if radio.rx_active:
            radio.stop_rx()
            print("Radio returned to IDLE.")
    finally:
        radio.close()
