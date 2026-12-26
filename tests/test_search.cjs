// Run with node --test tests/test_search.cjs
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const {catalogMatch} = vm.runInNewContext(
  fs.readFileSync("docs/discovery.js", "utf8") + "\n({catalogMatch})"
);

test("Pashto names refer to the whole catalog", () => {
  for (const term of ["Pashto", "Pukhto", "پښتو", "پشتو"]) {
    assert.ok(catalogMatch("FLEURS", term));
    assert.ok(catalogMatch("Whisper", term + " Whisper"));
    assert.ok(!catalogMatch("FLEURS", term + " Whisper"));
  }
});

test("technical aliases preserve distinct letters and match whole abbreviations", () => {
  assert.ok(catalogMatch("asr", "د غږ پېژندنه"));
  assert.ok(catalogMatch("machine translation", "ژباړه"));
  assert.ok(catalogMatch("dictionary", "قاموس"));
  assert.ok(!catalogMatch("prompt", "ژباړه"));
  assert.ok(!catalogMatch("ګل", "گل"));
});
