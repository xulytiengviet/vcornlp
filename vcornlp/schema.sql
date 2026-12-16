PRAGMA foreign_keys=ON;
PRAGMA user_version=1;
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE source(
 id TEXT PRIMARY KEY, version TEXT NOT NULL, url TEXT NOT NULL, attribution TEXT NOT NULL,
 license TEXT NOT NULL, rights_evidence TEXT NOT NULL, approval TEXT NOT NULL CHECK(approval IN ('approved-local','approved-redistribution')),
 UNIQUE(id,version)
) WITHOUT ROWID;
CREATE TABLE document(
 id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES source(id), external_id TEXT NOT NULL,
 split TEXT NOT NULL CHECK(split IN ('train','dev','test','unsplit')),
 url TEXT NOT NULL, attribution TEXT NOT NULL, license TEXT NOT NULL, rights_evidence TEXT NOT NULL,
 metadata TEXT NOT NULL, UNIQUE(source_id,external_id)
) WITHOUT ROWID;
CREATE TABLE sentence(
 id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES document(id),
 external_id TEXT NOT NULL, text_cqn TEXT NOT NULL, text_cvnss TEXT NOT NULL,
 text_origin TEXT NOT NULL, cqn_hash TEXT NOT NULL, cvnss_hash TEXT NOT NULL,
 payload_hash TEXT NOT NULL, metadata TEXT NOT NULL, token_count INTEGER NOT NULL,
 unit_count INTEGER NOT NULL, boundary_kind TEXT NOT NULL CHECK(boundary_kind IN ('gold','converted-manual','pseudo','synthetic','unknown')),
 UNIQUE(document_id,external_id)
) WITHOUT ROWID;
CREATE INDEX sentence_cqn_hash ON sentence(cqn_hash);
CREATE INDEX sentence_cvnss_hash ON sentence(cvnss_hash);
CREATE INDEX sentence_doc ON sentence(document_id);
CREATE INDEX document_split ON document(split,source_id);
CREATE TABLE form(
 id INTEGER PRIMARY KEY, stable_key TEXT UNIQUE NOT NULL, cqn TEXT NOT NULL UNIQUE,
 nfc TEXT NOT NULL, cvnss TEXT NOT NULL, canonical_cqn TEXT NOT NULL,
 canonical_match INTEGER NOT NULL CHECK(canonical_match IN (0,1)),
 ambiguous INTEGER NOT NULL CHECK(ambiguous IN (0,1)), candidates_json TEXT NOT NULL
);
CREATE INDEX form_cvnss ON form(cvnss);
CREATE TABLE token(
 id INTEGER PRIMARY KEY, sentence_id TEXT NOT NULL REFERENCES sentence(id) ON DELETE CASCADE,
 position INTEGER NOT NULL CHECK(position>=0), upstream_id TEXT NOT NULL,
 form_id INTEGER NOT NULL REFERENCES form(id), start_cp INTEGER, end_cp INTEGER,
 metadata TEXT NOT NULL,
 CHECK((start_cp IS NULL AND end_cp IS NULL) OR (start_cp>=0 AND end_cp>=start_cp)),
 UNIQUE(sentence_id,position), UNIQUE(sentence_id,upstream_id)
);
CREATE INDEX token_form ON token(form_id);
CREATE TABLE unit(
 token_id INTEGER NOT NULL REFERENCES token(id) ON DELETE CASCADE, position INTEGER NOT NULL CHECK(position>=0),
 form_id INTEGER NOT NULL REFERENCES form(id), start_in_token INTEGER NOT NULL, end_in_token INTEGER NOT NULL,
 ws TEXT NOT NULL CHECK(ws IN ('B-W','I-W')), PRIMARY KEY(token_id,position)
) WITHOUT ROWID;
CREATE INDEX unit_form ON unit(form_id);
CREATE TABLE annotation_run(
 id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES source(id), producer TEXT NOT NULL,
 version TEXT NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('gold','converted-manual','pseudo','synthetic')),
 description TEXT NOT NULL
) WITHOUT ROWID;
CREATE TABLE label(
 id INTEGER PRIMARY KEY, stable_key TEXT NOT NULL UNIQUE, task TEXT NOT NULL,
 scheme TEXT NOT NULL, value TEXT NOT NULL, UNIQUE(task,scheme,value)
);
CREATE TABLE annotation(
 token_id INTEGER NOT NULL REFERENCES token(id) ON DELETE CASCADE, run_id TEXT NOT NULL REFERENCES annotation_run(id),
 label_id INTEGER NOT NULL REFERENCES label(id), PRIMARY KEY(token_id,run_id,label_id)
) WITHOUT ROWID;
CREATE INDEX annotation_label ON annotation(label_id,token_id);
CREATE VIEW token_labels AS SELECT t.sentence_id,t.position,l.task,l.scheme,l.value,l.stable_key,r.id AS run_id,r.kind,r.producer,r.version
 FROM annotation a JOIN token t ON t.id=a.token_id JOIN label l ON l.id=a.label_id JOIN annotation_run r ON a.run_id=r.id;
CREATE VIEW split_conflicts AS
 SELECT 'CQN' AS view,cqn_hash AS digest,count(DISTINCT d.split) AS split_count FROM sentence s JOIN document d ON s.document_id=d.id WHERE d.split!='unsplit' GROUP BY cqn_hash HAVING count(DISTINCT d.split)>1
 UNION ALL SELECT 'CVNSS',cvnss_hash,count(DISTINCT d.split) FROM sentence s JOIN document d ON s.document_id=d.id WHERE d.split!='unsplit' GROUP BY cvnss_hash HAVING count(DISTINCT d.split)>1;
