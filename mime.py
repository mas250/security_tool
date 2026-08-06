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


def mime():
    while True:
        file_to_check = input("Enter the file name to check: ")
        try:
            mime_type = detect_mime_type(file_to_check)
            break
        except FileNotFoundError:
            print("Error: File not found. Please check the path and try again")

    print(mime_type)
