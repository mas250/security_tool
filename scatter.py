import numpy as np


def generate_permutation(scatter_seed, position_count):
    """Deterministic permutation of range(position_count), derived from the
    32-byte scatter_seed. Same seed + same position_count always produces
    the same order, so decode can regenerate it independently without
    storing the permutation itself."""
    seed_sequence = np.random.SeedSequence(int.from_bytes(scatter_seed, "big"))
    rng = np.random.default_rng(seed_sequence)
    return rng.permutation(position_count)
