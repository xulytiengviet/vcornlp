# Evidence and release gates

- Preserve CQN/CVNSS, offsets, raw source labels and source-specific licenses.
- Wire ABI v1: check `python tools/verify_agent_abi.py` on each change.
  Incompatible schema/semantic/version changes require a new major ABI and migration.
- Run unit tests, native parity, and wheel cold install outside the source tree.
  A test skipped for private data, hardware or account access is NO EVIDENCE,
  not PASS. Never change gold labels or merge test records into train.
- Pin external build inputs; verify source checksums; do not publish a binary,
  converter, model or corpus without distribution rights.
- Release notes must report actual denominators and coverage, including failure
  cases. Internal tests do not establish external audit/certification.
- For a defect, record its failing case, constraint, fix, regression test and
  exact test result before claiming resolution.
