# Changelog — rfc-emoji-mnemonic

All notable changes to the DEME specification.

## Draft 01 — 2026-11-25 — Correctness pass

Draft 00 was a sound idea with wrong arithmetic. Draft 01 does not rewrite the
encoding; it corrects every number, closes one measured security defect, replaces
the unverifiable example with an executable check value, and makes the vector set
the normative surface. **No change to the encoding function was made, so every
phrase produced by a conforming implementation of Draft 00 is still produced
identically by Draft 01.**

### The measurement that drives most of this file

Measured directly against `EMOJI_SETS` in `@retiform/passgen` v0.3.5
(`passgen.js` md5 `656538e7105a2b3fff5a64996aedfeb7`):

| Identifier   | Array length | Distinct | Shannon H/sym | Min-entropy/sym |
|--------------|--------------|----------|---------------|-----------------|
| `emoji-256`  | 256          | 256      | 8.000000      | 8.000000        |
| `emoji-512`  | 512          | 512      | 9.000000      | 9.000000        |
| `emoji-1024` | 1024         | **645**  | 9.259766      | 9.000000        |
| `emoji-2048` | 2048         | **645**  | 9.259766      | 9.000000        |

Multiplicity of indices, measured: `emoji-1024` = 266 symbols once and 379
symbols twice; `emoji-2048` = 266 twice and 379 four times.

Reachability check — 200,000 single-symbol draws per tier returned 256 / 512 /
645 / 645 distinct symbols, so there is no dead tail: every index in every tier is
reachable, and the 1024 and 2048 tiers are vocabulary-identical.

### Corrected — entropy arithmetic (§3.3, §6.1)

**Draft 00 claimed 120 bits for `emoji-1024` × 12 and 132 bits for `emoji-2048` × 12.
The measured values are 108 and 108.** The error was reading bits-per-symbol off
the identifier's array length and assuming the symbol table was fully distinct.
It is not: 645 distinct symbols fill 1024 and 2048 slots, so the true per-symbol
min-entropy is 9 bits, not 10 or 11.

The spec now carries a normative achieved-entropy table, and states that entropy
MUST be derived from the measured table rather than from the `bits` metadata
field.

### Withdrawn — the crack-time table (§6.1)

Draft 00's table headed `10^12 guesses/sec` gave crack times implying four
different rates:

| bits | draft 00 said   | rate that row implies |
|------|-----------------|-----------------------|
| 96   | ~1.5 days       | 3.06 × 10^23 /s       |
| 108  | ~1.7 years      | 3.02 × 10^24 /s       |
| 120  | ~6.9 centuries  | 3.05 × 10^25 /s       |
| 132  | ~28,000 cent.   | 3.08 × 10^25 /s       |

**This is stronger than "the base was mislabelled": the table is internally
inconsistent.** Consecutive row ratios are **413.9**, **405.9** and **4058.0**
where each 12-bit step requires exactly **4096**. The first two steps are ~10× too
small and the last is nearly correct, so the rows do not scale with each other
either. Two independent errors, and a repair would have required guessing which
one was intended — so the table is withdrawn and replaced with values computed
from the stated rate.

At the stated 10^12/s, 96 bits is **~1.26 × 10^9 years**, not ~1.5 days.

### Corrected — the BIP-39 comparison (§6.2)

**Draft 00 equated DEME `emoji-2048` with BIP-39 at both 12 and 24 units. Both
halves were wrong, in opposite directions.**

- BIP-39 with 2048 words at 12 words encodes 132 bits, of which **128 are entropy
  and 4 are checksum**. Draft 00 counted the checksum as entropy, overstating
  BIP-39 by 4 bits. (Same at 24 words: 264 encoded, 256 entropy.)
- DEME `emoji-2048` × 12 carries **108** min-entropy bits, not 132.

⇒ **DEME is 20 bits weaker at 12 units and 40 bits weaker at 24 units**, not
equal. §6.2 now says so plainly and states what DEME's actual advantage is
(memorability and cross-language recognizability, not entropy density), plus the
count a 128-bit application should use instead (≥15 at `emoji-2048`).

This supersedes finding #2 in the 2026-11-25 review, whose arithmetic assumed
132 bits of real entropy for DEME, and whose conclusion ("DEME is 4 bits
stronger") is therefore withdrawn in favour of this correction.

### Fixed — the null-byte domain separator collision (§4.2)

`input = salt ‖ "\0" ‖ seed ‖ "\0" ‖ set_identifier ‖ "\0" ‖ "emoji"`. A
separator that can occur inside the fields it separates does not separate them.
Measured live in the reference implementation:

    salt="a\x00b", seed="c"      ->  a\x00b\x00c\x00emoji-2048\x00emoji
    salt="a",      seed="b\x00c" ->  a\x00b\x00c\x00emoji-2048\x00emoji
    identical input (22 chars each) -> identical digest -> identical phrase

Both pairs produce `🏩 🌸 🕖 👅 📒 😻 👑 🐢 😧 🍚 💻 💤`.

**Closed normatively:** `seed` and `salt` MUST NOT contain U+0000, and an
implementation MUST reject rather than concatenate. Two vectors witness both
halves (`reject-nul-in-mergesalt`, `reject-nul-in-seed`) — rejecting only one
leaves the separator forgeable. A length-prefixed construction would also close
it and is noted as a legitimate alternative; it is not adopted because it would
change every published phrase, which is outside this revision's scope.

### Fixed — the `mod` uniformity claim (§4.3)

Draft 00 stated unconditionally that "the `mod` operation ensures uniform
distribution across the symbol set." Measured: `2^bits == array_length` for all
four tiers, so the maximum chunk value is `array_length − 1` and **`mod` is the
identity function in every set this document defines.** The claim was therefore
vacuous where it mattered and false for any non-power-of-two set, where `mod`
introduces modulo bias. Replaced with an exact statement plus a new §3.5
power-of-two requirement.

### Downgraded — the unenforceable entropy warning (§7.1)

Draft 00: "Implementations MUST warn users when seed entropy falls below 80 bits."
**An implementation cannot measure the entropy of an arbitrary string.** The
requirement had no observable satisfaction condition and would have been
implemented as a meaningless length check. Now: SHOULD accept a caller-declared
estimate and SHOULD warn below 80 bits, with the impossibility stated in the text.

### Replaced — the illustrative example (§4.4)

Draft 00's example was labelled "illustrative", carried no check value, and so
could not be reproduced or contradicted. It also contained a **double space**
between its tenth and eleventh symbols in a one-space-separated format.

Replaced with a full check value — digest, all twelve indices, all twelve
codepoints and the phrase — for `seed="my-secret-master-key"`,
`set="emoji-2048"`, `count=12`, `salt=""`:

    sha3-512 = 6e0189be…ec53e6
    indices  = 880, 98, 892, 1956, 923, 553, 846, 313, 723, 698, 1598, 604
    phrase   = 👬 🎤 👸 💠 💗 🙍 👊 💺 🎄 🍪 ♌ 🏤

Verified against the reference implementation and independently re-derived from
the symbol table; both agree.

### Structural — four tables collapsed into one (§3.2)

Measured, elementwise:

- `emoji-256 === A[0:256]` — true
- `emoji-512 === A[0:512]` — true
- `emoji-1024[645:1024] === A[0:379]` — true; all 379 duplicated symbols sit at
  exactly `offset + 645`
- `emoji-2048 === [...A, ...A]` — true (the implementation's `remaining` slice is
  empty, so the "pad with a second inventory" reading of the source is wrong: it
  is simply `pool ‖ pool`)

Draft 00 specified four independent sets, so a reimplementation could satisfy
every sentence of the prose while producing a different `emoji-2048` — for example
by padding with a fresh inventory instead of repeating. Draft 01 defines **one**
normative table plus a repeat rule, with the table's SHA-256 stated in the spec.
A reimplementation can no longer diverge silently, and the vectors make any
divergence observable.

### Withdrawn — the visual-distinctness requirement (§3.1)

Draft 00 required symbols to "be visually distinct from other symbols in the same
set." Unsatisfiable: the table repeats symbols because there is no larger
qualifying single-codepoint inventory. Withdrawn as a normative requirement;
§3.3 states the actual property (vocabulary vs array length) and §7.5 tells a
verifier to compare codepoints, never visual distinctness.

### Fixed — two name and reference defects

- README named the function `generate_emoji_phrase()` in `@retiform/passgen`. The
  shipped function is **`generateEmojiPhrase(master, symbolCount, setIdentifier,
  salt)`** — camelCase, four positional parameters, in `passgen.js`.
- Draft 00's informative references listed **RFC 1321 (MD5)**, which is used
  nowhere in the spec or the implementation. Removed.

### Added — the normative conformance vector set (Appendix A)

Draft 00 had no vectors at all, so its central claim — determinism (§5) — was
unverifiable from the document.

- `tests/conformance/deme-symbol-table.json` — the 1024-codepoint normative table
- `tests/conformance/deme-conformance-vectors.json` — **20 vectors**, each with a
  `why` field naming the clause it witnesses
- `tools/gen_deme_vectors.py` — deterministic generator with a `--check` drift mode

Coverage: all four tiers at count 12; the §4.4 example; count 1 and count 64; the
last single-digest and first two-digest counts for every tier (8 vectors pinning
the rehash boundary from both sides); empty vs non-empty salt; both U+0000
rejections; an astral+BMP mixed phrase (so a UTF-16-code-unit implementation
diverges); a padding-region index at the 1024 tier; a doubling-region index at the
2048 tier.

Falsified: the `--check` mode was proven to exit 1 on a single mutated codepoint,
naming the exact field and element, then return to exit 0 with the file restored
byte-identically.

**Appendix A's spec-inverting sentence is struck.** Draft 00 said "The reference
implementation MUST be considered authoritative for any ambiguity in this
specification." A normative document that defers to its own implementation is not
the standard, and it forecloses conformance testing entirely. Replaced with the
Affect line: the vectors are normative; if a vector's expectation is wrong, the
disagreement is the finding; regenerating to make a test pass would destroy the
instrument.

### Naming decision — tier identifiers retained

The four identifiers are kept as-is rather than renamed to describe vocabulary
(e.g. a single `emoji-645`). They are already carried on the wire by a published
implementation (`@retiform/passgen` v0.3.5, where `emoji-1024` is the default), so
renaming is a breaking change to a live consumer surface, not a documentation
edit. The cost of retention is paid explicitly: §3.3's achieved-entropy table and
a paragraph stating that the identifier's number is an array length.

### Known defects carried forward — NOT fixed in this revision

Recorded rather than patched, because `@retiform/passgen` is published at v0.3.5
and any code change there is a release, which is outside this revision's scope.

1. **`estimateEmojiPhraseEntropy(count, setIdentifier)` returns `count × set.bits`**
   — it reads the metadata field, so it overstates `emoji-1024` and `emoji-2048`
   by 1 and 2 bits per symbol respectively. Under the new §3.3 this function's
   output is non-conforming. A future release should derive from
   `new Set(symbols).size`.
2. **The reference implementation does not reject U+0000 in seed or salt.** It
   accepts both and produces the colliding phrase shown above. Under the new §4.2
   this is a conformance failure.
3. **The implementation's `mod` is dead code** (`2^bits == size` for all tiers).
   Correct today, and silently non-conforming the moment a non-power-of-two set is
   added without switching to rejection sampling.
4. **`emoji-2048`'s source construction reads as `[...pool, ...remaining, ...pool]`**
   where `remaining` is empty. The behaviour is correct; the expression invites a
   reader to conclude the array has three parts when it has two.
5. **The CLI entropy readout** (`console.log` in `main`) uses `set.bits` and
   reports `~${entropy} bits`, so it inherits defect 1. Measured live:
   `passgen.js --emoji-phrase --symbol-count 12 -m test --entropy` prints
   `# Symbols: 12 | Entropy: ~120 bits` — overstating by 12 bits, and it does not
   reflect a non-default set even when one is requested.
6. **The `--list-emoji-set` help text documents an invocation in which every token
   is wrong.** Line 791 prints `passgen.js emoji-phrase --set=<set> --count=<n>`,
   and measured against the real parser: the subcommand is `--emoji-phrase` (not a
   bare `emoji-phrase`), there is **no `--set` flag**, there is **no `--count`
   flag** (it is `--symbol-count`), and **`=` syntax is unsupported entirely**
   (`-m=test` also errors). Running the documented line verbatim returns
   `Unknown option: emoji-phrase`, rc=1. The only working form is space-separated:
   `passgen.js --emoji-phrase --symbol-count 12 -m <master>`.
