"""Workstream A: bounded menu loops replace recursive self-calls (REQ-A1-A4)."""


def test_menu_terminates_without_recursion(monkeypatch, noise_png):
    """A scripted run that would blow the stack under the old recursive
    menu (invalid choices, submenu invalid choices, and decode retries all
    used to recurse) must instead loop and return normally."""
    scripted_inputs = iter(
        ["9"] * 1200  # main menu: invalid choice, repeated
        + ["1"]  # main menu: enter Steganography Tool
        + ["9"] * 50  # steg submenu: invalid choice, repeated
        + ["2"]  # steg submenu: Decode
        + ["/no/such/file.png"] * 50  # decode: repeated missing file
        + [str(noise_png)]  # decode: valid image, no hidden message
        + ["4"]  # main menu: Exit
    )
    monkeypatch.setattr("builtins.input", lambda *args: next(scripted_inputs))

    import main_program

    result = main_program.main_menu()

    assert result is None
