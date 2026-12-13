"""Offline image normalization only; never acquires a frame or asserts freshness."""
from dataclasses import dataclass
import hashlib
import struct
import zlib

import cv2
import numpy as np

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_SOURCE_BYTES = 4_000_000
MAX_JPEG_BYTES = 1_000_000
MAX_PIXELS = 4_194_304

@dataclass(frozen=True)
class NormalizedSnapshot:
    jpeg: bytes
    original_sha256: str
    jpeg_sha256: str
    width: int
    height: int
    quality: int
    mean_abs_rgb: float

def _png_dimensions(raw):
    if not isinstance(raw, bytes) or not 33 <= len(raw) <= MAX_SOURCE_BYTES or not raw.startswith(PNG_SIGNATURE):
        raise ValueError("PNG_SOURCE_INVALID")
    pos = 8
    dims = None
    seen_idat = False
    while pos + 12 <= len(raw):
        n = int.from_bytes(raw[pos:pos+4], "big")
        end = pos + 12 + n
        if end > len(raw):
            raise ValueError("PNG_CHUNK_INVALID")
        kind = raw[pos+4:pos+8]
        data = raw[pos+8:end-4]
        if zlib.crc32(kind + data) != int.from_bytes(raw[end-4:end], "big"):
            raise ValueError("PNG_CRC_INVALID")
        if dims is None:
            if kind != b"IHDR" or n != 13:
                raise ValueError("PNG_HEADER_INVALID")
            width, height, depth, color, comp, filt, interlace = struct.unpack(">IIBBBBB", data)
            if not (0 < width <= 4096 and 0 < height <= 4096 and width*height <= MAX_PIXELS):
                raise ValueError("PNG_DIMENSIONS_INVALID")
            if depth != 8 or color not in (0, 2, 4, 6) or comp != 0 or filt != 0 or interlace not in (0, 1):
                raise ValueError("PNG_FORMAT_UNSUPPORTED")
            dims = width, height
        elif kind == b"IHDR" or kind in (b"acTL", b"fcTL", b"fdAT"):
            raise ValueError("PNG_FORMAT_UNSUPPORTED")
        if kind == b"IDAT":
            seen_idat = True
        if kind == b"IEND":
            if n or not seen_idat or end != len(raw):
                raise ValueError("PNG_END_INVALID")
            return dims
        pos = end
    raise ValueError("PNG_END_INVALID")

def normalize_png(raw, *, expected_dimensions=None, expected_sha256=None):
    width, height = _png_dimensions(raw)
    source_hash = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and source_hash != expected_sha256:
        raise ValueError("PNG_HASH_MISMATCH")
    if expected_dimensions is not None and (width, height) != expected_dimensions:
        raise ValueError("PNG_DIMENSIONS_MISMATCH")
    image = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_UNCHANGED)
    if image is None or image.dtype != np.uint8 or image.shape[:2] != (height, width):
        raise ValueError("PNG_DECODE_FAILED")
    if image.ndim == 2:
        image = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    elif image.ndim == 3 and image.shape[2] == 4:
        if not np.all(image[:, :, 3] == 255):
            raise ValueError("PNG_ALPHA_UNSUPPORTED")
        image = cv2.cvtColor(image, cv2.COLOR_BGRA2BGR)
    elif image.ndim != 3 or image.shape[2] != 3:
        raise ValueError("PNG_CHANNELS_UNSUPPORTED")
    for quality in (98, 95, 92, 90):
        ok, encoded = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality,
            cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
        if not ok:
            raise ValueError("JPEG_ENCODE_FAILED")
        jpeg = encoded.tobytes()
        if len(jpeg) > MAX_JPEG_BYTES:
            continue
        if not jpeg.startswith(b"\xff\xd8") or not jpeg.endswith(b"\xff\xd9"):
            raise ValueError("JPEG_SIGNATURE_INVALID")
        decoded = cv2.imdecode(encoded, cv2.IMREAD_COLOR)
        if decoded is None or decoded.shape != image.shape:
            raise ValueError("JPEG_DECODE_FAILED")
        difference = float(np.abs(image.astype(np.int16) - decoded.astype(np.int16)).mean())
        return NormalizedSnapshot(jpeg, source_hash, hashlib.sha256(jpeg).hexdigest(),
                                  width, height, quality, difference)
    raise ValueError("JPEG_SIZE_LIMIT")
