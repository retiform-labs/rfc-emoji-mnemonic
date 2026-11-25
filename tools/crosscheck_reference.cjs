#!/usr/bin/env node
/**
 * Cross-check the DEME conformance vectors against the REFERENCE IMPLEMENTATION.
 *
 *     PASSGEN_PATH=/path/to/passgen.js node tools/crosscheck_reference.cjs
 *
 * Why this exists: tools/check_conformance.py tests an in-process Python
 * reimplementation of the spec text, so it cannot catch a case where the Python
 * and the spec agree but BOTH disagree with the shipped implementation. Neither
 * can it catch the reverse. This script runs the same vectors through passgen.js
 * and reports any divergence, which is the only way to tell "my reimplementation
 * is faithful" from "I wrote the same bug twice".
 *
 * It is deliberately NOT part of the default check: passgen.js is a separate
 * package (published at v0.3.5) and is not vendored here. Run it when you have
 * the source to hand; record the result in CHANGELOG.md.
 *
 * Exit 0 = every 'ok' vector reproduces. Exit 1 = divergence found.
 */
'use strict';

const fs = require('fs');
const path = require('path');

const passgenPath = process.env.PASSGEN_PATH;
if (!passgenPath) {
  console.error('PASSGEN_PATH is not set. Example:');
  console.error('  PASSGEN_PATH=/home/guan/src/passgen/passgen.js node tools/crosscheck_reference.cjs');
  process.exit(2);
}
const p = require(path.resolve(passgenPath));
if (typeof p.generateEmojiPhrase !== 'function') {
  console.error('passgen.js loaded but generateEmojiPhrase is not exported');
  process.exit(2);
}

const vectorsPath = path.join(__dirname, '..', 'tests', 'conformance', 'deme-conformance-vectors.json');
const doc = JSON.parse(fs.readFileSync(vectorsPath, 'utf8'));

const toCp = (s) => 'U+' + s.codePointAt(0).toString(16).toUpperCase().padStart(4, '0');

let ok = 0;
const bad = [];
const skipped = [];

for (const v of doc.vectors) {
  const { seed, salt, set_identifier, count } = v.input;

  if (v.expect === 'error') {
    // The spec requires rejection; the reference implementation of Draft 00
    // predates that requirement. Record what it actually does rather than
    // counting it as a pass or a failure of the vector set.
    let accepted = null;
    try {
      accepted = p.generateEmojiPhrase(seed, count, set_identifier, salt);
    } catch (e) {
      accepted = null;
    }
    skipped.push({ id: v.id, note: accepted === null ? 'rejects (conforms)' : 'ACCEPTS (known defect)' });
    continue;
  }

  let phrase;
  try {
    phrase = p.generateEmojiPhrase(seed, count, set_identifier, salt);
  } catch (e) {
    bad.push({ id: v.id, why: 'threw: ' + e.message });
    continue;
  }

  const got = phrase.split(' ').map(toCp);
  const want = v.expected.codepoints;
  if (JSON.stringify(got) === JSON.stringify(want) && phrase === v.expected.phrase) {
    ok += 1;
  } else {
    const firstDiff = got.findIndex((c, i) => c !== want[i]);
    bad.push({
      id: v.id,
      why: 'codepoint [' + firstDiff + '] got ' + got[firstDiff] + ' want ' + want[firstDiff],
    });
  }
}

console.log('%d/%d ok vectors reproduce against the reference implementation',
  ok, doc.vectors.filter((v) => v.expect === 'ok').length);

if (skipped.length) {
  console.log('\nREJECTION vectors (not a pass/fail against a Draft-00 implementation):');
  for (const s of skipped) console.log('  %s: %s', s.id, s.note);
}

if (bad.length) {
  console.log('\nDIVERGENCE:');
  for (const b of bad) console.log('  %s: %s', b.id, b.why);
  process.exit(1);
}
process.exit(0);
