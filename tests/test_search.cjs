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

test("Urdu queries and interface translations", () => {
  assert.ok(catalogMatch("asr", "آواز کی شناخت"));
  assert.ok(catalogMatch("dictionary", "پشتو لغت"));
  assert.ok(catalogMatch("dataset", "ڈیٹا سیٹ"));
  const urdu = vm.runInNewContext(fs.readFileSync("docs/urdu.js", "utf8") + "\n urdu");
  const script = fs.readFileSync("docs/hub.js", "utf8");
  for (const [,key] of script.matchAll(/(?:\bt\(|:\[)"([^"]+)"/g)) assert.ok(urdu[key], key);
});

test("technical aliases preserve distinct letters and match whole abbreviations", () => {
  assert.ok(catalogMatch("asr", "د غږ پېژندنه"));
  assert.ok(catalogMatch("machine translation", "ژباړه"));
  assert.ok(catalogMatch("dictionary", "قاموس"));
  assert.ok(!catalogMatch("prompt", "ژباړه"));
  assert.ok(!catalogMatch("ګل", "گل"));
});

test("dates keep missing records last and separate edits from publication", () => {
  const {compareDates,searchableMetadata} = vm.runInNewContext(
    fs.readFileSync("docs/discovery.js","utf8")+"\n({compareDates,searchableMetadata})"
  );
  const rows = [{metadata:{updated:"2026-01-01"}},{metadata:{created:"2024-05-01"}},
    {metadata:{published:"2001",updated:"2025-03-01"}}];
  assert.deepEqual(rows.slice().sort((a,b)=>compareDates(a,b,true)),[rows[1],rows[2],rows[0]]);
  assert.deepEqual(rows.slice().sort((a,b)=>compareDates(a,b,false)),[rows[2],rows[1],rows[0]]);
  assert.ok(catalogMatch(searchableMetadata({authors:["Noorullah Zamindar"],activities:["fill-mask"],
    formats:["parquet"]}),"Zamindar fill mask parquet"));
});
