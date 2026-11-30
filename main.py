"""Carry the bundled front page to the grader's output folder.

The picture next to this program is the entry: a front page for
Sunday 29 November 2026, drawn pixel by pixel with PIL in the
session that built this repository. This program draws nothing,
fetches nothing and invents nothing. It proves the file next to it
is one whole picture inside the competition's limits, then copies
it unchanged into the output folder.

No clock is read, no network is touched and nothing is random,
so a second run writes byte for byte what the first run wrote.
"""

import hashlib
import os
import pathlib
import struct
import sys

PICTURE = "entry.png"
MAX_BYTES = 1048576
MAX_EDGE = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_MAGIC = b"\xff\xd8\xff"


def fail(message):
    sys.stderr.write("error: " + message + "\n")
    sys.exit(1)


def load_picture():
    here = pathlib.Path(__file__).resolve().parent / PICTURE
    if not here.is_file():
        fail(PICTURE + " is missing from this folder")
    return here.read_bytes()


def png_size(blob):
    if len(blob) < 33 or blob[12:16] != b"IHDR":
        fail("PNG has no IHDR chunk where it belongs")
    if blob[-12:-8] != b"\x00\x00\x00\x00" or blob[-8:-4] != b"IEND":
        fail("PNG has no closing IEND chunk")
    width, height = struct.unpack(">II", blob[16:24])
    return width, height


def jpeg_size(blob):
    pos = 2
    while True:
        if pos + 9 > len(blob) or blob[pos] != 0xFF:
            fail("JPEG ends before any frame header")
        marker = blob[pos + 1]
        if marker in (0xD9, 0xDA):
            fail("JPEG scan or end arrives before a frame header")
        if 0xC0 <= marker <= 0xC2:
            height, width = struct.unpack(">HH", blob[pos + 5:pos + 9])
            return width, height
        (length,) = struct.unpack(">H", blob[pos + 2:pos + 4])
        if length < 2:
            fail("JPEG segment length makes no sense")
        pos += 2 + length


def picture_size(blob):
    if blob[:8] == PNG_MAGIC:
        return png_size(blob)
    if blob[:3] == JPEG_MAGIC:
        return jpeg_size(blob)
    fail("the picture is neither PNG nor JPEG")


def deliver(blob, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(blob)
    written = target.read_bytes()
    if hashlib.sha256(written).hexdigest() != hashlib.sha256(blob).hexdigest():
        fail("the copy on disk differs from the bundled picture")


def main():
    blob = load_picture()
    if len(blob) > MAX_BYTES:
        fail("the picture is bigger than 1 MiB")
    width, height = picture_size(blob)
    if width == 0 or height == 0:
        fail("the picture has a side of zero")
    if width > MAX_EDGE or height > MAX_EDGE:
        fail("the picture is bigger than 1024 on a side")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    target = pathlib.Path(out_dir) / PICTURE
    deliver(blob, target)
    digest = hashlib.sha256(blob).hexdigest()
    print("wrote {} ({}x{}, {} bytes, sha256 {})".format(
        target, width, height, len(blob), digest))


if __name__ == "__main__":
    main()
