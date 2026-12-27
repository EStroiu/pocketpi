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

    print("\nConfiguring 433.92 MHz...")

    frequency = radio.set_frequency(433.92)

    print(f"Configured: {frequency / 1e6:.4f} MHz")
    print("Register verification successful.")

    print("\nMARCSTATE:", hex(
        radio.read_status(radio.MARCSTATE)
    ))

finally:
    radio.close()
