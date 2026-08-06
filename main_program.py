

def main_menu():
    while True:
        print("\n")
        print("=== User Menu ===")
        print("Please select an option:")
        print("1. Steganography Tool")
        print("2. Anti-forensics Tool")
        print("3. Help")
        print("4. Exit")
        print("\n")

        userChoice = input("\nEnter your choice (1 - 4): ")

        if userChoice == "1":
            print("\nYou selected Steganography Tool")
            import steg_tool
            steg_tool.steg_menu()
        elif userChoice == "2":
            print("\nYou selected Anti-forensics Tool")
            import mime
            mime.mime()
        elif userChoice == "3":
            print("\nPlace all files in the same directory as the main program.")
            print("\nSteganography Tool - Encode: Image and text file are required. The text file will be hidden within the image.")
            print("\nSteganography Tool - Decode: Image file is required. The hidden text will be extracted from the image.")
            print("\nAnti-forensics Tool - File to inspect is required.\n")
        elif userChoice == "4":
            print("\nThank you for using the Cyber Security Toolkit. Goodbye!")
            return
        else:
            print("Invalid choice. Please try again.")


if __name__ == "__main__":
    main_menu()
