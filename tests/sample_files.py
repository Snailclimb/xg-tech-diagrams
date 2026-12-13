"""Validate gallery images and draw.io previews without external codecs."""
import struct
import zlib
from pathlib import Path
from typing import Optional


def check_sample(path: Path, width: Optional[int] = None, height: Optional[int] = None,
                 *, drawio_preview: bool = False) -> None:
    def require(ok, message):
        if not ok:
            raise ValueError(f"{path.name}: {message}")

    require(path.is_file() and not path.is_symlink(), "expected a regular file")
    if drawio_preview:
        require(path.suffix == ".png", "expected PNG preview")
    else:
        require(width and height and width > 0 and height > 0, "invalid gallery dimensions")
    data = path.read_bytes()
    if path.suffix == ".webp":
        require(len(data) >= 20, "truncated WebP")
        riff, size, fmt, tag, n = struct.unpack_from("<4sI4s4sI", data)
        require(riff == b"RIFF" and fmt == b"WEBP" and size + 8 == len(data),
                "invalid WebP header or length")
        require(20 + n + n % 2 == len(data) and (n % 2 == 0 or data[-1] == 0),
                "truncated WebP, invalid padding or extra chunks")
        if tag == b"VP8 ":
            require(n > 10 and not data[20] & 1 and data[23:26] == b"\x9d\x01\x2a",
                    "invalid VP8 key frame")
            w, h = struct.unpack_from("<HH", data, 26)
            dimensions = (w & 0x3fff, h & 0x3fff)
        else:
            require(tag == b"VP8L" and n > 5 and data[20] == 0x2f and data[24] < 32,
                    "expected one VP8 or VP8L chunk")
            bits = int.from_bytes(data[21:25], "little")
            dimensions = (1 + (bits & 0x3fff), 1 + ((bits >> 14) & 0x3fff))
        require(dimensions == (width, height), "WebP dimensions differ from gallery")
        return

    require(path.suffix == ".png" and data.startswith(b"\x89PNG\r\n\x1a\n"), "invalid PNG")
    offset, pixels = 8, bytearray()
    while True:
        require(offset + 12 <= len(data), "truncated PNG or missing IEND")
        n, tag = struct.unpack_from(">I4s", data, offset)
        end = offset + 8 + n
        require(end + 4 <= len(data), "truncated PNG chunk")
        require(zlib.crc32(data[offset + 4:end]) == int.from_bytes(data[end:end + 4], "big"),
                f"bad CRC on {tag!r}")
        payload = data[offset + 8:end]
        if offset == 8:
            require(tag == b"IHDR" and n == 13, "missing or malformed IHDR")
            # Desktop exports use RGB or RGBA. Keep gallery files strictly RGBA.
            channels = {b"\x08\x06\0\0\0": 4}
            if drawio_preview:
                channels[b"\x08\x02\0\0\0"] = 3
            require(payload[8:] in channels,
                    "unexpected PNG color type, bit depth or interlacing")
            bytes_per_pixel = channels[payload[8:]]
            dimensions = struct.unpack_from(">II", payload)
            if drawio_preview:
                width, height = dimensions
                require(0 < width * height <= 32_000_000, "invalid preview dimensions")
            else:
                require(dimensions == (width, height), "PNG dimensions differ from gallery")
        elif not drawio_preview and offset == 33 and (tag == b"sRGB" or path.parent.name == "samples"):
            require(tag == b"sRGB" and n == 1 and payload[0] < 4, "expected sRGB after IHDR")
        elif tag == b"IDAT":
            pixels.extend(payload)
        else:
            require(tag == b"IEND" and n == 0 and pixels and end + 4 == len(data),
                    f"extra chunk {tag!r}, missing IDAT or invalid PNG ending")
            break
        offset = end + 4

    size = (bytes_per_pixel * width + 1) * height
    stream = zlib.decompressobj()
    try:
        decoded = stream.decompress(pixels, size + 1)
    except zlib.error as exc:
        raise ValueError(f"{path.name}: corrupt IDAT") from exc
    require(stream.eof and not stream.unused_data and len(decoded) == size,
            "incomplete or oversized PNG image data")
