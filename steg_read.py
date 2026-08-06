from PIL import Image
from main_program import main_menu
import numpy as np

def decode_message():
    try:
        filePath = input("\nWhich file to decode the message from?: ")
        img = Image.open(filePath).convert('RGB')
        pixels = np.array(img).flatten()
    except FileNotFoundError:
        print("Error: File not found.")
        return decode_message()
        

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
            final_message = ("\nSecret Message Found:\n________________\n") + full_string.replace("*-*", "") + ("\n________________")
            print(final_message)
            main_menu()
            return

    # Only reached if *-* was never found
    print("\nNo hidden message found or delimiter missing.")
    main_menu()
            
    print(final_message)
    main_menu