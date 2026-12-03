# Batch 53.1 — Windows benchmark record portability repair

Date: **2026-12-03, Asia/Karachi**. Baseline:
[`0181dbeba79f210b19c3d8fb6c04dbc9e4493751`](https://github.com/mtalhak003/FIRMAVEX/commit/0181dbeba79f210b19c3d8fb6c04dbc9e4493751).
Tracking and post-publication evidence: [Issue #16](https://github.com/mtalhak003/FIRMAVEX/issues/16).
The approved development worktree was clean at that exact local/remote revision.
No branch switch, history rewrite, main merge or PR #15 merge is involved.

## Original native failure evidence

[Product run 46950058111](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46950058111)
was eventually created for the Batch 53 tip. The earlier bounded observation of
zero registered runs was temporary visibility evidence, not proof that dispatch
or the workflow trigger was defective. Completed job metadata shows **5/7
successful jobs**: both Ubuntu/macOS matrix pairs and real Ubuntu passed;
both Windows jobs failed before later packaging/desktop checks.

Original check annotations were independently retrieved for Windows Python 3.11
([143708457524](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46950058111/job/143708457524))
and 3.12
([143708457000](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46950058111/job/143708457000)).
Each independently records the same six failing cases. Full job-log/diagnostic
archive retrieval initially returned HTTP 403; annotations are original CI
evidence, not a reconstructed transcript. The supplied 3.11 total was **6 failed,
1,482 passed, 17 skipped**; do not infer the 3.12 totals from it.

| Cases | Original observed failure | Supported cause and repair |
|---|---|---|
| Protocol alias, boolean version and boolean zero | `Unsafe benchmark entry` before schema assertion | Re-query actual path metadata instead of cached Windows link count; retain the single-link rule. |
| Byte/trace bound | Unsafe-entry error before byte limit | Same metadata defect. Preserve the original byte-limit assertion and actual limits. |
| Unsealed and interrupted collectors | `Use an ordinary Linux path` replaces injected outcome | Separate read-only native path validation from execution paths; preserve exact exception identity. |
| Published excerpt checksum | `37249047…beefe9b` instead of `aaa3046f…be69d04` | Exact LF-to-CRLF checkout conversion reproduced the hash. Protect original LF bytes, never normalize evidence in the reader. |

The [Python `DirEntry.stat()` contract](https://docs.python.org/3.11/library/os.html#os.DirEntry.stat)
documents zero `st_ino`, `st_dev` and `st_nlink` on Windows; `os.stat()` provides
those fields. A controlled Linux metadata fixture reproduced unsafe-entry failure
with cached zero links and a genuine single-link file. New tests reject real
hard links even when cached metadata claims one link. Original annotations do
not independently dump the runner's cached stat structure.

The original protocol SHA-256 is
`aaa3046f38880466d513615f47100deb6f60a41f14a9d8181f8c2f639be69d04`.
Both native Windows annotations show
`372490471b4c89698676ec067a1f58d7e0d8720a12567e3871558593ebeefe9b`.
That equals the original bytes with LF changed to CRLF. An isolated Git fixture
with `core.autocrlf=true`/`core.eol=crlf` reproduced it. Original runner configuration
was not independently dumped; the observed byte transform and reproducible
checkout establish the evidence for this repair.

## Scoped implementation

- Scanning uses fresh `Path.lstat()` metadata. Files must still have exactly one
  hard link; symlinks, reparse points, special entries, byte/count overflow,
  unexpected names and malformed schemas remain errors.
- Only demo/benchmark verification and `collect_cases()` use the new read-only
  adapter. Windows accepts ordinary absolute drive paths and rejects UNC/device,
  drive-relative/ADS, traversal, short aliases, trailing-dot/space aliases and
  reserved names before filesystem checks. Shared parent/link checks and
  source/protected-location refusals remain. Relative Windows paths and `~`
  expansion are intentionally unsupported.
- Execution `_root()`, demo `run()`/preflight, benchmark `run()`/settings and the
  fixed protocol are structurally unchanged. Windows benchmark execution remains
  rejected before output or tool access. Reading saved records admits no runtime.
- Narrow `.gitattributes` rules preserve the four published records and
  `SHA256SUMS`: all five files match baseline Git blobs byte for byte. An
  unprotected text control proves the isolated checkout actually converts CRLF.
  No measured value, digest, timestamp or original archive was rewritten or rerun.
- Source distribution and explicit offline staging retain `.gitattributes`;
  exact metadata-copy and existing package/security assertions remain. No new
  runtime dependencies were added.
- Review found an inherited nested protected-name gap. Relative archive names
  now reject consecutive protected components before metadata/descendant access.
  Tests use strings only: no protected directory is created or inspected.

## Actual local validation

Host: Linux x86_64, Python 3.12.14, existing trusted tools. The complete suite used
offscreen Qt, both required-runtime flags, existing tool/library paths and
`PYTHONDONTWRITEBYTECODE=1`. Commands use the existing Python environment:

```sh
python -B -m pytest -q -ra -p no:cacheprovider \
  tests/product/test_benchmarking.py tests/product/test_benchmark_records.py \
  tests/product/test_benchmark_scan.py tests/product/test_benchmark_checkout.py \
  tests/product/test_demo_archive_paths.py tests/product/test_demo_timing.py \
  tests/product/test_offline_demo.py tests/product/test_build_inputs.py \
  tests/product/test_packaging.py

QT_QPA_PLATFORM=offscreen FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 \
  python -B -m pytest -q -ra -p no:cacheprovider \
    tests/product tests/backends tests/desktop
```

Initial focused: **263 passed, 5.99 s**. First full selection: **1 failed, 3,803
passed, 22 skipped, 234.59 s**; a stale four-file staging assertion was updated
to require all five metadata files, retaining its safety checks. Protected-name
regressions were added. Final focused: **266 passed, 6.19 s**. Final complete
product/backend/desktop: **3,807 passed, 22 skipped, 232.31 s**, zero
failures/errors/deselections. Focused totals overlap the complete selection.

After an environment disconnect, source drafts survived but temporary logs did
not. Those complete-suite counts are retained directly observed tool results,
not a claimed new run. The recovered portable selection again passed **266,
6.05 s**, zero failures/errors/skips/deselections; its log is outside Git. Python
syntax, YAML/TOML, 187 local Markdown targets, execution/protocol invariants and
five original byte identities passed. The optional live Python documentation
lookup was proxy-blocked; no fresh download of that reference is claimed.

Skips cover native Windows/macOS/candidate cases and existing Linux namespace
admission failure (`bwrap: setting up uid map: Read-only file system`). Actual
trusted Linux ARM/RV32/HDL integrations ran as regression fixtures, separately
from the frozen sample. No official benchmark or research campaign was rerun.
Pure Windows syntax fixtures are not native execution evidence. New native CI
must use this repair's exact SHA, never Batch 52 or the failing original run.

## Publication and limits

The first repair commit
[`d8362f106a793578a8cb406836cb29aea9748ef5`](https://github.com/mtalhak003/FIRMAVEX/commit/d8362f106a793578a8cb406836cb29aea9748ef5)
triggered [run 47077513810](https://github.com/mtalhak003/FIRMAVEX/actions/runs/47077513810).
Both Windows jobs completed successfully, including later packaging and desktop
steps, as did both Ubuntu matrix jobs. Both macOS jobs exposed a new test-fixture
mistake: the isolated checkout test passed `/usr/bin/git` through a workload-file
validator and received `Expected a regular file`. Exact macOS link counts were
not dumped, so no numeric link identity is invented. Real Ubuntu was still
running when this observation was recorded; this was not a seven-job pass.

The fixture now uses the existing POSIX host-Git validator on POSIX and retains
the original explicit Windows Git.exe validator on Windows. The host validator
requires an executable, regular, non-group/world-writable utility and validated
resolved parents, and deliberately supports administrator-trusted hard-linked
tool aliases. This is the existing host-utility contract, not a relaxation of
workload/artifact validation. The checkout test still runs on every platform;
its isolated environment, hooks/network restrictions, bounds, byte assertions
and converting control remain. No production function changed in this follow-up.
Final affected local selection: **266 passed, 5.78 s**, zero
failures/errors/skips/deselections. The complete implementation run above
preceded this test-only follow-up. Its exact new CI SHA must pass all seven jobs.

The six platform jobs explicitly select the new metadata, checkout and read-only
path regressions; real firmware integration stays on Ubuntu. Actual publication
results will be linked in Issue #16 after observing the new run. This
implementation-time report does not predeclare green CI.

Windows runtime/firmware qualification, full Linux-archive-to-Windows relocation,
consumer installer/Smart App Control acceptance and Linux namespace security
remain separate requirements. Static consistency is neither publisher trust nor
execution attestation. The MEDIUM hostile-parent-replacement limitation remains:
no atomic snapshot or hostile-filesystem containment is claimed. Pins, admission,
signing, frozen research, main and protected/original evidence are unchanged.
