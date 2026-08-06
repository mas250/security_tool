"""Shared fixtures: synthesize small PNGs on disk under tmp_path so no test
depends on a bundled image file."""

import numpy as np
import pytest
from PIL import Image

IMAGE_SIZE = 64


def _gradient_array(size=IMAGE_SIZE):
    ramp = np.linspace(0, 255, size, dtype=np.uint8)
    row = np.tile(ramp, (size, 1))
    col = row.T
    blend = ((row.astype(np.uint16) + col.astype(np.uint16)) // 2).astype(np.uint8)
    return np.stack([row, col, blend], axis=-1)


def _noise_array(size=IMAGE_SIZE, seed=12345):
    rng = np.random.RandomState(seed)
    return rng.randint(0, 256, size=(size, size, 3)).astype(np.uint8)


@pytest.fixture
def make_gradient_png(tmp_path):
    """Factory: build a smooth-gradient PNG of a given size, return its path."""

    def _make(size=IMAGE_SIZE, name="gradient.png"):
        path = tmp_path / name
        Image.fromarray(_gradient_array(size), mode="RGB").save(path, format="PNG")
        return path

    return _make


@pytest.fixture
def make_noise_png(tmp_path):
    """Factory: build a random-noise PNG of a given size, return its path."""

    def _make(size=IMAGE_SIZE, name="noise.png", seed=12345):
        path = tmp_path / name
        Image.fromarray(_noise_array(size, seed), mode="RGB").save(path, format="PNG")
        return path

    return _make


@pytest.fixture
def gradient_png(make_gradient_png):
    """Path to a small (64x64) smooth-gradient PNG."""
    return make_gradient_png()


@pytest.fixture
def noise_png(make_noise_png):
    """Path to a small (64x64) random-noise PNG."""
    return make_noise_png()
