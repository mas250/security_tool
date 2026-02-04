from PIL import Image
import numpy as np

def decode_message():
    filePath = input("\nWhich file to decode the message from?: ")
    img = Image.open(filePath).convert('RGB')
    pixels = np.array(img).flatten()
    
    # Extract the LSB from every pixel
    extracted_bits = [str(pixel & 1) for pixel in pixels]
    
    # Group bits into 8-bit bytes and convert to characters
    extracted_chars = []
    for i in range(0, len(extracted_bits), 8):
        byte = "".join(extracted_bits[i:i+8])
        char = chr(int(byte, 2))
        extracted_chars.append(char)
        
        # Check for delimiter ***
       # print(extracted_chars)
        if len(extracted_chars) >= 3 and "".join(extracted_chars[-3:]) == "***": #check last 3 chars for delimiter
            full_string = "".join(extracted_chars)  # Build only when found
            final_message = ("\nSecret Message Found:\n") + full_string.replace("***", "")
            return final_message
        
    #if "***" not in full_string:
        final_message = "\nNo hidden message found or delimiter missing."
            
    return final_message