"""Build RoSense's original controller mark with Python's standard library.

The scanline rasterizer supersamples vector geometry for small window icons.
Run from any directory. There are no runtime imaging dependencies.
"""
from math import cos, pi, sin
from pathlib import Path
import struct
import zlib

ASSETS = Path(__file__).resolve().parents[1] / 'rosense' / 'assets'


def png(size):
    scale = 4
    width = size * scale
    pixels = bytearray(width * width * 4)

    def polygon(points, color):
        points = [(x * width / 256, y * width / 256) for x, y in points]
        for y in range(max(0, int(min(p[1] for p in points))),
                       min(width, int(max(p[1] for p in points)) + 1)):
            scan = y + .5
            intersections = []
            for i, (ax, ay) in enumerate(points):
                bx, by = points[(i + 1) % len(points)]
                if min(ay, by) <= scan < max(ay, by):
                    intersections.append(ax + (scan - ay) * (bx - ax) / (by - ay))
            intersections.sort()
            for a, b in zip(intersections[::2], intersections[1::2]):
                start, end = max(0, int(a + .5)), min(width, int(b + .5))
                offset = (y * width + start) * 4
                pixels[offset:offset + (end - start) * 4] = bytes(color) * (end - start)

    def circle(x, y, radius, color):
        polygon([(x + cos(i * pi / 40) * radius, y + sin(i * pi / 40) * radius)
                 for i in range(80)], color)

    def rounded(x, y, w, h, radius, color):
        points = []
        for cx, cy, start in ((x + w - radius, y + radius, -90),
                              (x + w - radius, y + h - radius, 0),
                              (x + radius, y + h - radius, 90),
                              (x + radius, y + radius, 180)):
            points.extend((cx + radius * cos((start + i * 90 / 20) * pi / 180),
                           cy + radius * sin((start + i * 90 / 20) * pi / 180))
                          for i in range(21))
        polygon(points, color)

    navy = (25, 42, 54, 255)
    mint = (121, 228, 193, 255)
    white = (237, 244, 247, 255)
    rounded(4, 4, 248, 248, 60, navy)
    # Rounded controller silhouette with two outward-facing grips.
    points = [(77, 77), (104, 74), (128, 81), (152, 74), (179, 77)]
    # Cubic Beziers make the handles and shoulder contours.
    def curve(a, b, c, d):
        for i in range(1, 25):
            t = i / 24
            points.append(((1-t)**3*a[0] + 3*(1-t)**2*t*b[0] + 3*(1-t)*t*t*c[0] + t**3*d[0],
                           (1-t)**3*a[1] + 3*(1-t)**2*t*b[1] + 3*(1-t)*t*t*c[1] + t**3*d[1]))
    curve((179, 77), (206, 77), (210, 103), (220, 151))
    curve((220, 151), (235, 212), (204, 213), (178, 174))
    curve((178, 174), (163, 152), (155, 154), (128, 154))
    curve((128, 154), (101, 154), (93, 152), (78, 174))
    curve((78, 174), (52, 213), (21, 212), (36, 151))
    curve((36, 151), (46, 103), (50, 77), (77, 77))
    polygon(points, white)
    rounded(104, 91, 48, 29, 7, mint)
    rounded(66, 101, 12, 40, 3, navy)
    rounded(52, 115, 40, 12, 3, navy)
    for x, y in ((181, 107), (195, 121), (181, 135), (167, 121)):
        circle(x, y, 6, navy)
    circle(101, 151, 13, navy)
    circle(155, 151, 13, navy)
    circle(128, 137, 4, mint)

    raw = bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            rgba = [pixels[((y*scale+dy)*width+x*scale+dx)*4:
                           ((y*scale+dy)*width+x*scale+dx)*4+4]
                    for dy in range(scale) for dx in range(scale)]
            alpha = sum(p[3] for p in rgba)
            raw.extend([round(sum(p[c]*p[3] for p in rgba) / alpha) if alpha else 0
                        for c in range(3)] + [round(alpha / (scale*scale))])

    def chunk(name, data):
        return struct.pack('>I', len(data)) + name + data + struct.pack('>I', zlib.crc32(name + data))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', size, size, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes(raw), 9)) + chunk(b'IEND', b''))


def main():
    ASSETS.mkdir(exist_ok=True)
    sizes = (16, 32, 48, 64, 128, 256)
    images = [png(n) for n in sizes]
    directory, offset = [], 6 + 16 * len(sizes)
    for size, data in zip(sizes, images):
        (ASSETS / f'controller-{size}.png').write_bytes(data)
        directory.append(struct.pack('<4B2H2I', size % 256, size % 256, 0, 0, 1, 32, len(data), offset))
        offset += len(data)
    (ASSETS / 'controller.ico').write_bytes(struct.pack('<3H', 0, 1, len(sizes))
                                          + b''.join(directory) + b''.join(images))


if __name__ == '__main__':
    main()
