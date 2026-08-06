"""Workstream C: confidentiality via AES-256-GCM, keyed by a scrypt-derived
passphrase (REQ-C1-C3)."""

import numpy as np
import pytest
from PIL import Image

import crypto
from steg_read import decode_encrypted_image
from steg_write import encode_encrypted_image


def test_encrypted_roundtrip(tmp_path, gradient_png):
    output = tmp_path / "out.png"
    message = "the eagle flies at midnight"
    passphrase = "hunter2"

    encode_encrypted_image(gradient_png, message, passphrase, str(output))

    assert decode_encrypted_image(str(output), passphrase) == message


def test_wrong_passphrase_fails_cleanly(tmp_path, gradient_png):
    output = tmp_path / "out.png"
    message = "correct horse battery staple secret"
    encode_encrypted_image(gradient_png, message, "right-passphrase", str(output))

    with pytest.raises(crypto.AuthenticationFailed) as exc_info:
        decode_encrypted_image(str(output), "wrong-passphrase")

    failure_text = str(exc_info.value)
    assert message not in failure_text
    assert "incorrect passphrase" in failure_text.lower()


def test_bit_tamper_detected(tmp_path, gradient_png):
    output = tmp_path / "out.png"
    passphrase = "correct horse battery staple"
    encode_encrypted_image(gradient_png, "tamper me", passphrase, str(output))

    img = Image.open(output).convert("RGB")
    pixels = np.array(img)
    flat = pixels.flatten()

    # Flip one LSB inside the ciphertext body (past the fixed header), so the
    # magic/salt/nonce stay intact and only the authenticated body is altered.
    tamper_index = crypto.HEADER_SIZE * 8
    flat[tamper_index] ^= 1

    tampered = flat.reshape(pixels.shape)
    Image.fromarray(tampered.astype("uint8"), "RGB").save(output, format="PNG")

    with pytest.raises(crypto.AuthenticationFailed):
        decode_encrypted_image(str(output), passphrase)
