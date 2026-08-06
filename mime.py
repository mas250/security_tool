import mimetypes
#mime_type, encoding = mimetypes.guess_type('~/Desktop/test.jpg')
def mime():

    while True:
        file_to_check = input("Enter the file name to check: ")

        mime_type, encoding = mimetypes.guess_type(file_to_check)

        try:
            with open(file_to_check,'rb') as f:
                header = f.read(8)  # Read the first 8 bytes of the file

                if header.startswith(b'\xFF\xD8\xFF'):
                    mime_type = 'image/jpeg'
                elif header.startswith(b'\x89PNG\r\n\x1a\n'):
                    mime_type = 'image/png'
                elif header.startswith(b'GIF87a'):
                    mime_type = 'image/gif'
                elif header.startswith(b'%PDF-'):
                    mime_type = 'application/pdf'
                elif header.startswith(b'\x4d\x5a'):
                    mime_type = ' WARNING - application/exe'
                else:
                    mime_type = 'unknown'
            break
        except FileNotFoundError:
            print("Error: File not found. Please check the path and try again")

    print(mime_type)
