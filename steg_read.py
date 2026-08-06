import struct

from PIL import Image
import numpy as np

import mime
from steg_write import HEADER_FORMAT, HEADER_SIZE, payload_capacity


def decode_image(image_path):
    """Extract and return the message embedded in image_path's LSBs, or
    None if no genuine payload is present. Raises ValueError if the file
    isn't actually a PNG; raises FileNotFoundError if it's missing."""
    if mime.detect_mime_type(image_path) != "image/png":
        raise ValueError(
            "Not a PNG file: LSB decoding requires an unmodified PNG carrier."
        )

    img = Image.open(image_path).convert('RGB')
    pixels = np.array(img).flatten()

    available_bit_slots = len(pixels)
    capacity = payload_capacity(available_bit_slots)
    if capacity <= 0:
        return None

    header_bits = (pixels[:HEADER_SIZE * 8] & 1).astype(np.uint8)
    header_bytes = np.packbits(header_bits).tobytes()
    (body_len,) = struct.unpack(HEADER_FORMAT, header_bytes)

    if body_len > capacity:
        # Declared length is beyond what the image could actually hold —
        # there is no genuine payload, just LSB noise. Don't scan further.
        return None

    start = HEADER_SIZE * 8
    body_bits = (pixels[start:start + body_len * 8] & 1).astype(np.uint8)
    body_bytes = np.packbits(body_bits).tobytes()

    try:
        return body_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return None


def decode_message():
    while True:
        filePath = input("\nWhich file to decode the message from?: ")
        try:
            return decode_image(filePath)
        except FileNotFoundError:
            print("Error: File not found.")
        except ValueError as exc:
            print(str(exc))
