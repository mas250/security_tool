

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


def _run_encode(args):
    import getpass
    import steg_write

    try:
        with open(args.message_file, 'r') as f:
            message = f.read()
    except FileNotFoundError:
        print(f"Error: message file not found: {args.message_file}")
        return

    try:
        if args.mode == "plain":
            output_path = steg_write.encode_image(args.image, message, args.output)
        else:
            passphrase = args.passphrase or getpass.getpass(
                "Enter a passphrase to encrypt the message: "
            )
            if args.mode == "encrypted":
                output_path = steg_write.encode_encrypted_image(
                    args.image, message, passphrase, args.output
                )
            else:  # scattered
                output_path = steg_write.encode_scattered_image(
                    args.image, message, passphrase, args.output
                )
    except FileNotFoundError:
        print(f"Error: image file not found: {args.image}")
        return
    except ValueError as exc:
        print(str(exc))
        return

    print(f"Image saved successfully: {output_path}")


def _run_decode(args):
    import getpass
    import crypto
    import steg_read

    try:
        if args.mode == "plain":
            message = steg_read.decode_image(args.image)
        else:
            passphrase = args.passphrase or getpass.getpass("Enter the passphrase: ")
            if args.mode == "encrypted":
                message = steg_read.decode_encrypted_image(args.image, passphrase)
            else:  # scattered
                message = steg_read.decode_scattered_image(args.image, passphrase)
    except FileNotFoundError:
        print(f"Error: image file not found: {args.image}")
        return
    except ValueError as exc:
        print(str(exc))
        return
    except crypto.AuthenticationFailed as exc:
        print(str(exc))
        return

    if message is None:
        print("No hidden message detected in this image.")
    else:
        print(message)


def _run_scan(args):
    import mime

    try:
        result = mime.check_extension_spoofing(args.file)
    except FileNotFoundError:
        print(f"Error: file not found: {args.file}")
        return

    print(f"Detected type: {result['actual_type']}")
    if result["mismatch"]:
        print(
            f"WARNING: file extension implies '{result['expected_type']}', "
            f"but the file's actual content is '{result['actual_type']}'. "
            "This file may be disguised."
        )


def _build_arg_parser():
    import argparse
    parser = argparse.ArgumentParser(description="Cyber Security Toolkit")
    subparsers = parser.add_subparsers(dest="command")

    encode_parser = subparsers.add_parser("encode", help="Hide a message inside a PNG image")
    encode_parser.add_argument("image", help="Path to the carrier PNG image")
    encode_parser.add_argument(
        "message_file", help="Path to a text file containing the message to hide"
    )
    encode_parser.add_argument(
        "-o", "--output", default="./encoded_image.png",
        help="Output PNG path (default: ./encoded_image.png)"
    )
    encode_parser.add_argument(
        "--mode", choices=["plain", "encrypted", "scattered"], default="encrypted",
        help="Embedding mode (default: encrypted)"
    )
    encode_parser.add_argument(
        "--passphrase", help="Passphrase for encrypted/scattered modes (prompted if omitted)"
    )

    decode_parser = subparsers.add_parser("decode", help="Recover a message hidden inside a PNG image")
    decode_parser.add_argument("image", help="Path to the PNG image to decode")
    decode_parser.add_argument(
        "--mode", choices=["plain", "encrypted", "scattered"], default="encrypted",
        help="Embedding mode used to encode (default: encrypted)"
    )
    decode_parser.add_argument(
        "--passphrase", help="Passphrase for encrypted/scattered modes (prompted if omitted)"
    )

    detect_parser = subparsers.add_parser(
        "detect", help="Run steganalysis (RS + chi-square) on an image file"
    )
    detect_parser.add_argument("file", help="Path to the image file to analyze")

    scan_parser = subparsers.add_parser(
        "scan", help="Check a file's real type against its extension (spoofing detection)"
    )
    scan_parser.add_argument("file", help="Path to the file to inspect")

    return parser


def main():
    args = _build_arg_parser().parse_args()

    if args.command == "encode":
        _run_encode(args)
    elif args.command == "decode":
        _run_decode(args)
    elif args.command == "detect":
        import steganalysis
        steganalysis.print_report(args.file)
    elif args.command == "scan":
        _run_scan(args)
    else:
        main_menu()


if __name__ == "__main__":
    main()
