"""Draw plugin/.claude-plugin/icon.png: a white cross with a pulse line. Standard library only."""

import struct
import zlib
from pathlib import Path

SIZE = 512
PULSE = [(0.27, 0.5), (0.40, 0.5), (0.455, 0.39), (0.53, 0.62), (0.59, 0.5), (0.73, 0.5)]


def box(x, y, w, h, r):
    dx, dy = max(abs(x - 0.5) - w + r, 0), max(abs(y - 0.5) - h + r, 0)
    return (dx * dx + dy * dy) ** 0.5 - r


def pulse(x, y):
    best = 9.0
    for (ax, ay), (bx, by) in zip(PULSE, PULSE[1:]):
        t = max(0, min(1, ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2)))
        best = min(best, ((x - ax - t * (bx - ax)) ** 2 + (y - ay - t * (by - ay)) ** 2) ** 0.5)
    return best - 0.022


def cover(distance):
    return max(0.0, min(1.0, 0.5 - distance * SIZE))


rows = bytearray()
for j in range(SIZE):
    rows.append(0)
    for i in range(SIZE):
        x, y = (i + 0.5) / SIZE, (j + 0.5) / SIZE
        green = (15 + 10 * y, 122 - 30 * y, 92 - 20 * y)
        white = cover(min(box(x, y, 0.115, 0.32, 0.05), box(x, y, 0.32, 0.115, 0.05))) * (1 - cover(pulse(x, y)))
        rows += bytes(round(c + (255 - c) * white) for c in green)


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(bytes(rows), 9)) + chunk(b"IEND", b"")
Path(__file__).resolve().parents[1].joinpath("plugin/.claude-plugin/icon.png").write_bytes(png)
