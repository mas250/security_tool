def steg_menu():
    print("Menu:")
    print("1. Encode")
    print("2. Decode")

    user_choice = input("\nPlease select an option (1 or 2): ")

    if user_choice == '1':
        print("\nYou have selected Encode.")
        import steg_write
        steg_write.steg_write()
    elif user_choice == '2':
        print("\nYou have selected Decode.")
        import steg_read
        message = steg_read.decode_message()
        print("\nFile Scanned Successfully:\n")
        print(message)
    else:
        print("Invalid choice. Please try again.")
        steg_menu()



