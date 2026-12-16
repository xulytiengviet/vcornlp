# VCorNLP schema v1
SQLite row IDs are not portable identifiers. Use SHA-256 stable keys composed from
canonical JSON arrays of source/revision/document/sentence or exact form and
task/scheme/value. Token IDs are (sentence stable ID, zero-based position); unit IDs
add unit position. Never change a source ID/version in place. Changed input under
the same ID is an error; a new source/version needs a new ID and migration plan.
The converter hash is fixed by the database header. Incompatible versions require
rebuild/migration, not overwriting cached forms.

- source: reviewed version, original attribution and rights evidence.
- document: source-specific grouping and immutable split. If UD upstream has no
  document IDs, fall back to one pseudo-document per sentence and flag this in metadata.
- sentence: original text or explicitly reconstructed text, hashes, source row fingerprint.
- form: original CQN, NFC, CVNSS, canonical decode and ambiguity candidate graph.
- token: surface word occurrence, upstream ID, exact codepoint offsets or NULL,
  original CoNLL-U fields including lemma, head, dependencies.
- unit: whitespace-delimited subunit of token, B-W/I-W, relative codepoint span.
  Units include punctuation/numbers and are not claimed to be Vietnamese syllables.
- annotation_run: source, version, origin gold/converted-manual/pseudo/synthetic.
- label: task, namespace and value with portable key (labels are never converted
  via CVNSS because they are structural identifiers).
- annotation: links token occurrences to labels and run. Missing tag = no row,
  explicit outside O differs from missing. Do not conflate UPOS with XPOS/VLSP,
  PAP-specific entity tags, or different BIO conventions.
- split_conflicts: exact conservative NFC/casefold/no-whitespace fingerprint in
  CQN or CVNSS identifies cross-split duplicates. Raw source splits are kept;
  export excludes every conflicting sentence and within-split duplicate.
  Near duplicate, same-document unknown and semantic overlaps need further checks.
- sentence metadata records BIO issues; source tags are kept but flagged rows
  are excluded from LLS exports. Teacher adds its own versioned pseudo layer,
  skips nonaligned tokens/invalid BIO, does not overwrite gold labels.

Schema uses Unicode codepoints not UTF-8 byte positions or JS UTF-16. SQL indexes
support form lookups, token label lookups, corpus stats and export. C/C++/JS/Rust
consumers can read schema with SQLite; Python SDK is implemented and tested.
Native ABI/WASM/npm, Base27 symbol table and trit packing are future versioned adapters,
not present in v0.1. Corpus-derived ID hashes are NOT Base27 encodings.
