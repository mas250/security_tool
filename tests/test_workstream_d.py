"""Workstream D: keyed scatter of the ciphertext body, diluting the
sequential chi-square signature (REQ-D1-D3)."""

import numpy as np
import pytest
from PIL import Image

import crypto
import scatter
from steg_read import decode_scattered_image
from steg_write import encode_encrypted_image, encode_scattered_image


def test_scatter_roundtrip(tmp_path, gradient_png):
    output = tmp_path / "out.png"
    message = "scatter this message across the whole image"
    passphrase = "keep-it-secret"

    encode_scattered_image(gradient_png, message, passphrase, str(output))

    assert decode_scattered_image(str(output), passphrase) == message


def test_scatter_wrong_key_fails(tmp_path, gradient_png):
    output = tmp_path / "out.png"
    encode_scattered_image(gradient_png, "top secret", "right-key", str(output))

    with pytest.raises(crypto.AuthenticationFailed):
        decode_scattered_image(str(output), "wrong-key")


def test_permutation_deterministic():
    seed = bytes(range(32))
    perm_a = scatter.generate_permutation(seed, 5000)
    perm_b = scatter.generate_permutation(seed, 5000)
    assert np.array_equal(perm_a, perm_b)


def _chi_square_block_stats(flat_pixels, block_size):
    """A simplified Pairs-of-Values chi-square statistic per block. Lower
    values mean the block's LSBs are closer to a uniform 1:1 pair
    distribution (consistent with embedding); higher values mean a more
    naturally skewed distribution (consistent with no embedding)."""
    stats = []
    n_blocks = len(flat_pixels) // block_size
    for i in range(n_blocks):
        block = flat_pixels[i * block_size:(i + 1) * block_size]
        counts = np.bincount(block, minlength=256).astype(float)
        chi_sq = 0.0
        for k in range(128):
            n_even, n_odd = counts[2 * k], counts[2 * k + 1]
            total = n_even + n_odd
            if total == 0:
                continue
            expected = total / 2.0
            chi_sq += ((n_even - expected) ** 2) / expected
        stats.append(chi_sq)
    return np.array(stats)


def test_scatter_removes_sequential_step(tmp_path, make_gradient_png):
    """Statistical, not a strict invariant: sequential embedding leaves a
    sharp block-to-block jump in the chi-square profile where the payload
    ends (clean tail vs. embedded head); scattering the same payload over
    the same carrier dilutes it across the whole body region instead, so
    no comparable single-block jump should appear."""
    carrier = make_gradient_png(size=256)
    passphrase = "test-pass"
    message = "A" * 2000
    block_size = 1536

    seq_output = tmp_path / "seq.png"
    encode_encrypted_image(carrier, message, passphrase, str(seq_output))
    seq_pixels = np.array(Image.open(seq_output).convert("RGB")).flatten()
    seq_max_delta = np.abs(np.diff(_chi_square_block_stats(seq_pixels, block_size))).max()

    scat_output = tmp_path / "scat.png"
    encode_scattered_image(carrier, message, passphrase, str(scat_output))
    scat_pixels = np.array(Image.open(scat_output).convert("RGB")).flatten()
    scat_max_delta = np.abs(np.diff(_chi_square_block_stats(scat_pixels, block_size))).max()

    assert seq_max_delta > 2 * scat_max_delta
