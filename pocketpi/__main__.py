"""Run with: python -m pocketpi"""
import time
from contextlib import closing

from . import captures
from .drivers.cc1101 import CC1101
from .drivers.pn532 import NFCReader


def hardware_check():
    try:
        with closing(CC1101()) as radio:
            version = radio.reset()
            radio.receive(433.92)
            print(f"CC1101 OK  version 0x{version:02X}, state 0x{radio.state():02X} (0x0D = receiving)")
    except Exception as error:
        print(f"CC1101 FAIL  {error}")
    try:
        with closing(NFCReader()) as reader:
            print(f"PN532  OK  firmware {reader.firmware()}")
    except Exception as error:
        print(f"PN532  FAIL  {error}")


def read_tag():
    with closing(NFCReader()) as reader:
        print("Hold a tag to the reader (Ctrl+C to cancel)...")
        uid = None
        while uid is None:
            uid = reader.read_uid()
    print(f"UID: {uid}")
    print(f"Saved to {captures.save('nfc', {'uid': uid})}")


def signal_meter():
    mhz = float(input("Frequency in MHz [433.92]: ") or 433.92)
    with closing(CC1101()) as radio:
        radio.reset()
        radio.receive(mhz)
        print("Press Ctrl+C to stop.")
        peak = -200.0
        while True:
            samples = []
            for _ in range(50):
                samples.append(radio.rssi_dbm())
                time.sleep(0.005)
            now = max(samples)
            peak = max(peak, now)
            bar = "#" * max(0, int((now + 110) / 2))
            print(f"{now:7.1f} dBm  peak {peak:7.1f}  {bar}")


ACTIONS = {
    "1": ("Hardware check", hardware_check),
    "2": ("Read and save NFC tag", read_tag),
    "3": ("Sub-GHz signal meter", signal_meter),
}


def main():
    while True:
        print("\n=== PocketPi ===")
        for key, (name, _) in ACTIONS.items():
            print(f"{key}. {name}")
        print("0. Exit")
        try:
            choice = input("> ").strip()
            if choice == "0":
                return
            if choice in ACTIONS:
                ACTIONS[choice][1]()
        except KeyboardInterrupt:
            print()
        except EOFError:
            return
        except Exception as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    main()
