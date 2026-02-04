from PIL import Image
import numpy as np

def steg_write():
    
    original_file = input("\nfile to write message to: ")

    img = Image.open(original_file).convert("RGB") #convert image to rgb pixels
    pixels = np.array(img)

    message_path = input("\nPlease choose a file containing the secret message: ")

    with open(message_path, 'r') as file:
        message_to_hide = file.read() + "***"  # Read file contents and add null terminator

    bit_stream = []
    for char in message_to_hide:
        char_bits = bin(ord(char)).lstrip('0b').zfill(8)  
        # Character -> ASCII - > 8-bit binary -> remove binary marker -> pad to 8 bits
        bit_stream.extend([int(bit) for bit in char_bits])  
        # convert strings of char_bits into integers and append to array

    flattened_pixels = pixels.flatten().copy() #reduce array to 1D to avoid nested loops. .copy() ensures reference to new data
    #size check
    if len(bit_stream) > len(flattened_pixels):
        raise ValueError(f"Message too large! Needs {len(bit_stream)} bits, but image only has {len(flattened_pixels)} pixels")

    #modify lsb
    for i in range(len(bit_stream)):
        flattened_pixels[i] = (flattened_pixels[i] & 254) | bit_stream[i]  # logical AND with 254 to clear LSB, then OR with bit to set LSB

    new_pixels = flattened_pixels.reshape(pixels.shape) #convert array back to original dimensions
    new_img = Image.fromarray(new_pixels.astype('uint8'), 'RGB')
    new_img.save("./encoded_image.png")
    # Verify the conversion
    if new_img.size == img.size and new_img.mode == 'RGB':
        print(f"Image saved successfully: {new_img.size}")
    else:
        raise ValueError("Image conversion failed")
    