"use strict";
// JSON Lines bridge: one process, one request/response per line.
const path = require("node:path");
const fs = require("node:fs");
const crypto = require("node:crypto");
const readline = require("node:readline");
const filename = process.argv[2];
if (!filename) throw new Error("Usage: node bridge.cjs /path/to/converter.js");
const source = fs.readFileSync(filename);
const c = require(path.resolve(filename));
if (c.VERSION !== "5.0.0-audit-safe" || !c.selfTest().ok) {
  throw new Error("Expected a passing CVNSS4.0 audit-safe 5.0.0 converter");
}
const sha256 = crypto.createHash("sha256").update(source).digest("hex");
function convert(vi) {
  if (typeof vi !== "string") throw new Error("Expected string");
  const cvnss = c.fromCqn(vi).cvss;
  const canonical = c.fromCvss(cvnss).cqn;
  // A foreign word can also look like a CVNSS syllable: never trust canonical decoding.
  const candidates = cvnss.split(/\s+/u).filter(Boolean).map(word => {
    return {code: word, ...c.inspectWord(word, "cvss")};
  });
  return {vi, cvnss, canonical, reversible_canonical: canonical === vi, candidates};
}
const rl = readline.createInterface({input: process.stdin, crlfDelay: Infinity});
rl.on("line", line => {
  try {
    const request = JSON.parse(line);
    if (request.op === "audit") {
      console.log(JSON.stringify({sha256, audit: c.audit(), self_test: c.selfTest()}));
    } else {
      if (!Array.isArray(request.tokens)) throw new Error("tokens must be an array");
      console.log(JSON.stringify({tokens: request.tokens.map(convert)}));
    }
  } catch (error) {
    console.log(JSON.stringify({error: String(error.message || error)}));
  }
});
