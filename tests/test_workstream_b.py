"""Workstream B: length-prefixed payload format, capacity check, PNG-only
carrier guard (REQ-B1-B4)."""

import pytest

from steg_read import decode_image
from steg_write import encode_image, payload_capacity


def test_encode_decode_roundtrip(tmp_path, gradient_png):
    output = tmp_path / "out.png"
    encode_image(gradient_png, "hello world", str(output))
    assert decode_image(str(output)) == "hello world"


def test_roundtrip_empty_message(tmp_path, gradient_png):
    output = tmp_path / "out.png"
    encode_image(gradient_png, "", str(output))
    assert decode_image(str(output)) == ""


def test_roundtrip_unicode(tmp_path, gradient_png):
    message = "héllo wörld \U0001f512 -日本語"
    output = tmp_path / "out.png"
    encode_image(gradient_png, message, str(output))
    assert decode_image(str(output)) == message


def test_roundtrip_message_containing_delimiter(tmp_path, gradient_png):
    # The old format used "*-*" as a sentinel; a message containing that
    # literal sequence used to corrupt decoding. The length header replaces
    # the sentinel, so this must now round-trip unchanged.
    message = "top secret *-* still here *-* end"
    output = tmp_path / "out.png"
    encode_image(gradient_png, message, str(output))
    assert decode_image(str(output)) == message


def test_roundtrip_at_exact_capacity(tmp_path, gradient_png):
    pixel_count = 64 * 64 * 3
    capacity = payload_capacity(pixel_count)
    message = "A" * capacity
    output = tmp_path / "out.png"
    encode_image(gradient_png, message, str(output))
    assert decode_image(str(output)) == message


def test_capacity_exceeded_raises(tmp_path, gradient_png):
    pixel_count = 64 * 64 * 3
    capacity = payload_capacity(pixel_count)
    message = "A" * (capacity + 1)
    output = tmp_path / "out.png"
    with pytest.raises(ValueError):
        encode_image(gradient_png, message, str(output))
    assert not output.exists()


def test_decode_clean_image_returns_none(noise_png):
    assert decode_image(str(noise_png)) is None


def test_reject_jpeg_output(tmp_path, gradient_png):
    output = tmp_path / "out.jpg"
    with pytest.raises(ValueError):
        encode_image(gradient_png, "hello", str(output))
    assert not output.exists()


def test_decode_rejects_non_png(tmp_path):
    fake_jpeg = tmp_path / "fake.jpg"
    fake_jpeg.write_bytes(b"\xFF\xD8\xFF" + b"\x00" * 32)
    with pytest.raises(ValueError):
        decode_image(str(fake_jpeg))
