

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
            mime.anti_forensics_menu()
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


def _build_arg_parser():
    import argparse
    parser = argparse.ArgumentParser(description="Cyber Security Toolkit")
    subparsers = parser.add_subparsers(dest="command")

    detect_parser = subparsers.add_parser(
        "detect", help="Run steganalysis (RS + chi-square) on an image file"
    )
    detect_parser.add_argument("file", help="Path to the image file to analyze")

    return parser


if __name__ == "__main__":
    args = _build_arg_parser().parse_args()

    if args.command == "detect":
        import steganalysis
        steganalysis.print_report(args.file)
    else:
        main_menu()
