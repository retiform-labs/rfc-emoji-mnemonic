#!/usr/bin/env python3
"""Generate the normative DEME conformance vector set.

DEME = Deterministic Emoji Mnemonic Encoding (draft-guan-emoji-mnemonic-01).

This script is the ONLY producer of tests/conformance/deme-conformance-vectors.json.
It is deterministic: same input table -> byte-identical output.

    python3 tools/gen_deme_vectors.py            # write the vector file
    python3 tools/gen_deme_vectors.py --check    # recompute, compare, exit 1 on drift

WHAT --check IS FOR
-------------------
The vectors are the normative test surface. They are RE-DERIVED from the symbol
table, never hand-edited, so a drift between a vector and the table is a real
defect and not a typo. --check recomputes everything from the table on disk and
diffs against the committed vector file.

WARNING: do NOT regenerate to make a failing conformance test pass.
If a vector's expectation disagrees with an implementation, the disagreement is
the finding. Regenerating to make a test pass would destroy the instrument.
"""

import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TABLE_PATH = os.path.join(ROOT, "tests", "conformance", "deme-symbol-table.json")
VECTORS_PATH = os.path.join(ROOT, "tests", "conformance", "deme-conformance-vectors.json")

# bits per symbol, per tier identifier. Normative.
TIER_BITS = {"emoji-256": 8, "emoji-512": 9, "emoji-1024": 10, "emoji-2048": 11}
# array length, per tier identifier. NOTE: length is NOT vocabulary.
TIER_LENGTH = {"emoji-256": 256, "emoji-512": 512, "emoji-1024": 1024, "emoji-2048": 2048}

DOMAIN = "\x00"
SUFFIX = "emoji"


def load_table():
    with open(TABLE_PATH, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    cps = [int(x[2:], 16) for x in doc["codepoints"]]
    if len(cps) != 1024:
        raise SystemExit("table must hold exactly 1024 codepoints, got %d" % len(cps))
    return doc, cps


def tier_array(base, set_identifier):
    """Reconstitute a tier's symbol array from the ONE table, by the repeat rule."""
    if set_identifier == "emoji-2048":
        return base + base
    return base[: TIER_LENGTH[set_identifier]]


def sha3_512(text):
    return hashlib.sha3_512(text.encode("utf-8")).hexdigest()


def encode(seed, salt, set_identifier, count):
    """DEME encode. Returns (digests, indices, codepoints, phrase).

    Implements draft-guan-emoji-mnemonic-01 section 4 exactly, including the
    normative rejections for U+0000 in seed or salt.
    """
    if not isinstance(count, int) or count < 1 or count > 64:
        raise ValueError("count must be an integer in 1..64")
    if set_identifier not in TIER_BITS:
        raise ValueError("unknown set_identifier: %r" % (set_identifier,))
    if DOMAIN in seed:
        raise ValueError("seed MUST NOT contain U+0000")
    if DOMAIN in salt:
        raise ValueError("salt MUST NOT contain U+0000")

    bits = TIER_BITS[set_identifier]
    digests = [sha3_512(salt + DOMAIN + seed + DOMAIN + set_identifier + DOMAIN + SUFFIX)]
    iteration = 1
    while len(digests) * 512 < count * bits:
        digests.append(sha3_512(digests[-1] + DOMAIN + str(iteration)))
        iteration += 1

    bit_stream = "".join(bin(int(d, 16))[2:].zfill(512) for d in digests)
    indices = [int(bit_stream[k * bits : (k + 1) * bits], 2) for k in range(count)]

    arr = tier_array(BASE_CODEPOINTS, set_identifier)
    codepoints = [arr[i] for i in indices]
    phrase = " ".join(chr(c) for c in codepoints)
    return digests, indices, codepoints, phrase


def vector(vid, why, clause, seed, salt, set_identifier, count):
    digests, indices, codepoints, phrase = encode(seed, salt, set_identifier, count)
    return {
        "id": vid,
        "why": why,
        "spec_clause": clause,
        "expect": "ok",
        "input": {
            "seed": seed,
            "salt": salt,
            "set_identifier": set_identifier,
            "count": count,
        },
        "expected": {
            "digest_count": len(digests),
            "first_digest": digests[0],
            "indices": indices,
            "codepoints": ["U+%04X" % c for c in codepoints],
            "phrase": phrase,
        },
    }


def reject(vid, why, clause, seed, salt, set_identifier, count):
    return {
        "id": vid,
        "why": why,
        "spec_clause": clause,
        "expect": "error",
        "input": {
            "seed": seed,
            "salt": salt,
            "set_identifier": set_identifier,
            "count": count,
        },
        "expected": {"error_contains": "U+0000"},
    }


def build():
    vectors = []

    # --- Tier coverage: each identifier at the default 12 symbols ------------
    for tier in ("emoji-256", "emoji-512", "emoji-1024", "emoji-2048"):
        vectors.append(vector(
            "tier-%s-c12" % tier,
            "Baseline vector for %s at the default count. Pins the digest, every "
            "index and every codepoint, so any divergence in the hash construction, "
            "the bit-stream assembly or the symbol table surfaces here." % tier,
            "§3.2, §4.2, §4.3",
            "my-secret-master-key", "", tier, 12,
        ))

    # --- Section 4.4 worked example, as a REAL check value ------------------
    # Same inputs as the tier-emoji-2048-c12 vector above; listed separately
    # because the spec text quotes it inline as the normative example.
    vectors.append(vector(
        "spec-4.4-example",
        "The §4.4 worked example as an executable check value. Draft 00 printed "
        "an arbitrary 'illustrative' phrase here, so nothing could be reproduced. "
        "This vector replaces it: seed='my-secret-master-key', set='emoji-2048', "
        "count=12, salt=''.",
        "§4.4",
        "my-secret-master-key", "", "emoji-2048", 12,
    ))

    # --- Count boundaries ---------------------------------------------------
    vectors.append(vector(
        "count-min-1",
        "The minimum count, 1. Section 4.3 reads ONE chunk at bit offset 0; an "
        "implementation that looped [0, count) but seeded the offset wrong would "
        "still pass every count=12 vector. This is the smallest input that can "
        "catch an off-by-one in the offset.",
        "§4.1, §4.3",
        "boundary-min", "", "emoji-1024", 1,
    ))
    vectors.append(vector(
        "count-max-64",
        "The maximum count, 64, at 11 bits/symbol = 704 bits, which exceeds one "
        "512-bit digest and therefore mandates the rehash path. Exercises both the "
        "multi-digest loop and the top of the permitted range in one vector.",
        "§4.1, §4.3",
        "boundary-max", "", "emoji-2048", 64,
    ))

    # --- The rehash boundary: last single-digest count, first two-digest count
    for tier, boundary in (("emoji-256", 64), ("emoji-512", 56),
                           ("emoji-1024", 51), ("emoji-2048", 46)):
        vectors.append(vector(
            "rehash-%s-at-%d-1digest" % (tier, boundary),
            "%s at count=%d needs exactly %d bits and still fits in ONE digest. "
            "This is the last count that must NOT rehash. An implementation that "
            "rehashed one step early produces a different bit stream here."
            % (tier, boundary, boundary * TIER_BITS[tier]),
            "§4.3",
            "rehash-edge", "", tier, boundary,
        ))
        if boundary < 64:
            vectors.append(vector(
                "rehash-%s-at-%d-2digests" % (tier, boundary + 1),
                "%s at count=%d needs %d bits and MUST take one extra digest. Paired "
                "with the previous vector this pins the exact boundary from both "
                "sides: the same seed, one symbol more, and the digest chain grows."
                % (tier, boundary + 1, (boundary + 1) * TIER_BITS[tier]),
                "§4.3",
                "rehash-edge", "", tier, boundary + 1,
            ))

    # --- Salt behaviour -----------------------------------------------------
    vectors.append(vector(
        "salt-empty-vs-nonempty",
        "Same seed and parameters as tier-emoji-1024-c12 but with a non-empty salt. "
        "Witnesses that the salt is actually concatenated into the hash input; an "
        "implementation that dropped the salt would return the same phrase as the "
        "empty-salt vector.",
        "§4.1, §4.2",
        "my-secret-master-key", "pepper", "emoji-1024", 12,
    ))

    # --- U+0000 rejections: the measured collision, closed normatively ------
    vectors.append(reject(
        "reject-nul-in-mergesalt",
        "This is the measured collision from Draft 00 review finding 3. Under a "
        "bare U+0000 separator, salt='a\\x00b',seed='c' produced the SAME hash input "
        "as salt='a',seed='b\\x00c'. Draft 01 closes it normatively: a salt "
        "containing U+0000 MUST be rejected rather than silently concatenated.",
        "§4.2",
        "c", "a\x00b", "emoji-2048", 12,
    ))
    vectors.append(reject(
        "reject-nul-in-seed",
        "The other half of the same collision. Rejecting the salt alone is not "
        "enough: the second colliding pair puts U+0000 in the SEED. Both sides must "
        "reject, or the domain separator remains forgeable.",
        "§4.2",
        "b\x00c", "a", "emoji-2048", 12,
    ))

    # --- Astral / BMP handling ---------------------------------------------
    vectors.append(vector(
        "codepoint-astral-and-bmp",
        "A phrase containing both a BMP symbol (U+2600-27BF range, 3 UTF-8 bytes) "
        "and astral symbols (U+1F300+, 4 UTF-8 bytes). Witnesses that symbols are "
        "single CODEPOINTS and not UTF-16 code units: a JavaScript implementation "
        "that split on code units would double every astral symbol and shift every "
        "later index.",
        "§3.1, §4.3",
        "mix-0", "", "emoji-1024", 12,
    ))

    # --- Padding-region witness (1024 tier index >= 645) -------------------
    vectors.append(vector(
        "padding-region-1024",
        "An emoji-1024 phrase whose indices reach into [645,1023], the padded tail. "
        "Witnesses the normative padding rule A[645:1024] == A[0:379]: index 823 "
        "MUST resolve to the same symbol as index 178. An implementation that "
        "substituted its own padding would diverge only on a vector like this one.",
        "§3.2 (repeat rule)",
        "pad-0", "", "emoji-1024", 12,
    ))

    # --- Doubling witness (2048 tier index >= 1024) ------------------------
    vectors.append(vector(
        "doubling-region-2048",
        "An emoji-2048 phrase whose indices reach past 1024. Witnesses that the "
        "2048 tier is A||A: index 1902 MUST resolve identically to index 878. This "
        "is the only vector class that can observe the doubling rule at all.",
        "§3.2 (repeat rule)",
        "dbl-0", "", "emoji-2048", 12,
    ))

    return vectors


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true",
                    help="recompute and compare against the committed file; exit 1 on drift")
    args = ap.parse_args()

    table_doc, base = load_table()
    globals()["BASE_CODEPOINTS"] = base

    vectors = build()

    doc = {
        "_comment": (
            "NORMATIVE CONFORMANCE VECTORS for draft-guan-emoji-mnemonic-01. "
            "Generated by tools/gen_deme_vectors.py from "
            "tests/conformance/deme-symbol-table.json. Do not hand-edit. "
            "These vectors ARE the normative test surface: they do not make any "
            "implementation authoritative, and a disagreement between a vector and "
            "an implementation is the finding, not a license to regenerate."
        ),
        "spec": "draft-guan-emoji-mnemonic-01",
        "symbol_table_sha256": table_doc["sha256_utf8_concatenation"],
        "vector_count": len(vectors),
        "vectors": vectors,
    }
    rendered = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"

    if args.check:
        if not os.path.exists(VECTORS_PATH):
            print("DRIFT: %s does not exist" % VECTORS_PATH)
            return 1
        with open(VECTORS_PATH, "r", encoding="utf-8") as fh:
            on_disk = fh.read()
        if on_disk == rendered:
            print("OK: %d vectors match the symbol table on disk" % len(vectors))
            return 0
        # Name the first vector that differs, so a failure is actionable.
        try:
            disk_doc = json.loads(on_disk)
        except json.JSONDecodeError as exc:
            print("DRIFT: committed vector file is not valid JSON: %s" % exc)
            return 1
        disk_by_id = {v.get("id"): v for v in disk_doc.get("vectors", [])}
        fresh_by_id = {v["id"]: v for v in vectors}
        for vid in fresh_by_id:
            if vid not in disk_by_id:
                print("DRIFT: vector %r missing from committed file" % vid)
                return 1
            if disk_by_id[vid] != fresh_by_id[vid]:
                print("DRIFT: vector %r does not match the table" % vid)
                # Name the FIRST differing field and element. A message that
                # prints two truncated phrases which look identical is worse
                # than no message: it reads as a pass.
                a = disk_by_id[vid]["expected"]
                b = fresh_by_id[vid]["expected"]
                named = False
                for field in ("digest_count", "first_digest", "indices",
                              "codepoints", "phrase"):
                    va, vb = a.get(field), b.get(field)
                    if va == vb:
                        continue
                    if isinstance(va, list) and isinstance(vb, list):
                        for i, (ea, eb) in enumerate(zip(va, vb)):
                            if ea != eb:
                                print("  field=%s element=[%d] committed=%r recomputed=%r"
                                      % (field, i, ea, eb))
                                named = True
                                break
                        if not named and len(va) != len(vb):
                            print("  field=%s length committed=%d recomputed=%d"
                                  % (field, len(va), len(vb)))
                            named = True
                    elif isinstance(va, str) and isinstance(vb, str):
                        for i, (ca, cb) in enumerate(zip(va, vb)):
                            if ca != cb:
                                print("  field=%s char=[%d] committed=%r recomputed=%r"
                                      % (field, i, ca, cb))
                                named = True
                                break
                        if not named:
                            print("  field=%s committed=%r recomputed=%r"
                                  % (field, va[:80], vb[:80]))
                            named = True
                    else:
                        print("  field=%s committed=%r recomputed=%r" % (field, va, vb))
                        named = True
                    if named:
                        break
                if not named:
                    print("  fields agree; difference is in input or metadata")
                return 1
        for vid in disk_by_id:
            if vid not in fresh_by_id:
                print("DRIFT: vector %r is in the committed file but not derivable" % vid)
                return 1
        print("DRIFT: byte-level difference not attributable to a single vector")
        return 1

    os.makedirs(os.path.dirname(VECTORS_PATH), exist_ok=True)
    with open(VECTORS_PATH, "w", encoding="utf-8") as fh:
        fh.write(rendered)
    print("wrote %s (%d vectors)" % (VECTORS_PATH, len(vectors)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
