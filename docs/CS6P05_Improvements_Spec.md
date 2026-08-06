# CS6P05 Cyber Security Toolkit — Improvements Specification

**Status:** Proposed (no code changed yet)
**Scope:** Security-hardening and robustness increment to the existing LSB steganography + anti-forensics toolkit.
**Audience:** Implementation brief for Claude Code, and a working reference for the increment report.

---

## 1. Purpose

The existing toolkit works: it encodes and decodes a text message in a PNG via sequential LSB embedding, and detects file-type spoofing via magic-number analysis. This increment addresses three gaps:

1. **Correctness / robustness** — recursive menu navigation, a fragile sentinel-delimiter payload format, and crash-prone decode edge cases.
2. **Security** — the current tool provides concealment but not confidentiality (anyone who suspects LSB can read the message) and is trivially detectable by standard steganalysis (chi-square, RS analysis).
3. **Usability / packaging** — no scriptable interface, no automated test suite, not installable.

Dependencies to add: `Pillow`, `numpy`, `cryptography`, `pytest`.

---

## 2. Requirements

Requirements are grouped by workstream and ID-prefixed for traceability. Priority: A and B are foundational; C and D carry the security value; E is standout future work; F is packaging.

### Workstream A — Structural fixes

| ID | Requirement |
|----|-------------|
| REQ-A1 | Replace recursive menu navigation with bounded loops. No menu function may call a function that transitively re-enters it; control returns to a single top-level loop. |
| REQ-A2 | `decode_message()` extracts and returns the message only. It must not print the result or invoke menu navigation. |
| REQ-A3 | The caller prints the decoded message exactly once; remove the current double-print / `None`-return path. |
| REQ-A4 | Remove the unreachable dead code at the foot of `steg_read.py`. |

### Workstream B — Robust payload format

| ID | Requirement |
|----|-------------|
| REQ-B1 | Prepend a fixed-width length header (32-bit big-endian byte count) to the payload. Decode reads the header, then reads exactly N bytes. Replaces reliance on the `*-*` sentinel. |
| REQ-B2 | Compute capacity before embedding (`floor(channel_values / 8)` minus header/overhead) and reject oversized payloads with a clear error. Rename the misleading `max_bits` variable. |
| REQ-B3 | Decode fails gracefully — a declared length beyond capacity, or an image with no payload, returns a clean "no message" result rather than scanning the whole image or raising. |
| REQ-B4 | Guard the carrier format: reject lossy (JPEG) output, require PNG. Optionally validate the decode input is PNG using the existing magic-number logic. |

### Workstream C — Confidentiality (encryption)

| ID | Requirement |
|----|-------------|
| REQ-C1 | Encrypt the payload before embedding using AES-256-GCM. Key derived from a passphrase via scrypt with a random 16-byte salt. |
| REQ-C2 | Decode prompts for the passphrase, re-derives the key from the stored salt, and authenticates before decrypting. Wrong passphrase or tampered image fails cleanly with no plaintext leak. |
| REQ-C3 | A mode flag governs plaintext vs encrypted operation. Encryption is the recommended default; the plaintext path exists mainly for testing/debug. |

### Workstream D — Detection resistance (keyed scatter)

| ID | Requirement |
|----|-------------|
| REQ-D1 | Seed a PRNG from the derived key to produce a permutation of embedding positions; embed the ciphertext body in scattered order instead of sequentially. Decode regenerates the same permutation. |
| REQ-D2 | Determinism: same key plus same image dimensions yields the same order, and always round-trips. |
| REQ-D3 | The length header and salt live in a small fixed-position region (readable without a key); only the ciphertext body is scattered, using a seed derived from passphrase + stored salt. |

### Workstream E — Steganalysis detector (anti-forensics tool)

| ID | Requirement |
|----|-------------|
| REQ-E1 | Implement RS analysis: group pixels, apply mask and negated mask, count regular/singular groups, estimate the embedding rate, and flag. |
| REQ-E2 | Add a chi-square companion detector reporting embedding probability (and, for sequential embedding, the approximate boundary). |
| REQ-E3 | Report results through the anti-forensics menu, distinguishing a clean image (rate ~ 0) from a sequential-LSB image (rate high). |

### Workstream F — Usability and packaging

| ID | Requirement |
|----|-------------|
| REQ-F1 | Add an `argparse` non-interactive CLI (`encode`, `decode`, `detect`, `scan`) alongside the interactive menu. |
| REQ-F2 | Stand up a `pytest` suite and port the existing manual plan (T1–T11) into it. Set up early so tests accrue as each workstream lands. |
| REQ-F3 | Package with `pyproject.toml` and a console-script entry point. Lowest priority. |

---

## 3. Encryption design (detailed)

### 3.1 Key derivation

The passphrase is never used as a key directly. Per encode:

1. Generate a random 16-byte `salt`.
2. `derived = scrypt(passphrase, salt, n=2**15, r=8, p=1, dklen=64)`.
3. Split: `aes_key = derived[:32]` (AES-256), `scatter_seed = derived[32:]` (PRNG seed).

One passphrase drives both encryption and scatter order, so the user manages a single secret.

### 3.2 Encryption

- Cipher: AES-256-GCM.
- `nonce`: fresh random 12 bytes per encode (never reused — critical for GCM).
- `AESGCM(aes_key).encrypt(nonce, plaintext, None)` returns ciphertext with a 16-byte auth tag appended.

### 3.3 Embedded blob layout

Two regions:

**Fixed header (sequential LSBs, from pixel 0):**

```
magic    : 4 bytes  (b"STG1")
salt     : 16 bytes
nonce    : 12 bytes
body_len : 4 bytes  (uint32 big-endian, length of the encrypted body in bytes)
```

Total ~36 bytes. Readable without any key. Contains high-entropy random data (salt, nonce), so it does not produce a chi-square step.

**Scattered body:** the ciphertext+tag, placed across the remaining pixel positions in a permutation seeded by `scatter_seed`. Decode derives `scatter_seed` only after reading `salt` from the header — this resolves the salt/scatter dependency (REQ-D3).

### 3.4 Decode sequence

1. Read fixed header from sequential LSBs. If magic != `STG1` → "No hidden message detected."
2. Prompt passphrase; derive `aes_key` and `scatter_seed` using the read `salt`.
3. Regenerate the scatter permutation; read `body_len` bytes of ciphertext from scattered positions.
4. `AESGCM(aes_key).decrypt(nonce, body, None)`.
   - Success → return plaintext.
   - `InvalidTag` → clean failure (see 3.5).

### 3.5 User communication

**Encode:**
- Passphrase entered without echo (`getpass`), then re-entered to confirm (prevents lockout from a typo).
- Capacity check reported plainly, e.g. `Encrypted payload: 288 bytes; image capacity: 45,000 bytes — OK`.
- On success: save PNG + explicit warning that the passphrase is required to recover the message and cannot be reset or recovered.

**Decode — three distinct outcomes, three messages:**
- Success → print recovered message.
- No/invalid magic → `No hidden message detected in this image.`
- Auth failure (wrong passphrase OR tampered image) → a single, deliberately ambiguous message: `Authentication failed: incorrect passphrase or the image has been altered. No message was recovered.`

The ambiguity in the auth-failure case is intentional: distinguishing "wrong key" from "tampered" would give an attacker an oracle. Correct practice reveals neither.

### 3.6 Security properties delivered

- **Confidentiality** — AES-256.
- **Integrity / tamper-evidence** — GCM authentication.
- **Detection-resistance** — keyed scatter breaks the sequential chi-square signature and dilutes the RS signal.

All three from a single passphrase.

---

## 4. Unit tests

Fixtures synthesize small in-memory PNGs (gradient + random-noise) via `tmp_path`, so tests do not depend on bundled images (which can go stale).

### Round-trip & format (B1–B3, A2)
- `test_encode_decode_roundtrip` — known message survives encode → decode.
- `test_roundtrip_empty_message`
- `test_roundtrip_unicode`
- `test_roundtrip_message_containing_delimiter` — payload literally contains `*-*`; passes only because the length header replaced the sentinel.
- `test_roundtrip_at_exact_capacity`
- `test_capacity_exceeded_raises` — one byte over → clear error (B2).
- `test_decode_clean_image_returns_none` — no-payload image → clean result, never garbage or exception (locks down the crash edge case).

### Carrier guard (B4)
- `test_reject_jpeg_output`
- `test_decode_rejects_non_png` (or warns).

### Encryption (C1–C2)
- `test_encrypted_roundtrip` — correct passphrase recovers original.
- `test_wrong_passphrase_fails_cleanly` — auth error, no plaintext, no leaked traceback.
- `test_bit_tamper_detected` — flipping one stego bit trips GCM authentication.

### Keyed scatter (D1–D3)
- `test_scatter_roundtrip` — same key recovers the message.
- `test_scatter_wrong_key_fails` — different key cannot recover it.
- `test_permutation_deterministic` — same key + dimensions → identical index order.
- `test_scatter_removes_sequential_step` — chi-square scan over a scatter-embedded image shows no sharp boundary step (statistical; marked as such).

### Steganalysis detector (E1–E3)
- `test_rs_clean_image_low_rate` — clean fixture estimates near 0.
- `test_rs_detects_sequential_embed` — fully embedded image flags high.
- `test_rs_rate_monotonic` — embed 25/50/100%, assert estimated rate increases (demonstrates RS as a quantitative attack).
- `test_chi_square_flags_sequential`
- `test_chi_square_clean_low`

### MIME tool (lock down existing behaviour)
- `test_mime_detects_jpeg`, `test_mime_detects_png`, `test_mime_detects_pdf`, `test_mime_detects_mz`
- `test_mime_spoofed_extension` — PNG bytes behind a `.jpg` name flagged as mismatch.

### Control flow (A1)
- `test_menu_terminates_without_recursion` — feed a scripted input sequence via monkeypatched `input`; assert normal exit with no `RecursionError`.

---

## 5. Execution plan

**Do the implementation in Claude Code; use chat for design and review.**

Claude Code is the right venue: this is a coordinated multi-file refactor (A1 alone touches four files), it needs to install `cryptography` and run `pytest` iteratively against real images, and it persists edits to the real repo. The chat project mount is a read-only snapshot — unsuitable for edits, and prone to stale-file issues.

Chat stays useful for: locking design decisions before coding, reviewing diffs, the steganalysis maths, and report wording. Roughly: **decide in chat, build in Claude Code, review in chat.**

**Suggested sequence:**
1. `REQ-F2` — set up `pytest` first, so tests accrue as you go.
2. Workstream `A` — structural fixes (low risk, foundational).
3. Workstream `B` — payload format.
4. Workstream `C` — encryption (depends on B's blob format).
5. Workstream `D` — keyed scatter (depends on C's key + B's header).
6. Workstream `E` — steganalysis detector (self-contained; can run in parallel).
7. `REQ-F1`, `REQ-F3` — CLI and packaging last.

---

## 6. Report deliverables (separate, in report format)

A focused increment report will accompany the code, mirroring the existing report's structure and continuing its numbering (R6+, T12+). Planned sections: revised introduction/aims, literature review (LSB detectability, chi-square & RS steganalysis, encrypt-then-embed, keyed embedding), requirements (R-numbered table), design (encryption pipeline, blob layout, scatter, detector), implementation mapping, testing (Table-5-format test plan), evaluation (before/after detectability), and conclusion/future work. To be drafted after sign-off on section scope.
