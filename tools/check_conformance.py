#!/usr/bin/env python3
"""Run the DEME conformance vector set against this repository's Python encoder.

    python3 tools/check_conformance.py

Exits 0 when every vector passes, 1 otherwise. The encoder used here is the one
in gen_deme_vectors.py, i.e. an IN-PROCESS reimplementation of the spec text --
which is exactly what a conformance run should be testing. It is NOT the
reference implementation (passgen.js); agreement between the two is checked
separately and is recorded in CHANGELOG.md.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import gen_deme_vectors as g  # noqa: E402


def table_integrity(table_doc, base):
    """Verify the table's own declared digest against its codepoints.

    Without this the digest field is decoration: a table could be edited and
    every vector regenerated to match it, and the spec's stated sha256 would
    still name the OLD table while the file carried a new one. That is the
    failure mode the digest exists to prevent, so it must be checked here and
    not left to a reader.
    """
    import hashlib
    problems = []
    if len(base) != table_doc["array_length"]:
        problems.append("array_length says %d, codepoints list holds %d"
                        % (table_doc["array_length"], len(base)))
    if len(set(base)) != table_doc["distinct_symbols"]:
        problems.append("distinct_symbols says %d, measured %d"
                        % (table_doc["distinct_symbols"], len(set(base))))
    concat = "".join(chr(c) for c in base)
    measured = hashlib.sha256(concat.encode("utf-8")).hexdigest()
    if measured != table_doc["sha256_utf8_concatenation"]:
        problems.append("sha256_utf8_concatenation says %s, measured %s"
                        % (table_doc["sha256_utf8_concatenation"], measured))
    # the repeat rule itself
    rr = table_doc["repeat_rule"]
    if rr["padding_rule"] and base[645:1024] != base[:379]:
        problems.append("padding rule violated: A[645:1024] != A[0:379]")
    for tier, spec in rr["tiers"].items():
        arr = g.tier_array(base, tier)
        if len(arr) != spec["length"]:
            problems.append("%s length %d != declared %d"
                            % (tier, len(arr), spec["length"]))
        if len(set(arr)) != spec["distinct"]:
            problems.append("%s distinct %d != declared %d"
                            % (tier, len(set(arr)), spec["distinct"]))
    return problems


def main():
    table_doc, base = g.load_table()
    g.BASE_CODEPOINTS = base
    with open(g.VECTORS_PATH, "r", encoding="utf-8") as fh:
        doc = json.load(fh)

    integrity = table_integrity(table_doc, base)
    if integrity:
        print("TABLE INTEGRITY FAILED:")
        for why in integrity:
            print("  %s" % why)
        return 1
    print("table integrity OK (sha256, lengths, distinct counts, repeat rule)")

    passes = 0
    failures = []

    for v in doc["vectors"]:
        vid = v["id"]
        inp = v["input"]
        try:
            digests, indices, codepoints, phrase = g.encode(
                inp["seed"], inp["salt"], inp["set_identifier"], inp["count"])
            raised = None
        except ValueError as exc:
            digests = indices = codepoints = phrase = None
            raised = str(exc)

        if v["expect"] == "error":
            want = v["expected"]["error_contains"]
            if raised is None:
                failures.append((vid, "expected an error containing %r, got a phrase" % want))
            elif want not in raised:
                failures.append((vid, "error %r does not contain %r" % (raised, want)))
            else:
                passes += 1
            continue

        if raised is not None:
            failures.append((vid, "unexpected error: %s" % raised))
            continue

        exp = v["expected"]
        problems = []
        if len(digests) != exp["digest_count"]:
            problems.append("digest_count %d != %d" % (len(digests), exp["digest_count"]))
        if digests[0] != exp["first_digest"]:
            problems.append("first_digest mismatch")
        if indices != exp["indices"]:
            problems.append("indices mismatch")
        got_cp = ["U+%04X" % c for c in codepoints]
        if got_cp != exp["codepoints"]:
            problems.append("codepoints mismatch")
        if phrase != exp["phrase"]:
            problems.append("phrase mismatch")

        if problems:
            failures.append((vid, "; ".join(problems)))
        else:
            passes += 1

    total = len(doc["vectors"])
    print("%d/%d vectors pass" % (passes, total))
    if failures:
        print("\nFAILURES:")
        for vid, why in failures:
            print("  %-32s %s" % (vid, why))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
