from PIL import Image
import numpy as np


def decode_message():
    while True:
        filePath = input("\nWhich file to decode the message from?: ")
        try:
            img = Image.open(filePath).convert('RGB')
            pixels = np.array(img).flatten()
            break
        except FileNotFoundError:
            print("Error: File not found.")

    # Extract the LSB from every pixel
    extracted_bits = [str(pixel & 1) for pixel in pixels]

    # Group bits into 8-bit bytes and convert to characters
    extracted_chars = []
    for i in range(0, len(extracted_bits), 8):
        byte = "".join(extracted_bits[i:i+8])
        char = chr(int(byte, 2))
        extracted_chars.append(char)

        if len(extracted_chars) >= 3 and "".join(extracted_chars[-3:]) == "*-*":
            full_string = "".join(extracted_chars)
            return full_string.replace("*-*", "")

    # Only reached if *-* was never found
    return None
