def user_menu():
    print("=== User Menu ===")
    print("Please select an option:")
    print("1. Steganography Tool")
    print("2. Anti-forensics Tool")

    userChoice = input("\nEnter your choice (1 or 2): ")

    if userChoice == "1":
        print("You selected Steganography Tool")
        import steg_tool
        steg_tool.steg_menu() 
    elif userChoice == "2":
        print("You selected Anti-forensics Tool")
        # tool() 
    else:
        print("Invalid choice. Please try again.")

