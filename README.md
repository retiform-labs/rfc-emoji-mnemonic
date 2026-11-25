# Deterministic Emoji Mnemonic Encoding

> A living specification for generating memorable, entropy-preserving emoji phrases from cryptographic seeds.

## Status

**Current Phase:** Draft 01 — Correctness Pass

This document follows RFC-style conventions (section numbering, MUST/SHOULD/MAY terminology, security considerations) but is **self-published as a living specification**. An IETF Independent Submission may follow if community traction warrants institutional permanence.

## Quick Links

- [Draft 01 Specification](docs/draft-guan-emoji-mnemonic-01.md) (current)
- [Draft 00 Specification](docs/draft-guan-emoji-mnemonic-00.md) (superseded — see §6 of Draft 01 for the entropy corrections)
- [Conformance Vectors](tests/conformance/) — the normative test surface
- [Reference Implementation](https://github.com/retiform-labs/passgen) — `generateEmojiPhrase(master, symbolCount, setIdentifier, salt)` in `@retiform/passgen`

## Authorship

- **Primary Author:** Guan — architecture, bit-precise encoding, symbol set design, entropy calculations
- **Acknowledged Catalyst:** Freeman King — posed the challenge that exposed index-halving entropy loss, validated novel approach

## Symbol Sets

**The number in a set identifier is its ARRAY LENGTH, not its vocabulary.** Entropy is
derived from the measured distinct-symbol count, never from the identifier.

| Set Name | Array Length | Distinct Symbols | Bits/Symbol | 12-Symbol Shannon | 12-Symbol **Min-Entropy** |
|----------|--------------|------------------|-------------|-------------------|---------------------------|
| Emoji-256 | 256 | 256 | 8.0 | 96 bits | **96 bits** |
| Emoji-512 | 512 | 512 | 9.0 | 108 bits | **108 bits** |
| Emoji-1024 | 1024 | **645** | 10.0 | 111.1 bits | **108 bits** |
| Emoji-2048 | 2048 | **645** | 11.0 | 111.1 bits | **108 bits** |

`emoji-1024` and `emoji-2048` share the same 645 distinct symbols, so they carry the
same vocabulary and the same strength — the 2048 tier buys 11-bit indexing, not
entropy. `emoji-256` and `emoji-512` are exact prefixes of the 1024 table, and
`emoji-2048` is that table doubled. See Draft 01 §3.2 and §3.3.

## Design Principles

1. **No entropy loss** — bit-precise indexing via modular arithmetic, not rounded/ halved indices
2. **Deterministic** — same master + same parameters → same phrase, every time, on every device
3. **Single-codepoint symbols** — curated sets exclude ZWJ sequences, skin-tone variants, and flags. Symbols are distinct *within the tiers that have enough inventory*; above 512 slots the table necessarily repeats (Draft 01 §3.3)
4. **Narrative-friendly** — category-organized symbols for memory palace construction
5. **Honest entropy** — every figure derived from the measured symbol table, never from a tier's name. Draft 00's 120/132-bit figures were wrong by 12 and 24 bits and are corrected in Draft 01 §6

## Contributing

This is a living specification. Issues and PRs welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

MIT — see [LICENSE](LICENSE)

## Sponsors

If rfc-emoji-mnemonic is useful to you, consider supporting its continued development:

- **[GitHub Sponsors](https://github.com/sponsors/guan-tends)**
- **Bitcoin:** `bc1q0gd3mwjg3zy9sghv22kmpg823vss4c0zzdzg24`
- **Solana:** `Eu8wQcW68TKMs1a6eqzZu8znzU52QLqQugAMG8uCD6y6`
- **Ethereum / EVM:** `0x2733ff7c865C56d565a99BE1DC11B81cc76850A5`
- **XRP Ledger:** `r4X6e7McAQj7e8vBCeued1RYu4mCJrREDG`

---

Crafted with ❤️ by [Retiform Labs](https://retiform.dev)
