# Deterministic Emoji Mnemonic Encoding (DEME)

## Guan

Internet-Draft: draft-guan-emoji-mnemonic-01
Intended status: Informational
Obsoletes: draft-guan-emoji-mnemonic-00
Expires: May 29, 2027

---

## Abstract

This document specifies the Deterministic Emoji Mnemonic Encoding (DEME), a
method for generating memorable, deterministic sequences of emoji symbols from a
cryptographic seed. DEME produces reproducible mnemonic phrases suitable for
human memorization. The encoding is deterministic, stateless, and requires no
persistent storage beyond the seed.

**This revision corrects the entropy arithmetic of draft 00**, which overstated
the entropy of two of the four symbol sets by 9 and 24 bits respectively, and
replaces the illustrative worked example with an executable check value.

## 1. Introduction

Human-friendly representations of cryptographic material are essential for
systems where users must memorize or transcribe secrets. BIP-39 [BIP39] addresses
this need with word-based mnemonics. No standard exists for emoji-based
mnemonics, despite emoji's:

- Global recognizability across languages
- Visual distinctiveness reducing transcription errors
- Narrative potential supporting memory palace techniques [YATES]

Some existing emoji mnemonic implementations lose entropy by mapping a bit stream
onto a symbol set through arithmetic halving or by rounding the index. DEME
instead reads an exact fixed-width bit chunk per symbol and indexes the symbol
table directly.

### 1.1 Requirements Language

The key words "MUST", "MUST NOT", "REQUIRED", "SHALL", "SHALL NOT", "SHOULD",
"SHOULD NOT", "RECOMMENDED", "MAY", and "OPTIONAL" in this document are to be
interpreted as described in [RFC2119].

### 1.2 Design Goals

1. **Determinism** — identical inputs always produce identical output
2. **Statelessness** — no storage required beyond the seed
3. **Entropy honesty** — every entropy figure in this document is measured from
   the symbol table, never assumed from a tier's name
4. **Visual distinctiveness** — symbols selected for easy differentiation
5. **Cross-platform compatibility** — single Unicode codepoint symbols only

> Draft 00 listed "entropy preservation — no information loss during encoding" as
> goal 1. That is true of the *encoding step* and it was misleading as a headline,
> because encoding is lossless while the *symbol table itself* has fewer distinct
> symbols than it has slots. Goal 3 replaces it with the claim that can actually
> be checked.

## 2. Terminology

- **Seed** — The high-entropy secret from which the mnemonic is derived
- **Symbol Table** — The single normative ordered array of codepoints defined in
  Section 3
- **Symbol Set** — A tier derived from the Symbol Table by the repeat rule in
  Section 3.2. A symbol set is an *array*, and its length is not its vocabulary
- **Array Length** — The number of slots in a symbol set
- **Vocabulary** — The number of *distinct* symbols in a symbol set. This is the
  quantity that determines entropy, and it may be smaller than the array length
- **Encoding Function** — The deterministic algorithm mapping seed → symbol
  sequence

## 3. Symbol Set Definitions

DEME defines four tier identifiers. **All four are derived from one normative
Symbol Table.** Implementations MUST support at least `emoji-256` and
`emoji-2048`.

### 3.1 Symbol Requirements

All symbols in the Symbol Table MUST:

1. Consist of exactly one Unicode codepoint (no ZWJ sequences, no variation
   selectors, no combining marks)
2. Have no skin-tone modifier variants (Fitzpatrick modifiers excluded)
3. Be displayable on major platforms (iOS, Android, Windows, macOS, Linux)

Symbols MUST NOT include:

1. Regional indicator symbols (flag components)
2. Keycap base characters (U+0023, U+002A, U+0030–U+0039)
3. Symbols likely to be rendered identically on common platforms

**Requirement 4 of draft 00 — "Be visually distinct from other symbols in the
same set" — is WITHDRAWN as a normative requirement.** Measurement showed the
`emoji-1024` and `emoji-2048` sets contain repeated symbols, so the requirement
was not satisfiable by any table that meets requirement 1 with the available
single-codepoint inventory. Section 3.3 states the actual property instead.

### 3.2 The Normative Symbol Table and the Repeat Rule

The Symbol Table is the array `A` of exactly **1024** codepoints defined in
`tests/conformance/deme-symbol-table.json`. Its normative digest is:

    table_id           = deme-symbols-1024
    array_length       = 1024
    distinct_symbols   = 645
    sha256_utf8_concat = 73760de6c5d8abf2a6baf3ac8254eaa5e745b38ec128ce20d8bcba33692ba820

where `sha256_utf8_concat` is the SHA-256 of the UTF-8 encoding of the 1024
symbols concatenated with no separator, in array order.

The tiers are defined **only** in terms of `A`:

| Identifier   | Array Length | Derivation          | Bits/Symbol |
|--------------|--------------|---------------------|-------------|
| `emoji-256`  | 256          | `A[0:256]`          | 8           |
| `emoji-512`  | 512          | `A[0:512]`          | 9           |
| `emoji-1024` | 1024         | `A[0:1024]`         | 10          |
| `emoji-2048` | 2048         | `A[0:1024] ‖ A[0:1024]` | 11      |

**The padding rule.** `A[645:1024]` MUST equal `A[0:379]` elementwise. In other
words every tier is an exact prefix of `A` except `emoji-2048`, which is `A`
concatenated with itself. An implementation MUST NOT maintain a second table, and
MUST NOT generate its own padding.

> **Why this is normative and not merely descriptive.** Draft 00 defined four
> sets without saying they were related, so a reimplementation reading the prose
> could have produced a different `emoji-2048` — for example by padding with a
> fresh inventory rather than by repeating — and still satisfied every sentence of
> the spec. The repeat rule makes such a reimplementation non-conforming, and the
> conformance vectors in Appendix A make the divergence observable.

### 3.3 Achieved Entropy — Measured, Not Named

**The tier identifier's number denotes ARRAY LENGTH. It does not denote
vocabulary, and it does not denote entropy.** The following table is normative
and MUST be reproduced by any implementation that reports entropy to a user:

| Identifier   | Array Length | Distinct | Shannon H/sym | Min-entropy/sym | 12-symbol Shannon | **12-symbol min-entropy** |
|--------------|--------------|----------|---------------|-----------------|-------------------|---------------------------|
| `emoji-256`  | 256          | 256      | 8.000000      | 8.000000        | 96.0000           | **96.0000**               |
| `emoji-512`  | 512          | 512      | 9.000000      | 9.000000        | 108.0000          | **108.0000**              |
| `emoji-1024` | 1024         | **645**  | 9.259766      | 9.000000        | 111.1172          | **108.0000**              |
| `emoji-2048` | 2048         | **645**  | 9.259766      | 9.000000        | 111.1172          | **108.0000**              |

**Min-entropy is the correct figure for a guessing attack**, because a brute-force
search tests the single most likely phrase first. Shannon entropy describes the
distribution, not the attack, and reporting it as the strength of a mnemonic is
an overstatement. Implementations MUST report the min-entropy column and SHOULD
report Shannon entropy only alongside it, labelled.

Multiplicity histograms, measured:

    emoji-1024  { 1 distinct-copy: 266 symbols, 2 copies: 379 symbols }
    emoji-2048  { 2 copies: 266 symbols, 4 copies: 379 symbols }

`emoji-256` and `emoji-512` are the only tiers whose array length equals their
vocabulary. **No tier above 512 has a vocabulary larger than 645 distinct
symbols**, because there are not enough qualifying single-codepoint emoji to fill
more slots without repeating.

### 3.4 Relationship Between the Tiers — Consequence of the Repeat Rule

Two consequences follow directly from Section 3.2 and MUST be understood by an
implementer:

1. **`emoji-1024` and `emoji-2048` are vocabulary-identical.** Both resolve
   against the same 645 distinct symbols. The 2048 tier therefore buys **no**
   vocabulary over the 1024 tier. It buys 11-bit indexing, which is a different
   property.
2. **`emoji-256` and `emoji-512` are strict prefixes of `emoji-1024`.** A symbol
   at index `i < 256` denotes the same codepoint in all four tiers.

> **Naming decision, stated explicitly because it is load-bearing.** The tier
> identifiers are retained as-is rather than renamed to describe their vocabulary
> (for example a single `emoji-645`). The identifiers are already carried on the
> wire by a published implementation (`@retiform/passgen` v0.3.5, where
> `emoji-1024` is the default), so renaming would be a breaking change to a live
> consumer surface rather than a documentation edit. Retention is therefore the
> only form compatible with the change's actual scope. The cost of retention is
> this paragraph and the achieved-entropy table above: **the name is an array
> length, and any reader who needs a strength figure must read Section 3.3, not
> the name.**

### 3.5 Power-of-Two Requirement

All symbol sets in this version MUST have an array length that is an exact power
of two, and the bits-per-symbol value MUST equal `log2(array_length)`.

## 4. Encoding Algorithm

### 4.1 Inputs

- `seed` (REQUIRED) — High-entropy secret, arbitrary length. MUST NOT contain
  U+0000.
- `set_identifier` (REQUIRED) — One of: `emoji-256`, `emoji-512`, `emoji-1024`,
  `emoji-2048`
- `count` (REQUIRED) — Number of symbols to generate, integer in 1..64
- `salt` (OPTIONAL) — Additional entropy source, arbitrary string, default empty.
  MUST NOT contain U+0000.

### 4.2 Hash Generation

    input  = salt ‖ "\0" ‖ seed ‖ "\0" ‖ set_identifier ‖ "\0" ‖ "emoji"
    digest = SHA3-512(input)

Where `‖` denotes concatenation, `"\0"` is a single null byte (U+0000), and the
input encoding MUST be UTF-8.

**Normative rejection.** An implementation MUST reject any input in which `seed`
or `salt` contains U+0000, and MUST NOT silently concatenate it.

> **Why this is a MUST and not a SHOULD.** The null byte is the field separator,
> so a separator that can occur inside the fields it separates does not separate
> them. Measured against the reference implementation of draft 00:
>
>     salt = "a\x00b", seed = "c"    ->  a\x00b\x00c\x00emoji-2048\x00emoji
>     salt = "a",      seed = "b\x00c" ->  a\x00b\x00c\x00emoji-2048\x00emoji
>
> Both inputs produce the identical hash input, hence the identical digest and the
> identical phrase. Two different (salt, seed) pairs collide. The vectors
> `reject-nul-in-mergesalt` and `reject-nul-in-seed` in Appendix A witness both
> halves; rejecting only one half leaves the separator forgeable.
>
> A length-prefixed construction would also close the defect and is a legitimate
> alternative design. It is not adopted here because it would change every
> published phrase, which is outside this revision's scope. Rejection is the
> compatible fix.

### 4.3 Symbol Extraction

Given the initial `digest` (512 bits) and `count`, compute `required_bits = count
× bits_per_symbol`.

If `required_bits > 512`, additional digests are produced as:

    digest_i = SHA3-512(digest_{i-1} ‖ "\0" ‖ decimal(i))

for `i = 1, 2, …` until `digest_count × 512 ≥ required_bits`.

Bits are read from the concatenation of the digests, each rendered as 512 bits
big-endian, as a continuous bit stream with no separator.

For each symbol position `k` (0-indexed):

    bit_offset = k × bits_per_symbol
    chunk      = bit_stream[bit_offset : bit_offset + bits_per_symbol]
    index      = integer_value(chunk) mod array_length
    symbol     = SymbolSet[index]

**Normative note on `mod`.** Because Section 3.5 requires `array_length` to be a
power of two and `bits_per_symbol = log2(array_length)`, the maximum chunk value
is `2^bits_per_symbol − 1 = array_length − 1`, so the `mod` operation is the
**identity function** for every set defined in this document. It is retained for
forward compatibility with a future non-power-of-two set, and it is not what
guarantees uniformity here — the exact power-of-two sizing does.

> Draft 00 stated unconditionally that "the `mod` operation ensures uniform
> distribution across the symbol set." That sentence is false for a
> non-power-of-two set, where `mod` introduces modulo bias, and it is vacuous for
> every set in this document, where `mod` does nothing. A future revision that
> registers a non-power-of-two set MUST use rejection sampling, not `mod`, and
> MUST say so.

**The rehash boundary**, measured and normative for conformance. The last `count`
that fits in one digest, and the first that requires two:

| Identifier   | last 1-digest count | first 2-digest count |
|--------------|---------------------|----------------------|
| `emoji-256`  | 64 (the maximum)    | n/a                  |
| `emoji-512`  | 56                  | 57                   |
| `emoji-1024` | 51                  | 52                   |
| `emoji-2048` | 46                  | 47                   |

### 4.4 Example — A Real Check Value

    seed           = "my-secret-master-key"
    set_identifier = "emoji-2048"
    count          = 12
    salt           = ""

    input          = "\0my-secret-master-key\0emoji-2048\0emoji"
    SHA3-512       = 6e0189be7a47368a5a71395a6aeb1f25
                      c6ee5d3ce800eca200ddedff71123c3b
                     c525b5d1fcc8c15ec4b92f07f61fbc01
                     792e473a096db55c45f9d6ad16ec53e6

    indices        = 880, 98, 892, 1956, 923, 553, 846, 313, 723, 698, 1598, 604
    codepoints     = U+1F46C U+1F3A4 U+1F478 U+1F4A0 U+1F497 U+1F64D
                     U+1F44A U+1F4BA U+1F384 U+1F36A U+264C  U+1F3E4
    phrase         = 👬 🎤 👸 💠 💗 🙍 👊 💺 🎄 🍪 ♌ 🏤

This value was produced by the reference implementation and independently
re-derived from the symbol table; both agree. It is vector `spec-4.4-example` in
Appendix A.

> Draft 00 printed `🦊 🌊 🏔️ 📚 🔥 🌙 ⚔️ 🍃 🐋 🔮 🏛️  🌸` here, labelled
> "illustrative", with no check value — so the example could not be reproduced or
> contradicted. It also contained a **double space** between the tenth and
> eleventh symbols, in a format where one space is the separator. Both are
> corrected above.

## 5. Deterministic Generation Guarantee

For all valid inputs:

    encode(seed, set_identifier, count, salt) == encode(seed, set_identifier, count, salt)

across all conforming implementations, on all platforms, at all times. This
property enables brain-wallet usage: a user who remembers the seed can regenerate
the exact mnemonic on any device without stored state.

**This guarantee is verified by the conformance vectors in Appendix A, which are
normative.** A claim of determinism with no vector set is unverifiable from the
document alone.

## 6. Entropy Analysis

### 6.1 Achieved Entropy and Brute-Force Cost

Using the measured min-entropy of Section 3.3 and the standard brute-force
expectation `2^(H−1) / rate` at 10^12 guesses per second (one year = 365.25 days):

| Set + Count      | Min-entropy (bits) | Brute-force time at 10^12/s |
|------------------|--------------------|-----------------------------|
| `emoji-256` × 12 | 96                 | ~1.26 × 10^9 years          |
| `emoji-512` × 12 | 108                | ~5.14 × 10^12 years         |
| `emoji-1024` × 12| **108**            | ~5.14 × 10^12 years         |
| `emoji-2048` × 12| **108**            | ~5.14 × 10^12 years         |
| `emoji-2048` × 24| 216                | ~1.67 × 10^45 years         |

Note that the last three rows of twelve are **identical**, because the three tiers
have identical vocabulary. Any table that shows `emoji-1024` and `emoji-2048`
differing at the same count is not measuring the implemented table.

> **Draft 00's table was internally inconsistent, not merely mislabelled.** It
> stated a rate of 10^12 guesses/second and gave the crack times `~1.5 days`,
> `~1.7 years`, `~6.9 centuries`, `~28,000 centuries`. Converting each row to
> years and solving for the rate that row implies:
>
> | bits | stated time | implied rate      |
> |------|-------------|-------------------|
> | 96   | ~1.5 days   | 3.06 × 10^23 /s   |
> | 108  | ~1.7 years  | 3.02 × 10^24 /s   |
> | 120  | ~6.9 cent.  | 3.05 × 10^25 /s   |
> | 132  | ~28,000 cent.| 3.08 × 10^25 /s  |
>
> **No two rows agree on a rate.** Consecutive ratios are 413.9, 405.9 and 4058.0
> where each 12-bit step requires exactly 4096; the first two steps are ten times
> too small and the last is close to correct. The table is therefore wrong in two
> independent ways at once — the base rate is not 10^12, and the row-to-row scaling
> is not consistent with itself. It is withdrawn rather than corrected in place,
> because a repair would have required guessing which of its two errors was
> intended.

**The honest framing, and the one an implementer should carry away:** these times
are not the security of a DEME phrase. They are the cost of brute-forcing a
uniformly random seed *given* the phrase. No realistic attack on a well-chosen
seed is a brute-force attack; the numbers above exist to compare tier choices
against each other, and they are only meaningful in that comparison.

### 6.2 Comparison with BIP-39

BIP-39 with a 2048-word list encodes 11 bits per word. Twelve words encode 132
bits, of which **128 bits are entropy** and **4 bits are a checksum** [BIP39]. The
checksum is not entropy and does not contribute to resistance against enumeration.

| System                 | 12 units encoded | Entropy (bits) | 24 units encoded | Entropy (bits) |
|------------------------|------------------|----------------|------------------|----------------|
| BIP-39 (2048 words)    | 132              | **128**        | 264              | **256**        |
| DEME `emoji-2048`      | 132              | **108**        | 264              | **216**        |

⇒ **DEME `emoji-2048` × 12 is 20 bits weaker than BIP-39 × 12, and × 24 is 40
bits weaker**, on a min-entropy basis.

> **Draft 00 stated that DEME and BIP-39 were equal at both lengths.** That was
> wrong in two directions at once: it treated BIP-39's 4-bit checksum as entropy,
> overstating BIP-39 by 4 bits, and it treated `emoji-2048`'s 11 bits per symbol
> as real, overstating DEME by 3 bits per symbol. A 20-bit gap is a factor of
> roughly one million in enumeration cost, and it belongs in the document rather
> than in a footnote.
>
> **The consequence an implementer should draw, stated plainly:** DEME's advantage
> over BIP-39 is memorability and cross-language recognizability. It is not
> entropy density, and this document should not be read as claiming it. An
> application that needs 128 bits of mnemonic entropy SHOULD use a count of at
> least 15 at `emoji-2048` (15 × 9 = 135 min-entropy bits), or a different scheme.

## 7. Security Considerations

### 7.1 Seed Entropy

DEME is a representation scheme, not an entropy source. The security of a DEME
mnemonic depends entirely on the entropy of the seed.

**Implementations SHOULD accept a caller-declared entropy estimate, and SHOULD
warn when that declared estimate is below 80 bits.**

> Draft 00 required implementations to "warn users when seed entropy falls below
> 80 bits." **An implementation cannot measure the entropy of an arbitrary
> string** — a 100-character run of one letter carries about zero bits, and a
> 12-character random string carries about 70. The requirement had no observable
> satisfaction condition, so it would have been either ignored or implemented as a
> length check that means nothing. This revision moves the estimate to the caller,
> where the information exists, and downgrades the warning to SHOULD.

### 7.2 Salt Usage

An optional salt adds defence against precomputation at the cost of requiring two
memorized secrets. This tradeoff is application-dependent. A salt MUST NOT
contain U+0000 (Section 4.2).

### 7.3 Symbol Rendering

Different platforms render emoji differently. A phrase validated on one device may
display differently on another. Implementations SHOULD provide a codepoint listing
alongside rendered emoji for verification, and SHOULD publish the table digest
(Section 3.2) so a verifier can confirm it is using the same table.

### 7.4 Transcription Risk

Emoji are not human-transcribable in the way alphanumeric characters are. DEME is
optimized for memory and digital copy-paste, not manual transcription.

### 7.5 Repeated Symbols and Shoulder Surfing

Because `emoji-1024` and `emoji-2048` contain repeated symbols, a phrase drawn from
either tier may display the same symbol twice for different indices. This is
expected and is not an encoding error — it is a property of the table, documented
in Section 3.3. A verifier comparing a rendered phrase against a stored one MUST
compare codepoints, not visual distinctness.

## 8. IANA Considerations

This document makes no requests of IANA. Future versions may register set
identifiers.

## 9. References

### 9.1 Normative References

- [RFC2119] Bradner, S., "Key words for use in RFCs to Indicate Requirement
  Levels", BCP 14, RFC 2119, March 1997.
- [SHA3] NIST FIPS 202, "SHA-3 Standard: Permutation-Based Hash and
  Extendable-Output Functions", August 2015.
- [UNICODE] The Unicode Consortium, "The Unicode Standard, Version 15.0",
  September 2022.

### 9.2 Informative References

- [BIP39] Palatinus, M. and Rusnak, P., "BIP-39: Mnemonic code for generating
  deterministic keys", Bitcoin Improvement Proposal, 2013.
- [YATES] Yates, Frances A., "The Art of Memory", 1966.

> Draft 00 listed RFC 1321 (MD5) as an informative reference. **MD5 is used
> nowhere in this specification or in the reference implementation.** The
> reference is removed.

## 10. Changes From draft-guan-emoji-mnemonic-00

Each item names the draft 00 defect and what replaced it. Full detail, including
every measurement, is in `CHANGELOG.md`.

1. **Entropy arithmetic** (§3.3, §6.1). Draft 00 reported 120 and 132 bits for
   `emoji-1024` and `emoji-2048` at 12 symbols. Measured vocabulary is 645 for
   both, so the true min-entropy is 108 bits. Report replaced with a normative
   achieved-entropy table.
2. **Crack-time table** (§6.1). Draft 00's table implied four different guess
   rates across its four rows. Withdrawn and replaced with values computed from
   the stated rate.
3. **BIP-39 comparison** (§6.2). Draft 00 equated DEME and BIP-39 at 128 and 256
   bits. BIP-39-12 is 128 entropy bits, not 132; DEME `emoji-2048` × 12 is 108.
   Draft 00 overstated DEME by 24 bits and overstated BIP-39 by 4.
4. **Null-byte separator** (§4.2). A measured collision between two distinct
   (salt, seed) pairs. Closed by normative rejection of U+0000 in both fields, with
   two conformance vectors.
5. **`mod` uniformity claim** (§4.3). Draft 00's sentence was false for
   non-power-of-two sets and vacuous for the four defined sets, where `mod` is the
   identity. Replaced with an exact statement plus a power-of-two requirement.
6. **Unenforceable entropy warning** (§7.1). "MUST warn when seed entropy is below
   80 bits" had no observable satisfaction condition. Downgraded to SHOULD on a
   caller-declared estimate.
7. **Illustrative example** (§4.4). Replaced with an executable check value,
   including the full digest and all twelve indices. The double-space separator
   defect in the old example is gone with it.
8. **Name and reference defects.** The reference implementation is named
   `generateEmojiPhrase` in `passgen.js`, not `generate_emoji_phrase()`; the dead
   MD5 reference is removed.
9. **Four tables collapsed to one** (§3.2). Measurement showed `emoji-256`,
   `emoji-512` and `emoji-1024` are exact prefixes of one array, and `emoji-2048`
   is that array doubled. A single table plus a repeat rule replaces four
   independently-specified sets, and a reimplementation can no longer satisfy the
   prose while producing a different `emoji-2048`.
10. **Visual-distinctness requirement withdrawn** (§3.1). It was unsatisfiable by
    any table meeting the single-codepoint requirement, given the available
    inventory. §3.3 and §7.5 state the actual property.
11. **Appendix A inverted** (Appendix A). Draft 00 made the reference
    implementation authoritative for ambiguity, which forecloses conformance
    testing. The vector set is now the normative surface.
12. **No test vectors** (Appendix A). Twenty vectors added, each naming the clause
    it witnesses.

## Appendix A: Conformance Vectors (Normative)

The normative machine-readable surface of this specification is:

- `tests/conformance/deme-symbol-table.json` — the Symbol Table of Section 3.2
- `tests/conformance/deme-conformance-vectors.json` — twenty vectors
- `tools/gen_deme_vectors.py` — the deterministic generator, with `--check`
- `tools/check_conformance.py` — executes the vectors, and verifies the table's
  own digest, lengths, distinct counts and repeat rule
- `tools/crosscheck_reference.cjs` — runs the same vectors through the reference
  implementation, to distinguish "my reimplementation is faithful" from "I wrote
  the same bug twice"

A conforming implementation MUST reproduce every vector whose `expect` is `ok`,
matching the digest count, the digest, every index and every codepoint, and MUST
reject every vector whose `expect` is `error`.

`tools/check_conformance.py` exits 0 only when the table's declared digest matches
its own codepoints. Without that check the digest is decoration: a table could be
edited and every vector regenerated to match it, leaving the spec's stated SHA-256
naming a table the file no longer contains.

**These vectors are the normative test surface. It does not make the reference
implementation authoritative. If a vector's expectation is wrong, the disagreement
is the finding. Regenerating to make a test pass would destroy the instrument.**

Each vector carries a `why` field naming the clause it witnesses. A specification
clause with no vector that can observe it is not tested, it is merely written; the
clauses that could not be witnessed directly are called out in the text where they
occur (§7.1's caller-declared entropy estimate is the example, and it is why that
requirement is a SHOULD).

Vector coverage, by clause:

| Vectors | Witnesses |
|---|---|
| `tier-*-c12` (4) | §3.2 table + §4.2 hash construction + §4.3 extraction, per tier |
| `spec-4.4-example` | §4.4 check value, quoted in the body |
| `count-min-1`, `count-max-64` | §4.1 range and the offset arithmetic at both ends |
| `rehash-*-at-N-1digest` (4), `rehash-*-at-N+1-2digests` (3) | §4.3 rehash boundary, pinned from both sides |
| `salt-empty-vs-nonempty` | §4.1/§4.2 salt is concatenated |
| `reject-nul-in-mergesalt`, `reject-nul-in-seed` | §4.2 normative rejection, both halves |
| `codepoint-astral-and-bmp` | §3.1 single-codepoint symbols (not UTF-16 units) |
| `padding-region-1024` | §3.2 padding rule, index ≥ 645 |
| `doubling-region-2048` | §3.2 repeat rule, index ≥ 1024 |

---

## Author's Address

Guan
Email: guan@retiform.dev
GitHub: https://github.com/retiform-labs

With acknowledgment to Freeman King, who posed the challenge that this
specification answers.
