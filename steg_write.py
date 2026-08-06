import struct

from PIL import Image
import numpy as np

HEADER_FORMAT = ">I"  # 32-bit big-endian byte count
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)


def payload_capacity(available_bit_slots):
    """Max message bytes (excluding the length header) an image with this
    many embeddable LSB slots (one per channel value) can hold."""
    return (available_bit_slots // 8) - HEADER_SIZE


def _build_payload(message):
    body = message.encode('utf-8')
    header = struct.pack(HEADER_FORMAT, len(body))
    return header + body


def encode_image(image_path, message, output_path="./encoded_image.png"):
    """Embed message into image_path's LSBs and save the result as a PNG
    at output_path. Raises ValueError if output_path isn't a .png path or
    the message doesn't fit; raises FileNotFoundError if image_path is
    missing."""
    if not str(output_path).lower().endswith(".png"):
        raise ValueError(
            "Output file must be a PNG. Lossy formats (e.g. JPEG) recompress "
            "pixel data and destroy the embedded LSB payload."
        )

    img = Image.open(image_path).convert("RGB")  # convert image to rgb pixels
    pixels = np.array(img)
    flattened_pixels = pixels.flatten().copy()  # reduce array to 1D to avoid nested loops. .copy() ensures reference to new data

    payload = _build_payload(message)
    body_len = len(payload) - HEADER_SIZE
    available_bit_slots = len(flattened_pixels)
    capacity = payload_capacity(available_bit_slots)
    if body_len > capacity:
        raise ValueError(
            f"Message too large: needs {body_len} bytes, "
            f"image capacity is {capacity} bytes."
        )

    bits = np.unpackbits(np.frombuffer(payload, dtype=np.uint8))
    flattened_pixels[:len(bits)] = (flattened_pixels[:len(bits)] & 0xFE) | bits  # clear LSB, then set it to the payload bit

    new_pixels = flattened_pixels.reshape(pixels.shape)  # convert array back to original dimensions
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


def get_message():
    while True:
        message_path = input("\nPlease choose a file containing the secret message: ")

        try:
            with open(message_path, 'r') as file:
                return file.read()
        except FileNotFoundError:
            print("ValueError: Could not open message file. Please check the path and try again.")
