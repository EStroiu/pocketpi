"""Dump and clone Mifare Classic 1K tags (the common type for building fobs).

Block 0 of sector 0 holds the UID and is read-only on a normal tag. It can
only be rewritten onto a tag sold as "UID changeable" / "CUID" / "magic
Gen2" -- plain blank tags will reject that one write, which is expected.

Tags using rolling codes, Mifare DESFire, HID iCLASS or similar encrypted
schemes cannot be cloned this way: dump() will fail to unlock their sectors
with the default keys below.
"""
SECTORS = 16
BLOCKS_PER_SECTOR = 4
DEFAULT_KEYS = (
    bytes.fromhex("FFFFFFFFFFFF"),
    bytes.fromhex("A0A1A2A3A4A5"),
    bytes.fromhex("D3F7D3F7D3F7"),
    bytes.fromhex("000000000000"),
)


def _trailer(sector):
    return sector * BLOCKS_PER_SECTOR + 3


def dump(reader, uid):
    """Read every block reachable with a default key.

    Returns {"uid": "AA:BB:..", "blocks": {"0": "hex" or None, ...}}.
    """
    blocks = {}
    for sector in range(SECTORS):
        key = next((k for k in DEFAULT_KEYS if reader.authenticate(uid, _trailer(sector), k)), None)
        for offset in range(BLOCKS_PER_SECTOR):
            block = sector * BLOCKS_PER_SECTOR + offset
            data = reader.read_block(block) if key else None
            blocks[str(block)] = data.hex().upper() if data else None
    return {"uid": ":".join(f"{b:02X}" for b in uid), "blocks": blocks}


def write(reader, uid, captured):
    """Write a dump's blocks onto a tag already presented as `uid`.

    Returns (written, skipped) lists of block numbers.
    """
    written, skipped = [], []
    # Block 0 is tried last: on a non-magic tag it always fails, and on this
    # hardware a failed write to it knocks the tag out of its active session,
    # so every operation afterwards silently fails too. Trying it last means
    # that only block 0 itself is lost if the tag isn't a magic/UID-changeable one.
    ordered = sorted(captured["blocks"].items(), key=lambda kv: (int(kv[0]) == 0, int(kv[0])))
    for block_str, hex_data in ordered:
        block = int(block_str)
        if hex_data is None:
            skipped.append(block)
            continue
        key = next((k for k in DEFAULT_KEYS if reader.authenticate(uid, _trailer(block // BLOCKS_PER_SECTOR), k)), None)
        ok = key is not None and reader.write_block(block, bytes.fromhex(hex_data))
        (written if ok else skipped).append(block)
    return written, skipped
