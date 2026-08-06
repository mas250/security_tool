"""MIME/magic-number detection lock-down tests, plus extension-spoofing
detection (Workstream F, R5 extension)."""

from mime import check_extension_spoofing, detect_mime_type


def test_mime_detects_jpeg(tmp_path):
    path = tmp_path / "photo.jpg"
    path.write_bytes(b"\xFF\xD8\xFF" + b"\x00" * 32)
    assert detect_mime_type(str(path)) == "image/jpeg"


def test_mime_detects_png(tmp_path):
    path = tmp_path / "image.png"
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)
    assert detect_mime_type(str(path)) == "image/png"


def test_mime_detects_pdf(tmp_path):
    path = tmp_path / "document.pdf"
    path.write_bytes(b"%PDF-1.4\n" + b"\x00" * 32)
    assert detect_mime_type(str(path)) == "application/pdf"


def test_mime_detects_mz(tmp_path):
    path = tmp_path / "program.exe"
    path.write_bytes(b"\x4d\x5a" + b"\x00" * 32)
    assert detect_mime_type(str(path)) == " WARNING - application/exe"


def test_mime_spoofed_extension(tmp_path):
    # PNG bytes behind a .jpg name.
    path = tmp_path / "fake.jpg"
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)

    result = check_extension_spoofing(str(path))

    assert result["mismatch"] is True
    assert result["actual_type"] == "image/png"
    assert result["expected_type"] == "image/jpeg"
