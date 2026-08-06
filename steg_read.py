import struct
from getpass import getpass

from PIL import Image
import numpy as np

import crypto
import mime
import scatter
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


def _read_stg1_header(pixels):
    """Read the fixed STG1 header (magic, salt, nonce, body_len) from
    pixels' LSBs. Returns (salt, nonce, body_len), or None if the magic
    doesn't match or there aren't even enough pixels for a header."""
    header_bit_count = crypto.HEADER_SIZE * 8
    if len(pixels) < header_bit_count:
        return None

    header_bits = (pixels[:header_bit_count] & 1).astype(np.uint8)
    header_bytes = np.packbits(header_bits).tobytes()

    offset = 0
    magic = header_bytes[offset:offset + crypto.MAGIC_SIZE]
    if magic != crypto.MAGIC:
        return None  # no hidden message detected
    offset += crypto.MAGIC_SIZE

    salt = header_bytes[offset:offset + crypto.SALT_SIZE]
    offset += crypto.SALT_SIZE
    nonce = header_bytes[offset:offset + crypto.NONCE_SIZE]
    offset += crypto.NONCE_SIZE
    (body_len,) = struct.unpack(
        crypto.BODY_LEN_FORMAT, header_bytes[offset:offset + crypto.BODY_LEN_SIZE]
    )
    return salt, nonce, body_len


def decode_encrypted_image(image_path, passphrase):
    """Extract and decrypt the message embedded sequentially in
    image_path's LSBs, or None if no STG1 payload is present. Raises
    crypto.AuthenticationFailed if the passphrase is wrong or the image
    has been tampered with; raises ValueError if the file isn't actually
    a PNG; raises FileNotFoundError if it's missing."""
    if mime.detect_mime_type(image_path) != "image/png":
        raise ValueError(
            "Not a PNG file: LSB decoding requires an unmodified PNG carrier."
        )

    img = Image.open(image_path).convert('RGB')
    pixels = np.array(img).flatten()

    header = _read_stg1_header(pixels)
    if header is None:
        return None
    salt, nonce, body_len = header

    capacity = (len(pixels) // 8) - crypto.HEADER_SIZE
    if body_len > capacity:
        # Declared length is beyond what the image could actually hold —
        # there is no genuine payload, just LSB noise. Don't scan further.
        return None

    start = crypto.HEADER_SIZE * 8
    body_bits = (pixels[start:start + body_len * 8] & 1).astype(np.uint8)
    ciphertext = np.packbits(body_bits).tobytes()

    _salt, aes_key, _scatter_seed = crypto.derive_keys(passphrase, salt=salt)
    plaintext = crypto.decrypt(aes_key, nonce, ciphertext)  # raises AuthenticationFailed on failure
    return plaintext.decode("utf-8")


def decode_scattered_image(image_path, passphrase):
    """Like decode_encrypted_image, but regenerates the key-derived
    permutation to read the scattered ciphertext body back in its
    original order. Same failure modes as decode_encrypted_image."""
    if mime.detect_mime_type(image_path) != "image/png":
        raise ValueError(
            "Not a PNG file: LSB decoding requires an unmodified PNG carrier."
        )

    img = Image.open(image_path).convert('RGB')
    pixels = np.array(img).flatten()

    header = _read_stg1_header(pixels)
    if header is None:
        return None
    salt, nonce, body_len = header

    header_bit_count = crypto.HEADER_SIZE * 8
    body_region_size = len(pixels) - header_bit_count
    capacity = body_region_size // 8
    if body_len > capacity:
        return None

    _salt, aes_key, scatter_seed = crypto.derive_keys(passphrase, salt=salt)
    permutation = scatter.generate_permutation(scatter_seed, body_region_size)
    body_positions = permutation[:body_len * 8] + header_bit_count

    body_bits = (pixels[body_positions] & 1).astype(np.uint8)
    ciphertext = np.packbits(body_bits).tobytes()

    plaintext = crypto.decrypt(aes_key, nonce, ciphertext)  # raises AuthenticationFailed on failure
    return plaintext.decode("utf-8")


def decode_message_encrypted():
    while True:
        filePath = input("\nWhich file to decode the message from?: ")
        try:
            passphrase = getpass("Enter the passphrase: ")
            try:
                message = decode_encrypted_image(filePath, passphrase)
            except crypto.AuthenticationFailed as exc:
                print(str(exc))
                return None
            if message is None:
                print("No hidden message detected in this image.")
            return message
        except FileNotFoundError:
            print("Error: File not found.")
        except ValueError as exc:
            print(str(exc))
