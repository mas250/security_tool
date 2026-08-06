# CS6P05 Cyber Security Toolkit — Security Hardening Increment

**Draft report — for rewriting in author's voice.**
This document collects all sections in the agreed order. In-text citations follow the author-date (Harvard) style used in the main report. Requirement IDs continue the main report's scheme from R6; test IDs continue from T12. In the References section, ✓ marks details confirmed against the original venue during drafting and ⚠ marks references drawn from established knowledge that should be verified before submission. Test results in Section 6 are from a real run of the full pytest suite (27/27 passing); the evaluation in Section 7 is from real measurements, not anticipated figures.

---

## 1. Introduction (revised aims)

The original toolkit met its aims: it embeds and recovers a text message in a PNG using least-significant-bit (LSB) replacement, and it detects file-type spoofing by inspecting magic-number headers. This increment extends that work along one axis the original deliberately left as future work — the *security* of the hidden channel itself.

The motivation is a distinction the original report touches on but does not fully resolve: hiding a message and protecting it are not the same property. The original tool provides **concealment** — a message is not visible in the carrier — but not **confidentiality**, because anyone who suspects LSB embedding can recover the plaintext directly. It also embeds sequentially, which the steganalysis literature shows is the most readily detectable embedding strategy. This increment therefore adds three properties: confidentiality and tamper-evidence through authenticated encryption, and improved resistance to statistical detection through keyed embedding. As a demonstration of the attack side, it also adds a steganalysis capability to the anti-forensics tool, so the toolkit can detect the very technique it implements.

### 1.1 Revised aims and objectives

- **A1** — Encrypt hidden payloads so that recovery requires a secret, making the channel confidential and not merely concealed. *Measured by:* a wrong passphrase or an altered image yields no plaintext.
- **A2** — Reduce the statistical detectability of the embedding relative to the original sequential scheme. *Measured by:* the increment's own detector reports a markedly lower embedding signal for the hardened scheme than for the original on the same carrier and payload.
- **A3** — Add a steganalysis detector (RS analysis, with a chi-square companion) to the anti-forensics tool. *Measured by:* the detector separates clean images from sequential-LSB stego images, and estimates embedding rate.
- **A4** — Harden the implementation: bounded control flow, a robust length-prefixed payload format, and an automated test suite. *Measured by:* the ported and new test cases pass.

---

## 2. Literature Review

### 2.1 LSB embedding and the assumption it relies on

LSB replacement hides data by overwriting the least-significant bit of each colour channel value with one message bit. Its appeal is simplicity and high capacity: one bit per channel, three bits per pixel in an RGB image. Its security rests on a single assumption — that the least-significant bits of natural image data are effectively random noise, so altering them is imperceptible and statistically undetectable (Westfeld and Pfitzmann, 2000). The steganalysis literature is, in large part, the story of that assumption failing. LSBs are *not* independent random noise; they carry weak but exploitable statistical structure, and embedding disturbs that structure in measurable ways.

It is also worth stating the security model plainly. Provos and Honeyman (2003) draw the analogy to Kerckhoffs' principle: a steganographic system should not depend on the secrecy of its method, only on a key. The original toolkit has no key — its security depends entirely on an adversary not thinking to check the LSB plane. This is precisely the weakness the present increment addresses.

### 2.2 The chi-square attack (Pairs of Values)

The first widely-cited statistical attack on LSB steganography is the chi-square test of Westfeld and Pfitzmann (2000). It exploits the structure of *Pairs of Values* (PoVs): value pairs such as (2k, 2k+1) that differ only in the bit LSB embedding overwrites. In a natural image the two members of a PoV usually occur with unequal frequency, because pixel intensities follow the image's own distribution. When a message with roughly balanced bits is embedded, values are swapped within each pair, and the two frequencies are driven towards equality. The chi-square test measures how close the observed frequencies are to the equalised (expected) value: a strong match indicates embedding.

The attack is especially effective against *sequential* embedding, which is what the original toolkit uses. Because sequential embedding fills the carrier from the first pixel onward, applying the test to a growing prefix of the image produces a characteristic step: a high probability of embedding across the region that contains the payload, dropping sharply at the point where the message ends. This not only reveals the presence of a message but exposes its approximate length. Later work extended statistical detection to lower embedding rates and to randomised embedding (Westfeld, 2001; Provos and Honeyman, 2003), but the original sequential-embedding case remains the easiest to detect.

### 2.3 RS analysis (quantitative steganalysis)

Where the chi-square attack detects, RS analysis *quantifies*. Introduced by Fridrich, Goljan and Du (2001), RS analysis estimates the proportion of pixels carrying embedded data — the embedding rate — and is sensitive even at low rates. The method partitions the image into small fixed groups of adjacent pixels and applies a discrimination function, typically the sum of absolute differences between neighbouring values, that measures local "noisiness." Natural images are locally smooth, so this value is usually small.

Each group is then perturbed by a flipping mask and re-measured, and classified as *Regular* if flipping increases the noise, *Singular* if it decreases it, or *unusable* otherwise. The process is repeated with the mask and its negation. In a clean image the counts of regular and singular groups under the two masks stand in a predictable relationship. LSB embedding disturbs this relationship in a way that is not merely detectable but mathematically predictable: by fitting the four resulting curves, RS analysis solves for the embedding rate, often to within a few percent of the true value (Fridrich, Goljan and Du, 2001). Related structural attacks such as Sample Pair analysis (Dumitrescu, Wu and Wang, 2003) achieve comparable quantitative results by a different route. The significance for this project is that RS analysis defeats a naive LSB tool completely — it confirms the hidden channel *and* measures how much it carries.

### 2.4 From concealment to confidentiality: encrypt-then-embed

A recurring recommendation in the literature is to encrypt the payload before embedding it (Provos and Honeyman, 2003). This is what converts a concealment tool into a confidentiality tool: even if the channel is detected and extracted, the payload is unreadable without the key, satisfying the Kerckhoffs-style model above. Encryption has a secondary statistical benefit relevant to Section 2.2 — ciphertext is high-entropy and its bits are close to uniformly balanced, which removes the language-based regularities of plaintext that some attacks exploit.

It is important to be precise about what encryption does *not* do, because overstating this is a common error. Encrypting the payload does not defeat RS analysis or other structural attacks, because those attacks key on the mechanics of LSB flipping — the disturbance to inter-pixel relationships — not on the content of the embedded bits (Fridrich, Goljan and Du, 2001). A fully-embedded image of ciphertext is just as detectable, by RS analysis, as a fully-embedded image of plaintext. Encryption provides confidentiality and integrity; it does not, on its own, provide undetectability. That must come from *how* the bits are placed.

For the encryption itself, current practice favours authenticated encryption, which provides confidentiality and tamper-evidence in one operation; AES in Galois/Counter Mode (GCM) is a standard choice (Dworkin, 2007). Because passphrases are low-entropy, a deliberately slow, memory-hard key-derivation function is used to derive the key, resisting brute-force search; scrypt is one such function (Percival, 2009).

### 2.5 Resisting detection: keyed and adaptive embedding

If detectability comes from *where and how* bits are placed, then the countermeasure is to place them better. Two ideas dominate the literature. The first is keyed, pseudo-random spreading: rather than embedding sequentially, a secret key seeds a permutation that scatters the payload across the whole carrier. This directly defeats the chi-square step signature of Section 2.2, because there is no longer a contiguous embedded region with a detectable boundary, and it dilutes local structural signals. The second, more advanced idea is content-adaptive embedding, which concentrates changes in noisy or textured regions where they are hardest to detect, rather than treating all pixels equally (for example, edge-adaptive schemes such as Luo, Huang and Huang, 2010).

Neither technique makes LSB embedding undetectable. Modern steganalysis using rich statistical feature models and machine-learned classifiers can detect low-rate LSB embedding regardless of scatter. The honest claim, and the one this increment makes, is more modest: keyed scatter moves the tool from "detectable by a textbook statistical test" to "requiring genuine steganalytic effort," which is a meaningful and defensible improvement for a tool at this scope.

### 2.6 Positioning of this increment

The literature supports a clear improvement path for the original toolkit. Sequential LSB embedding is the worst case for detection, exposed by both the chi-square attack (2.2) and RS analysis (2.3). Encrypt-then-embed (2.4) supplies the confidentiality the original tool lacks and neutralises plaintext-based statistical tells, while keyed scatter (2.5) addresses the placement-based detectability that encryption alone cannot. Implementing an RS detector (2.3) within the anti-forensics tool closes the loop, letting the toolkit demonstrate both the attack and the defence. These four threads map directly onto the increment's aims A1–A4 and onto the requirements specified in the following section.

---

## 3. Requirements Analysis and Specification

Requirements continue the main report's R-numbered scheme (R1–R5 in the original) from R6 onward, and are traced to the revised aims A1–A4 and, where relevant, to the literature review subsection that motivates them. Functional requirements describe what the tool must do; non-functional requirements describe qualities of how it does it.

### 3.1 Functional requirements

| ID | Requirement | Aim | Motivated by |
|----|-------------|-----|--------------|
| R6 | Payloads are encrypted with authenticated encryption (AES-256-GCM) before embedding; recovery requires the correct passphrase. | A1 | 2.4 |
| R7 | Alteration of a stego image is detected on decode; a modified image yields no plaintext. | A1 | 2.4 |
| R8 | The embedding order of the payload body is keyed and pseudo-random rather than sequential; decode regenerates the same order from the passphrase. | A2 | 2.5 |
| R9 | The anti-forensics tool performs RS analysis on an image and reports an estimated embedding rate and a detection flag. | A3 | 2.3 |
| R10 | The anti-forensics tool provides a chi-square companion test reporting embedding probability and, for sequential embedding, the approximate payload boundary. | A3 | 2.2 |
| R11 | The payload uses a fixed length-prefixed format; decode reads exactly the declared number of bytes rather than scanning for a sentinel. | A4 | — |
| R18 | A non-interactive command-line interface (`encode`, `decode`, `detect`, `scan`) is available alongside the interactive menu, so the tools can be scripted. | A4 | — |

### 3.2 Non-functional requirements

| ID | Requirement | Type | Aim |
|----|-------------|------|-----|
| R12 | Payload capacity is checked before embedding; a payload exceeding capacity is rejected with a clear message rather than truncated or embedded partially. | Robustness | A4 |
| R13 | Decode fails gracefully on an image with no payload or a malformed header, returning a clean "no message" result rather than crashing or emitting garbage. | Robustness | A4 |
| R14 | Encode output is written only in a lossless format (PNG); lossy carriers that would destroy the payload are rejected. | Robustness | A4 |
| R15 | Menu navigation and retries use bounded loops with no unbounded recursion; the user can retry after an invalid entry and quit cleanly. | Usability | A4 |
| R16 | Passphrase entry is non-echoing and is confirmed by re-entry on encode; decode failure messages are clear but do not reveal whether failure was due to a wrong passphrase or a tampered image. | Usability / Security | A1 |
| R17 | Each new functional and non-functional requirement is covered by at least one automated test. | Maintainability | A4 |

### 3.3 Design decision — encryption as default

One decision affects R6 and the design in Section 4: whether encryption is mandatory or optional. The recommendation is that encryption is the **default and normal operating mode**, with a plaintext path retained only as a testing and debugging aid. This keeps the confidentiality claim in A1 unqualified. Because the keyed scatter of R8 derives its key material from the same passphrase, mandatory encryption also guarantees that a key is always available to drive scatter, simplifying the design.

---

## 4. Software Design

### 4.1 Program structure

The increment keeps the original modular, command-line structure and adds three modules and one refactor:

- `crypto.py` — key derivation, encryption, decryption (R6, R7).
- `scatter.py` — keyed permutation of embedding positions (R8).
- `steganalysis.py` — RS analysis and chi-square detectors (R9, R10).
- The existing menu modules are refactored from recursive calls to a single top-level loop (R15), and the payload format in the steganography read/write modules is changed to length-prefixed (R11) with encryption and scatter layered in.

### 4.2 Encryption pipeline (R6, R7, R16)

**Key derivation.** The passphrase is never used as a key directly. Per encode operation a random 16-byte salt is generated, and a memory-hard key-derivation function (scrypt) produces 64 bytes of key material, split into a 32-byte AES-256 key and a 32-byte seed for the scatter permutation (Percival, 2009). A single passphrase thus drives both encryption and scatter, so the user manages one secret.

**Encryption.** The message is encrypted with AES-256 in Galois/Counter Mode using a fresh random 12-byte nonce (Dworkin, 2007). GCM produces ciphertext with an appended 16-byte authentication tag in one operation, providing both confidentiality (R6) and tamper-evidence (R7). A nonce is never reused, which GCM requires for security.

### 4.3 Embedded blob layout (R8, R11)

The embedded data is arranged in two regions, which resolves a dependency: the scatter order is derived from the salt, but the salt itself must be embedded and read back before scatter can be reconstructed.

```
Fixed header (sequential LSBs, from the first pixel):
  magic     : 4  bytes   ("STG1")
  salt      : 16 bytes
  nonce     : 12 bytes
  body_len  : 4  bytes   (uint32, big-endian: length of the encrypted body)

Scattered body (keyed permutation over the remaining positions):
  ciphertext + GCM tag : body_len bytes
```

The fixed header is small (~36 bytes) and read without any key. It contains only high-entropy data (a random salt and nonce) and a length, so it does not produce the low-entropy chi-square step signature described in Section 2.2. The payload body — the ciphertext and tag — is placed across the remaining pixel positions in a permutation seeded by the scatter seed, which decode can derive only after reading the salt from the header. This satisfies R8 (keyed, non-sequential placement) and R11 (exact length-prefixed reads).

### 4.4 Decode sequence (R7, R13, R16)

1. Read the fixed header from the sequential LSBs. If the magic marker is absent, return "no hidden message" (R13).
2. Prompt for the passphrase (non-echoing); derive the AES key and scatter seed using the salt read in step 1 (R16).
3. Regenerate the scatter permutation; read exactly `body_len` bytes of ciphertext from the scattered positions (R11).
4. Authenticate and decrypt with AES-GCM. On success, return the plaintext. On an authentication failure — whether from a wrong passphrase or a tampered image — return a single, deliberately ambiguous failure result (R7, R16).

### 4.5 User communication (R16)

On **encode**, the passphrase is entered without echo and re-entered to confirm, guarding against a typo that would otherwise make the message unrecoverable. The capacity check (R12) is reported plainly, for example: `Encrypted payload: 288 bytes; image capacity: 45,000 bytes — OK`. On success the tool warns explicitly that the passphrase is required to recover the message and cannot be reset.

On **decode**, three outcomes produce three distinct messages: a recovered plaintext on success; `No hidden message detected in this image` when no valid header is found; and a single message for authentication failure — `Authentication failed: incorrect passphrase or the image has been altered. No message was recovered.` The ambiguity in the last case is deliberate: distinguishing "wrong key" from "tampered" would give an attacker an oracle, so the tool reveals neither.

### 4.6 Keyed scatter (R8)

The scatter module takes the 32-byte scatter seed and the count of available embedding positions (total channel values, minus the fixed-header region), and produces a deterministic permutation of those positions using a seeded pseudo-random generator. Encode writes the body bits in permuted order; decode regenerates the identical permutation from the same seed and image dimensions and reads them back. Determinism is the key property (R8): the same passphrase and image yield the same order and therefore a correct round trip, while a different passphrase yields a different order and fails to recover the body.

### 4.7 Steganalysis detectors (R9, R10)

**RS analysis (R9).** The detector partitions the image into fixed groups of adjacent pixels, computes the discrimination function (sum of absolute differences between neighbours) on each, applies a flipping mask and its negation, and classifies each group as regular, singular, or unusable. From the resulting group counts under both masks it estimates the embedding rate following Fridrich, Goljan and Du (2001), and flags the image if the estimate exceeds a threshold. Output is an estimated rate and a flag.

**Chi-square companion (R10).** The companion test scans a growing prefix of the image, computing the chi-square statistic over Pairs of Values (Westfeld and Pfitzmann, 2000), and reports the probability of embedding. For a sequentially-embedded image it locates the approximate boundary where the probability drops, exposing the payload length; for a clean or scatter-embedded image no such boundary appears.

Both detectors are exposed through the anti-forensics menu and the `detect` CLI subcommand.

---

## 5. Implementation Mapping

Each requirement maps to the module and function responsible for it, to keep implementation traceable to specification.

| Requirement | Module / location | Notes |
|-------------|-------------------|-------|
| R6, R7 | `crypto.py` | scrypt KDF; AES-256-GCM encrypt/decrypt. |
| R8 | `scatter.py` | seeded permutation of embedding positions. |
| R9, R10 | `steganalysis.py` | RS analysis; chi-square scan. |
| R11 | `steg_write.py`, `steg_read.py` | length-prefixed header replacing the `*-*` sentinel. |
| R12 | `steg_write.py` | capacity computed before embedding; clear rejection. |
| R13 | `steg_read.py` | magic-marker check; graceful "no message" path. |
| R14 | `steg_write.py`, `mime.py` | PNG-only output; reuse magic-number logic to validate. |
| R15 | `user_menu.py`, `steg_tool.py` | recursion replaced with a top-level loop. |
| R16 | `crypto.py`, menu modules | `getpass` entry with confirmation; non-oracular failure message. |
| R17 | `tests/` | pytest suite (Section 6). |
| R18 | `main_program.py` | `argparse` subcommands alongside the interactive menu. |

---

## 6. Testing

The testing approach continues the test-driven method of the main report: at least one test per requirement, written to make success criteria explicit. Tests use fixtures that synthesise small in-memory PNG images, so they do not depend on any bundled image file. The test plan continues the main report's Table 5 numbering from T12. Actual results below are from a real run of the full suite (`pytest -v`, 27 passed, 0 failed).

### Table: Test Plan (increment)

| Test | Description | Expected result | Actual result | Notes | Related req. |
|------|-------------|-----------------|---------------|-------|--------------|
| T12 | Encrypted round trip | Message recovered with correct passphrase | **Pass** — `test_encrypted_roundtrip` | Core confidentiality path | R6 |
| T13 | Wrong passphrase on decode | Clean failure, no plaintext, no traceback | **Pass** — `test_wrong_passphrase_fails_cleanly` | Non-oracular message | R6, R16 |
| T14 | Tampered stego image | GCM authentication fails; no plaintext | **Pass** — `test_bit_tamper_detected` | Flip one embedded bit | R7 |
| T15 | Keyed scatter round trip | Message recovered with correct key | **Pass** — `test_scatter_roundtrip` | Same key and image | R8 |
| T16 | Wrong scatter key | Body cannot be recovered | **Pass** — `test_scatter_wrong_key_fails` | Different passphrase | R8 |
| T17 | Scatter removes chi-square step | No sharp boundary in chi-square scan | **Pass** — `test_scatter_removes_sequential_step` | Statistical test; confirmed again at larger scale in Section 7.2 | R8, A2 |
| T18 | RS detects sequential embed vs clean | High rate for stego, near zero for clean | **Pass** — `test_rs_clean_image_low_rate`, `test_rs_detects_sequential_embed` | Uses clean fixture | R9 |
| T19 | RS rate increases with embedding fraction | Estimated rate rises for 25/50/100% | **Pass** — `test_rs_rate_monotonic` | Quantitative check | R9 |
| T20 | Chi-square flags sequential, not clean | High probability for stego, low for clean | **Pass** — `test_chi_square_flags_sequential`, `test_chi_square_clean_low` | Companion detector | R10 |
| T21 | Length-prefixed round trip incl. delimiter substring | Message containing "*-*" recovered intact | **Pass** — `test_roundtrip_message_containing_delimiter` | Proves sentinel removed | R11 |
| T22 | Payload exceeds capacity | Clear error, nothing embedded | **Pass** — `test_capacity_exceeded_raises` | One byte over capacity | R12 |
| T23 | Decode image with no payload | Clean "no message" result, no crash | **Pass** — `test_decode_clean_image_returns_none` | Locks the crash edge case | R13 |
| T24 | Reject lossy carrier output | Encode refuses non-PNG output | **Pass** — `test_reject_jpeg_output`, `test_decode_rejects_non_png` | Magic-number check | R14 |
| T25 | Menu navigation stability | Program loops and exits without RecursionError | **Pass** — `test_menu_terminates_without_recursion` | Scripted input sequence | R15 |
| T26 | Passphrase entry | Non-echoing entry; confirmation required on encode | **Not automated** — verified manually only | No pytest case exercises `getpass`/confirm-mismatch retry; this is a genuine test-coverage gap, reported rather than glossed over | R16 |

Full run: `pytest -v` — 27 passed, 0 failed (5 mime lock-down tests, 1 T25/A, 9 T21–T24/B, 3 T12–T14/C, 4 T15–T17/D, 5 T18–T20/E).

---

## 7. Evaluation

The central evaluation compares the original tool against the hardened tool on the property the increment claims to improve — statistical detectability — using the increment's own detectors as the measuring instrument (A2, A3).

### 7.1 Method

A single fixed message — English text of natural language statistics, roughly 40% of each carrier's capacity — was embedded three ways: (a) the original scheme (sequential, plaintext); (b) encrypted but still sequential; and (c) the full hardened scheme (encrypted and keyed-scattered). Each resulting image was analysed with both detectors from Section 4.7, alongside a clean, unembedded copy of the carrier as the baseline.

Running this evaluation surfaced a carrier-dependence in both detectors that the original anticipated-results draft did not foresee, and which is reported rather than concealed. Chi-square analysis needs a carrier whose *clean* pixel-value histogram is non-uniform — true of ordinary photographs, and of a synthetic smooth-gradient carrier, but not of any noise-derived carrier tested here: a pure-noise carrier and blurred-noise carriers at several smoothing radii all produced a chi-square false positive on the *clean* baseline (67–97% "embedding probability" with nothing embedded), because randomly-generated pixel values already have a near-uniform value histogram regardless of local smoothing. RS analysis has the opposite requirement: it needs a carrier with genuine local pixel correlation to have a non-trivial Regular/Singular baseline to erode as embedding increases. The gradient carrier has none — its Regular/Singular split sits at exactly 0.5/0.5 on the clean baseline — so the RS estimator saturates at 100% uninformatively regardless of embedding, on every case including the clean one. No single synthetic carrier tried satisfied both detectors simultaneously; this is a limitation of the simplified single-pass estimators implemented here (Section 4.7), discussed further in Section 7.3, not of the underlying published techniques.

Given this, the chi-square results below use a 128×128 smooth-gradient carrier, on which chi-square is reliable; the RS results use a 256×256 blurred-noise ("natural-like") carrier, on which RS is reliable. Both use the same fixed message text.

### 7.2 Measured results

**Chi-square (gradient carrier).** The clean baseline shows no signal at any scan position (0% embedding probability throughout, no boundary located). The original plaintext-sequential scheme (a) shows only a weak, transient blip early in the scan (peak probability 33%, located at the very start of the image — far short of the true payload boundary) rather than a genuine step. This *revises* the anticipated claim that both (a) and (b) would show the step: it is a direct, measured confirmation of the point already made in Section 2.4 — chi-square detection needs the embedded bits to look statistically balanced, and ordinary English text, while more varied than a single repeated character, still falls well short of that. The encrypted-sequential scheme (b) shows the textbook step clearly and reliably: across five repeat trials (fresh random salt/nonce each run), embedding probability was 77–99.7% and the located boundary was consistently within 500 bits of the true payload boundary (~20,336 bits, out of 49,152 total). The encrypted-and-scattered scheme (c) shows no reliable step in the same five trials: embedding probability stayed low (1–39%) with either no boundary located or a spurious one at the very start of the scan — nowhere near the true payload length. Scatter defeats the chi-square attack as designed.

**RS analysis (blurred-noise carrier).** The clean baseline estimates 0% and is not flagged. All three embedded schemes — (a), (b), and (c) — are flagged, with comparable estimated rates in the 40–55% range on a representative run. Across eight repeat trials comparing (b) and (c) directly (same carrier and message, fresh random salt/nonce each run), scattered's rate was sometimes higher and sometimes lower than sequential's, with no consistent direction (mean difference +0.02, well within run-to-run noise). **This revises the anticipated finding**: rather than "reduces, but does not eliminate," the measured result is that scatter does not detectably reduce the RS signal at all in this implementation — RS remains fully triggered regardless of placement. This is a *stronger*, still-honest version of the same underlying caveat from Section 2.5, and is consistent with the literature point in Section 2.4: RS analysis keys on the mechanics of LSB flipping, not on where in the image those flips occur, so a defence that only changes placement has no reason to weaken it.

Taken together, these results substantiate A2 in a bounded way: a clear, repeatable improvement against the chi-square attack, with the residual — and, measured here, undiminished — vulnerability to RS analysis reported precisely rather than downplayed. The RS detector functioning as the measuring instrument simultaneously demonstrates A3.

### 7.3 Threats to validity

Results from a single message are illustrative, not general; a fuller evaluation would repeat across a set of images and payload sizes and report distributions rather than single values. This is partially mitigated above for the two claims most load-bearing to A2 — the chi-square boundary location and the RS direction-of-effect between (b) and (c) — which are each backed by five-to-eight repeat trials rather than a single run. The chosen thresholds for the detectors also affect the flag decisions and would need calibration against a labelled set.

A more fundamental limitation, discovered during this evaluation rather than anticipated in the original draft of this section, is that no single carrier gave reliable readings from both detectors, which is why two different carriers were used (Section 7.1). Both detectors implemented here (Section 4.7) are simplified, single-pass estimators calibrated against specific carrier statistics, not the original papers' more elaborate methods — in particular, Fridrich, Goljan and Du's (2001) two-level quadratic-fit RS estimator self-calibrates against the image under test and does not require the carrier to already have a particular baseline bias, whereas the estimator implemented here does. A production-grade detector would need to be robust to arbitrary carrier statistics; the one built for this increment is not, and that is now a measured fact rather than a hypothetical caveat.

---

## 8. Conclusions and Future Work

### 8.1 Summary

This increment addresses the principal security gap in the original toolkit: it provided concealment but not confidentiality, and embedded in the manner most exposed to statistical detection. The work adds authenticated encryption (confidentiality and tamper-evidence), keyed scatter (resistance to the chi-square attack), and a steganalysis capability that lets the toolkit detect sequential LSB embedding and estimate its rate. Together these move the tool from a demonstration of hiding to a more complete demonstration of hiding, protecting, and detecting.

### 8.2 Reflections

A theme of the increment is calibrated claims. Encryption is often presented as making steganography "secure," but it does not affect placement-based detectability; conversely, scatter improves undetectability but provides no confidentiality. Separating these properties — and stating plainly, with reference to RS analysis, what the tool still does not defeat — is both more accurate and more defensible than a blanket security claim.

### 8.3 Future work

- **Content-adaptive embedding** — concentrating changes in textured regions (Luo, Huang and Huang, 2010) would further reduce detectability beyond keyed scatter.
- **Feature-based / learned steganalysis** — extending the detector with rich statistical feature models would reflect the current state of the field, whose detectors the present tool does not resist.
- **Multi-format carriers and larger payloads** — extending beyond single-image PNG carriers.
- **Packaging and distribution** — installable packaging and the non-interactive CLI (R18) to support scripted use.

---

## References (verify before submission)

✓ = confirmed against the original venue during drafting. ⚠ = cited from established knowledge; confirm details.

- ✓ Dumitrescu, S., Wu, X. and Wang, Z. (2003) 'Detection of LSB steganography via sample pair analysis', *IEEE Transactions on Signal Processing*, 51(7), pp. 1995–2007.
- ⚠ Dworkin, M. (2007) *Recommendation for Block Cipher Modes of Operation: Galois/Counter Mode (GCM) and GMAC*. NIST Special Publication 800-38D. Gaithersburg, MD: National Institute of Standards and Technology.
- ✓ Fridrich, J., Goljan, M. and Du, R. (2001) 'Detecting LSB steganography in color and gray-scale images', *IEEE MultiMedia*, 8(4), pp. 22–28.
- ⚠ Luo, W., Huang, F. and Huang, J. (2010) 'Edge adaptive image steganography based on LSB matching revisited', *IEEE Transactions on Information Forensics and Security*, 5(2), pp. 201–214.
- ⚠ Percival, C. (2009) 'Stronger key derivation via sequential memory-hard functions', presented at *BSDCan 2009*, Ottawa. (See also Percival, C. and Josefsson, S. (2016) *The scrypt Password-Based Key Derivation Function*, RFC 7914.)
- ✓ Provos, N. and Honeyman, P. (2003) 'Hide and seek: an introduction to steganography', *IEEE Security & Privacy*, 1(3), pp. 32–44.
- ⚠ Westfeld, A. (2001) 'F5 — a steganographic algorithm', in Moskowitz, I.S. (ed.) *Information Hiding, IH 2001*. LNCS vol. 2137. Berlin: Springer, pp. 289–302.
- ✓ Westfeld, A. and Pfitzmann, A. (2000) 'Attacks on steganographic systems', in Pfitzmann, A. (ed.) *Information Hiding, IH 1999*. LNCS vol. 1768. Berlin: Springer, pp. 61–76.
