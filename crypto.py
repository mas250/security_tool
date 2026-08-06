import os
import struct

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MAGIC = b"STG1"
MAGIC_SIZE = len(MAGIC)
SALT_SIZE = 16
NONCE_SIZE = 12
BODY_LEN_FORMAT = ">I"  # 32-bit big-endian byte count
BODY_LEN_SIZE = struct.calcsize(BODY_LEN_FORMAT)
HEADER_SIZE = MAGIC_SIZE + SALT_SIZE + NONCE_SIZE + BODY_LEN_SIZE  # 36 bytes

AES_KEY_SIZE = 32
SCATTER_SEED_SIZE = 32
SCRYPT_N = 2 ** 15
SCRYPT_R = 8
SCRYPT_P = 1


class AuthenticationFailed(Exception):
    """Wrong passphrase or a tampered image. Deliberately does not say
    which — telling them apart would give an attacker an oracle."""


def derive_keys(passphrase, salt=None):
    """Derive (salt, aes_key, scatter_seed) from passphrase via scrypt.
    Pass salt=None to generate a fresh random one (encode); pass the
    salt read back from the image (decode) to reproduce the same keys."""
    if salt is None:
        salt = os.urandom(SALT_SIZE)

    kdf = Scrypt(
        salt=salt,
        length=AES_KEY_SIZE + SCATTER_SEED_SIZE,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
    )
    derived = kdf.derive(passphrase.encode("utf-8"))
    aes_key, scatter_seed = derived[:AES_KEY_SIZE], derived[AES_KEY_SIZE:]
    return salt, aes_key, scatter_seed


def encrypt(aes_key, plaintext):
    """Return (nonce, ciphertext); ciphertext has the 16-byte GCM tag
    appended. A fresh random nonce is generated per call."""
    nonce = os.urandom(NONCE_SIZE)
    ciphertext = AESGCM(aes_key).encrypt(nonce, plaintext, None)
    return nonce, ciphertext


def decrypt(aes_key, nonce, ciphertext):
    """Return the authenticated plaintext, or raise AuthenticationFailed
    if the passphrase is wrong or the ciphertext has been tampered with."""
    try:
        return AESGCM(aes_key).decrypt(nonce, ciphertext, None)
    except InvalidTag:
        raise AuthenticationFailed(
            "Authentication failed: incorrect passphrase or the image has "
            "been altered. No message was recovered."
        )
