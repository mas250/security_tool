from PIL import Image
import numpy as np

def steg_write():
    
    original_file = input("\nfile to write message to: ")
    try:
        img = Image.open(original_file).convert("RGB") #convert image to rgb pixels
        pixels = np.array(img)
    except FileNotFoundError:
        print("ValueError: Could not open image file. Please check the path and try again.")
        steg_write()
        return
        
    
    message_to_hide = get_message()
    bit_stream = []
    for char in message_to_hide:
        # char_bits = bin(ord(char)).lstrip('0b').zfill(8) 
        char_bits = format(ord(char), '08b') # Convert char to ASCII, then to 8-bit binary string
        # Character -> ASCII - > 8-bit binary -> remove binary marker -> pad to 8 bits
        bit_stream.extend([int(bit) for bit in char_bits])  
        # convert strings of char_bits into integers and append to array

    flattened_pixels = pixels.flatten().copy() #reduce array to 1D to avoid nested loops. .copy() ensures reference to new data
    #size check
    max_bits = len(flattened_pixels)
    if len(bit_stream) > max_bits:
        print(f"Message too large! Needs {len(bit_stream)} bits, but image only has {max_bits} pixels")
        print(f"The maximum characters this image can have is {max_bits // 8}")
        steg_write()
        return

    #modify lsb
    for i in range(len(bit_stream)):
        flattened_pixels[i] = (flattened_pixels[i] & 254) | bit_stream[i]  # logical AND with 254 to clear LSB, then OR with bit to set LSB

    new_pixels = flattened_pixels.reshape(pixels.shape) #convert array back to original dimensions
    new_img = Image.fromarray(new_pixels.astype('uint8'), 'RGB')
    new_img.save("./encoded_image.png")
    # Verify the conversion
    if new_img.size == img.size and new_img.mode == 'RGB':
        print(f"Image saved successfully: {new_img.size}")
        from main_program import main_menu 
        
        main_menu()
    else:
        print("Image conversion failed: Text larger than image capacity or incorrect format.")
        from main_program import main_menu 
        main_menu()
def get_message():
    message_path = input("\nPlease choose a file containing the secret message: ")

    try:
        with open(message_path, 'r') as file:
            message_to_hide = file.read() + "*-*"  # Read file contents and add null terminator
            return (str(message_to_hide))
    except FileNotFoundError:
        print("ValueError: Could not open message file. Please check the path and try again.")
        return get_message()
