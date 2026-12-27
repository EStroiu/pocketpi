"""Run with: python -m pocketpi"""
import json
import time
from contextlib import closing

from . import captures, nfc_clone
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


def dump_tag():
    with closing(NFCReader()) as reader:
        print("Hold the SOURCE tag to the reader (Ctrl+C to cancel)...")
        uid = None
        while uid is None:
            uid = reader.read_uid_raw()
        print(f"UID: {':'.join(f'{b:02X}' for b in uid)}")
        print("Reading sectors with common default keys...")
        data = nfc_clone.dump(reader, uid)
    missing = sum(1 for v in data["blocks"].values() if v is None)
    print(f"Read {64 - missing}/64 blocks.")
    if missing > 4:
        print("Several sectors needed a non-default key -- this tag likely "
              "can't be cloned with default keys alone.")
    print(f"Saved to {captures.save('nfc-dump', data)}")


def clone_tag():
    dumps = sorted(captures.FOLDER.glob("nfc-dump-*.json"))
    if not dumps:
        print("No saved dumps yet. Run 'Dump NFC tag' first.")
        return
    latest = dumps[-1]
    print(f"Using {latest.name} (most recent dump).")
    captured = json.loads(latest.read_text())
    with closing(NFCReader()) as reader:
        print("Hold the BLANK/magic tag to the reader (Ctrl+C to cancel)...")
        uid = None
        while uid is None:
            uid = reader.read_uid_raw()
        written, skipped = nfc_clone.write(reader, uid, captured)
    print(f"Wrote {len(written)} blocks, skipped {len(skipped)}.")
    if 0 in skipped:
        print("Block 0 (the UID) didn't write -- that needs a tag sold as "
              "'UID changeable' / 'CUID' / 'magic Gen2', not a plain blank tag.")


def clone_gen1a():
    """Experimental: clone using the Gen1a backdoor unlock instead of
    normal authentication. See gen1a_unlock()'s docstring for caveats."""
    dumps = sorted(captures.FOLDER.glob("nfc-dump-*.json"))
    if not dumps:
        print("No saved dumps yet. Run 'Dump NFC tag' first.")
        return
    latest = dumps[-1]
    print(f"Using {latest.name} (most recent dump).")
    captured = json.loads(latest.read_text())
    with closing(NFCReader()) as reader:
        print("Hold the Gen1a blank tag to the reader (Ctrl+C to cancel)...")
        uid = None
        while uid is None:
            uid = reader.read_uid_raw()
        print("Trying the Gen1a backdoor unlock (experimental, unverified on this hardware)...")
        unlocked, written, skipped = nfc_clone.write_gen1a(reader, captured)
    if not unlocked:
        print("Backdoor unlock failed -- this tag probably isn't Gen1a, or the")
        print("sequence needs an extra step for this batch. Tell Claude the result.")
        return
    print(f"Unlock accepted. Wrote {len(written)} blocks, skipped {len(skipped)}.")
    if 0 in written:
        print("Block 0 (the UID) wrote too -- dump this tag back to confirm it stuck.")


def identify_tag():
    with closing(NFCReader()) as reader:
        print("Hold the tag to the reader (Ctrl+C to cancel)...")
        uid = None
        while uid is None:
            uid = reader.read_uid_raw()
        print(f"UID: {':'.join(f'{b:02X}' for b in uid)}  ({len(uid)}-byte UID)")
        if any(reader.authenticate(uid, 3, k) for k in nfc_clone.DEFAULT_KEYS):
            print("Type: Mifare Classic, sector 0 opens with a default key.")
            print("-> use 'Dump NFC tag' and 'Clone dump'.")
            return
        try:
            page4 = reader.read_ultralight_page(4)
        except Exception:
            page4 = None
        if page4 is not None:
            print("Type: Mifare Ultralight / NTAG -- no key needed to read.")
            print(f"Page 4: {page4.hex().upper()}")
            print("-> needs an Ultralight-style dump/clone (ask Claude to add it).")
        else:
            print("Type: unclear. Not a default-key Classic tag, and page 4 didn't")
            print("read as Ultralight either -- it may use custom keys on every")
            print("sector, which default-key cloning can't handle.")


def debug_write_test():
    """Write a known pattern to block 4 only -- never touches block 0 --
    to check whether writes work at all on this tag, with no shortcuts
    or swallowed exceptions."""
    test_pattern = bytes(range(16))
    with closing(NFCReader()) as reader:
        print("Hold the tag to the reader (Ctrl+C to cancel)...")
        uid = None
        while uid is None:
            uid = reader.read_uid_raw()
        print(f"UID: {':'.join(f'{b:02X}' for b in uid)}")
        for key in nfc_clone.DEFAULT_KEYS:
            try:
                authed = reader.authenticate(uid, 7, key)
            except Exception as error:
                print(f"  authenticate with {key.hex().upper()}: EXCEPTION {error}")
                continue
            print(f"  authenticate with {key.hex().upper()}: {authed}")
            if not authed:
                continue
            before = reader.read_block(4)
            print(f"  block 4 before: {before.hex().upper() if before else None}")
            try:
                result = reader.write_block(4, test_pattern)
            except Exception as error:
                print(f"  write_block(4, ...) raised: {error}")
                return
            print(f"  write_block(4, ...) returned: {result}")
            after = reader.read_block(4)
            print(f"  block 4 after:  {after.hex().upper() if after else None}")
            return
        print("No default key authenticated block 4's sector.")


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
    "4": ("Dump NFC tag (for cloning)", dump_tag),
    "5": ("Clone dump onto blank/magic (Gen2/CUID) tag", clone_tag),
    "8": ("Clone dump onto Gen1a magic tag (experimental)", clone_gen1a),
    "6": ("Identify tag type", identify_tag),
    "7": ("Debug: single-block write test", debug_write_test),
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
