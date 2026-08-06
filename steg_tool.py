def steg_menu():
    while True:
        print("Menu:")
        print("1. Encode")
        print("2. Decode")

        user_choice = input("\nPlease select an option (1 or 2): ")

        if user_choice == '1':
            print("\nYou have selected Encode.")
            import steg_write
            steg_write.steg_write()
            return
        elif user_choice == '2':
            print("\nYou have selected Decode.")
            import steg_read
            message = steg_read.decode_message()
            if message is None:
                print("\nNo hidden message found or delimiter missing.")
            else:
                print("\nFile Scanned Successfully:\n")
                print(message)
            return
        else:
            print("Invalid choice. Please try again.")
