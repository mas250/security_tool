import os

EXTENSION_MIME_MAP = {
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.gif': 'image/gif',
    '.pdf': 'application/pdf',
}


def detect_mime_type(file_path):
    """Identify a file's real type from its magic-number header, ignoring
    its extension. Raises FileNotFoundError if the path doesn't exist."""
    with open(file_path, 'rb') as f:
        header = f.read(8)  # Read the first 8 bytes of the file

    if header.startswith(b'\xFF\xD8\xFF'):
        return 'image/jpeg'
    elif header.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    elif header.startswith(b'GIF87a'):
        return 'image/gif'
    elif header.startswith(b'%PDF-'):
        return 'application/pdf'
    elif header.startswith(b'\x4d\x5a'):
        return ' WARNING - application/exe'
    else:
        return 'unknown'


def check_extension_spoofing(file_path):
    """Compare a file's real type (from its magic number) against what its
    extension claims. Returns a dict with the actual type, the type the
    extension implies (None for an extension we don't recognize), and
    whether they mismatch."""
    actual_type = detect_mime_type(file_path)
    ext = os.path.splitext(file_path)[1].lower()
    expected_type = EXTENSION_MIME_MAP.get(ext)

    return {
        'actual_type': actual_type,
        'expected_type': expected_type,
        'mismatch': expected_type is not None and actual_type != expected_type,
    }


def mime():
    while True:
        file_to_check = input("Enter the file name to check: ")
        try:
            result = check_extension_spoofing(file_to_check)
            break
        except FileNotFoundError:
            print("Error: File not found. Please check the path and try again")

    print(f"Detected type: {result['actual_type']}")
    if result['mismatch']:
        print(
            f"WARNING: file extension implies '{result['expected_type']}', "
            f"but the file's actual content is '{result['actual_type']}'. "
            "This file may be disguised."
        )


def anti_forensics_menu():
    while True:
        print("\nAnti-forensics Tool")
        print("1. Detect file-type spoofing (MIME)")
        print("2. Steganalysis detection (RS + chi-square)")

        choice = input("\nPlease select an option (1 or 2): ")

        if choice == "1":
            mime()
            return
        elif choice == "2":
            import steganalysis
            steganalysis.steganalysis_menu()
            return
        else:
            print("Invalid choice. Please try again.")
