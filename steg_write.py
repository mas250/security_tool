import struct
from getpass import getpass

from PIL import Image
import numpy as np

import crypto
import scatter

HEADER_FORMAT = ">I"  # 32-bit big-endian byte count
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)


def payload_capacity(available_bit_slots):
    """Max message bytes (excluding the length header) an image with this
    many embeddable LSB slots (one per channel value) can hold."""
    return (available_bit_slots // 8) - HEADER_SIZE


def encrypted_payload_capacity(available_bit_slots):
    """Max ciphertext bytes (excluding the STG1 header) an image with this
    many embeddable LSB slots can hold."""
    return (available_bit_slots // 8) - crypto.HEADER_SIZE


def _build_payload(message):
    body = message.encode('utf-8')
    header = struct.pack(HEADER_FORMAT, len(body))
    return header + body


def _require_png_output(output_path):
    if not str(output_path).lower().endswith(".png"):
        raise ValueError(
            "Output file must be a PNG. Lossy formats (e.g. JPEG) recompress "
            "pixel data and destroy the embedded LSB payload."
        )


def _embed_blob(pixels, blob):
    """Set the LSB of the first len(blob)*8 flattened channel values to
    blob's bits, sequentially. Returns the resulting PIL image."""
    flattened_pixels = pixels.flatten().copy()  # reduce array to 1D to avoid nested loops. .copy() ensures reference to new data
    bits = np.unpackbits(np.frombuffer(blob, dtype=np.uint8))
    flattened_pixels[:len(bits)] = (flattened_pixels[:len(bits)] & 0xFE) | bits  # clear LSB, then set it to the payload bit
    new_pixels = flattened_pixels.reshape(pixels.shape)  # convert array back to original dimensions
    return Image.fromarray(new_pixels.astype('uint8'), 'RGB')


def encode_image(image_path, message, output_path="./encoded_image.png"):
    """Embed message into image_path's LSBs and save the result as a PNG
    at output_path. Raises ValueError if output_path isn't a .png path or
    the message doesn't fit; raises FileNotFoundError if image_path is
    missing."""
    _require_png_output(output_path)

    img = Image.open(image_path).convert("RGB")  # convert image to rgb pixels
    pixels = np.array(img)

    payload = _build_payload(message)
    body_len = len(payload) - HEADER_SIZE
    capacity = payload_capacity(pixels.size)
    if body_len > capacity:
        raise ValueError(
            f"Message too large: needs {body_len} bytes, "
            f"image capacity is {capacity} bytes."
        )

    new_img = _embed_blob(pixels, payload)
    new_img.save(output_path, format="PNG")
    return output_path


def encode_encrypted_image(image_path, message, passphrase, output_path="./encoded_image.png"):
    """Encrypt message with a key derived from passphrase (AES-256-GCM,
    scrypt-derived key, random salt and nonce) and embed the STG1 blob
    (magic + salt + nonce + body_len + ciphertext) into image_path's LSBs,
    saving the result as a PNG at output_path."""
    _require_png_output(output_path)

    img = Image.open(image_path).convert("RGB")
    pixels = np.array(img)

    salt, aes_key, _scatter_seed = crypto.derive_keys(passphrase)
    nonce, ciphertext = crypto.encrypt(aes_key, message.encode("utf-8"))

    capacity = encrypted_payload_capacity(pixels.size)
    if len(ciphertext) > capacity:
        raise ValueError(
            f"Encrypted message too large: needs {len(ciphertext)} bytes, "
            f"image capacity is {capacity} bytes."
        )

    blob = (
        crypto.MAGIC
        + salt
        + nonce
        + struct.pack(crypto.BODY_LEN_FORMAT, len(ciphertext))
        + ciphertext
    )
    new_img = _embed_blob(pixels, blob)
    new_img.save(output_path, format="PNG")
    return output_path


def encode_scattered_image(image_path, message, passphrase, output_path="./encoded_image.png"):
    """Like encode_encrypted_image, but the ciphertext body is embedded at
    a key-derived permuted set of positions instead of sequentially, so
    the embedding signal is diluted across the whole image rather than
    concentrated in a contiguous prefix. The header (magic, salt, nonce,
    body_len) stays sequential from position 0 and is readable without a
    key — its stored salt is what lets decode regenerate the same
    permutation for the body."""
    _require_png_output(output_path)

    img = Image.open(image_path).convert("RGB")
    pixels = np.array(img)
    flattened_pixels = pixels.flatten().copy()

    salt, aes_key, scatter_seed = crypto.derive_keys(passphrase)
    nonce, ciphertext = crypto.encrypt(aes_key, message.encode("utf-8"))

    header_bit_count = crypto.HEADER_SIZE * 8
    body_region_size = flattened_pixels.size - header_bit_count
    capacity = body_region_size // 8
    if len(ciphertext) > capacity:
        raise ValueError(
            f"Encrypted message too large: needs {len(ciphertext)} bytes, "
            f"image capacity is {capacity} bytes."
        )

    header = (
        crypto.MAGIC
        + salt
        + nonce
        + struct.pack(crypto.BODY_LEN_FORMAT, len(ciphertext))
    )
    header_bits = np.unpackbits(np.frombuffer(header, dtype=np.uint8))
    flattened_pixels[:header_bit_count] = (
        flattened_pixels[:header_bit_count] & 0xFE
    ) | header_bits

    permutation = scatter.generate_permutation(scatter_seed, body_region_size)
    body_positions = permutation[:len(ciphertext) * 8] + header_bit_count
    body_bits = np.unpackbits(np.frombuffer(ciphertext, dtype=np.uint8))
    flattened_pixels[body_positions] = (flattened_pixels[body_positions] & 0xFE) | body_bits

    new_pixels = flattened_pixels.reshape(pixels.shape)
    new_img = Image.fromarray(new_pixels.astype('uint8'), 'RGB')
    new_img.save(output_path, format="PNG")
    return output_path


def steg_write():

    while True:
        original_file = input("\nfile to write message to: ")
        try:
            Image.open(original_file).convert("RGB")
            break
        except FileNotFoundError:
            print("ValueError: Could not open image file. Please check the path and try again.")

    message_to_hide = get_message()

    try:
        output_path = encode_image(original_file, message_to_hide)
        print(f"Image saved successfully: {output_path}")
    except ValueError as exc:
        print(str(exc))


def _prompt_new_passphrase():
    while True:
        passphrase = getpass("Enter a passphrase to encrypt the message: ")
        confirm = getpass("Re-enter the passphrase to confirm: ")
        if passphrase == confirm:
            return passphrase
        print("Passphrases did not match. Please try again.")


def steg_write_encrypted():
    while True:
        original_file = input("\nfile to write message to: ")
        try:
            Image.open(original_file).convert("RGB")
            break
        except FileNotFoundError:
            print("ValueError: Could not open image file. Please check the path and try again.")

    message_to_hide = get_message()
    passphrase = _prompt_new_passphrase()

    try:
        output_path = encode_encrypted_image(original_file, message_to_hide, passphrase)
        print(f"Image saved successfully: {output_path}")
        print(
            "IMPORTANT: the passphrase is required to recover the message "
            "and cannot be reset or recovered."
        )
    except ValueError as exc:
        print(str(exc))


def get_message():
    while True:
        message_path = input("\nPlease choose a file containing the secret message: ")

        try:
            with open(message_path, 'r') as file:
                return file.read()
        except FileNotFoundError:
            print("ValueError: Could not open message file. Please check the path and try again.")
