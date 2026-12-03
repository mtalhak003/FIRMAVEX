# Batch 54 — Frozen-source replication readiness

Date: **2026-12-03, Asia/Karachi**. Baseline:
`995fc8d7c3c03e1e58b8cf5b010ee92f77ba401b`.
[Issue #17](https://github.com/mtalhak003/FIRMAVEX/issues/17) tracks publication
and current CI. See the [evidence ledger](batch54-evidence-ledger.json) and
[preliminary Methods/Results draft](batch54-methods-results-draft.md).

## Outcome and evidence classes

**Independent host: NOT ESTABLISHED. Independent replication: NOT RUN.**
Only the existing Cloud execution endpoint is available; no attached second
Linux machine or local WSL session is accessible. Host metadata matches the
previous environment description, but matching or differing metadata proves
neither physical sameness nor independence. No SSH credentials were inspected,
hosts probed, containers created or privileges expanded to manufacture a second
host. The prior real Ubuntu CI job is a proven CI environment, not independently
reviewed physical-host evidence. No comparative performance result is invented.

| Evidence | Actual status | Qualification |
|---|---|---|
| Original Batch 53 sample | Three rounds, 18 observations; source `ce78176b236a6cb68d2fa2992b4da86d7ada3dc6` | Sole experimental sample used in the draft. |
| Original full archive | Known ZIP hash checked; 360 exact file copies, read-only verification passed; copied bytes unchanged | Record consistency, not execution attestation. No new guest run. |
| Published excerpt | Five original byte identities unchanged | Intentionally incomplete; cannot replace a complete archive. |
| Current source check | Development `995fc8d…` correctly blocked as non-frozen, with source-identity differences | An expected negative preflight, not an experiment. |
| Current static tools | Six role entries, five unique actual ELF binary hashes | Missing package receipts keep capture incomplete; no publisher authentication or dependency closure. |
| New readiness ZIP | Prepared, checksum/contents checked; templates remain unreviewed | No experiment, runtime installation or automatic admission. |
| Candidate/comparison | No candidate supplied; no comparison performed | Missing observations stay absent, not zero-valued. |
| Automated regression runs | Real trusted Linux tools and synthetic failure fixtures | Software checks, not independent-host replication evidence. |

The original complete ZIP remains unchanged at SHA-256
`27f1edb21858ec284b4263a58438f906e47b57ac70999d85ebb1c92e3940d8a6`.
Its read-only copy is outside Git at
`/workspace/firmavex-batch54-evidence/original-archive-copy`. No missing files or
observations were reconstructed. An initial verifier attempt used a Python
without pyelftools; using the existing product environment corrected that
dependency failure without installing anything or changing archive bytes.

## Implemented administrative boundary

`firmavex-replication` (or `python -m firmavex.product.benchmark_replication`)
provides four operations:

- `prepare`: creates a fresh, bounded readiness bundle with the unchanged public
  reference, source/protocol identities, templates, ledger, instructions and
  checksums. It never launches a guest, installs packages or executes tool files.
- `source-check`: uses validated host Git metadata and source hashes to inspect
  a controlled existing Linux checkout. It never fetches, switches, resets or
  executes that checkout. Dirty/wrong-revision/source drift is blocked.
- `provenance`: hashes explicitly supplied command files and underlying ELF
  binaries with bounded consistency rereads. It does not run them for versions.
  Host/clock observations are reported, without hostname or machine IDs.
- `assess`: uses the existing strict complete-archive verifier for both full
  archives, then enforces source, provenance, review and duplicate-record gates.
  A copied/reformatted original cannot count as a second observation set.

The experimental engine remains unchanged. The required source is the original
`ce78176…`, not merely a matching `trusted_cross_backend_v1` protocol. Later reader
repairs may affect round overhead; running a newer implementation is a separately
labeled implementation experiment. The new helper is never imported into the
experimental process by this workflow.

An operator review requires explicit authorization, a public pseudonymous host
identifier and a bounded document identity. It remains **operator-supplied**:
the tool cannot cryptographically authenticate the reviewer, document or physical
independence. VM labels, CPU names, machine IDs and supplied booleans alone do not
establish independence. The tool always reports independent verification as false.

Static ELF classification is header inspection, not loader compatibility. Selected
wrappers and native binary files have separate identities. Their association is
declared unless their file identities coincide; even then, loaded libraries and
actual execution bindings are not proven. Versions from admitted archive records
are bound only to their selected-file identities. Package receipts are supplied
files, not authenticated publisher/dependency evidence. Empty receipts fail.

## Current tool observations

Existing trusted capability probes returned success for QEMU ARM/RV32 10.0.13,
GDB 16.3 with embedded Python 3.13.5/`hashlib` and ARM/RV32 support, and Icarus/vvp
12.0. Python is 3.12.14; pytest 9.1.1, PySide6 6.11.1 and pyelftools 0.33. No
software was downloaded or installed. Fresh regular GDB wrappers/data were made
outside the repository for regression tests; the original files were untouched.
The static capture command itself does not observe versions.

| Actual retained native ELF | SHA-256 observed now |
|---|---|
| QEMU ARM | `0dfd6c04c472cf2e6478092caf090a963a6e9ae354ffe39cfc309966430c093e` |
| QEMU RV32 | `9f4d87b836f8198661e7053987bb9eb4651209858869929584f82bb2ec624406` |
| GDB Multiarch, both roles | `ab0fd7ce65808cd681877f7fd8ab3a1039b4119ba52dd87e0052da3c63fbe7cf` |
| Icarus | `99633b21371b5fc6ddc3156c9402c10e2915a94feb99ddc5eb01ba8f02758462` |
| vvp | `dc287630d71c187dcf258a9d3c7d4aa77d2c3c2c4c7515debe91d000ea40c1df` |

These present-file hashes do not retroactively attest the original loaded
binaries/libraries. The selected wrappers, native files, package provenance and
publisher trust remain distinct. Current host observations are guest-reported
Debian 13/Linux 6.18.64, x86_64 Xeon 8573C, hypervisor flag, five logical/affinity
CPUs, visible four-CPU quota and 32-GiB limit. No external clock calibration or
physical identity verification was performed.

## Reproduction on a future approved host

Keep two separately reviewed environments/checkouts: the Batch 54 administrative
tool and the exact frozen engine. The engine environment must not import a newer
installed FIRMAVEX or canonical `src` namespace. Review import origins and pinned
dependencies out of band; `source-check` inspects checkout state, not the entire
Python import/library closure. A same-version development package is not proof of
identical code. Never reset an existing project to prepare this workflow.

From the administrative checkout/environment, with absolute local paths:

```sh
python -B -m firmavex.product.benchmark_replication prepare \
  --reference /ABS/ANALYSIS/docs/product/benchmarks/batch53-linux-developer-host \
  --output /ABS/FRESH_READINESS

python -B -m firmavex.product.benchmark_replication source-check \
  --reference /ABS/FRESH_READINESS/reference --engine /ABS/FROZEN_CE781_ENGINE

python -B -m firmavex.product.benchmark_replication provenance \
  --tools /ABS/REVIEWED_TOOL_FILES.json --review /ABS/HOST_REVIEW.json
```

Templates intentionally fail readiness until completed and externally reviewed.
Exit 2 means blocked/incomplete, not success; exit 1 is an error, 130 interruption.
Only after independent authorization/review, manually run the unchanged
[Batch 53 protocol](batch53-benchmarking.md#reproduce-and-verify) from the clean
frozen engine's own environment. Use a new archive outside all checkouts. Preserve
failures and partial outputs; no automatic retries or missing-data reconstruction.

Return to the administrative environment for analysis:

```sh
python -B -m firmavex.product.benchmark_replication assess \
  --reference /ABS/FRESH_READINESS/reference \
  --original /ABS/ORIGINAL_FULL_ARCHIVE --candidate /ABS/NEW_FULL_ARCHIVE \
  --tools /ABS/REVIEWED_TOOL_FILES.json --review /ABS/HOST_REVIEW.json
```

Output is sanitized JSON. Save it only to a fresh file outside both archives.
Eligible records yield descriptive command/lifecycle distributions separately,
raw n=3 values, SD/CV, signed median differences and duration ratios. Repetition
numbers are not matched host trials. No pooling, significance, speedup, guest-only
cost or causal host-effect claim is made. Zero-denominator ratios remain `null`.

## Actual package and validation

The local readiness bundle is
`/workspace/firmavex-batch54-evidence/readiness-bundle/replication-readiness.zip`:
**13,914 bytes**, SHA-256
`cb79a8d5a253f5109809ca0067a85ad02ab883c9bbe472f00d397ee07caf313f`.
It contains 11 allowlisted entries, fixed-epoch ZIP metadata and per-file
`SHA256SUMS`. The 1980 ZIP epoch is canonical packaging metadata, not an invented
event date. The analysis-module identity is one module hash, not full dependency
closure; use the exact reviewed analysis revision. The bundle includes only the
published excerpt. Its generic ledger therefore still requires the full original
archive, unlike this batch's separately verified private archive copy.

Product CI prepares a **readiness-only** artifact named
`firmavex-replication-readiness-<commit>`; existing CI benchmark regression archives
remain a separate class. Check the exact run and step status. Partial upload is
diagnostic evidence, not successful preparation. An outer GitHub artifact ZIP has
a different identity from an inner readiness ZIP; do not substitute their hashes.
Private tool manifests, review documents, full archives and logs stay outside Git.
Review supplied IDs and diagnostics before publication.

Focused checks passed **399, 6.80 s**. Complete `python -B -m pytest -q -ra -p
no:cacheprovider`, with offscreen Qt, required real-runtime/backend flags and the
existing reviewed tool environment, passed **5,332, 22 skipped, 409.70 s**: zero
failures/errors/deselections. Counts overlap. Skips remain native/candidate-only
cases and the existing UID-map namespace restriction. Real guest executions in
regression fixtures are not an independent replication experiment.

After the documentation/manifest update, affected packaging and CI-contract tests
passed **17, 6.34 s** (overlapping checks). AST, TOML, workflow YAML, new Bash-block
syntax, 196 local documentation links/anchors and whitespace checks passed.
PyYAML was absent from the product environment; YAML parsing used the existing
host PyYAML without installing dependencies. Actionlint is unavailable and was
not run. Native Windows/macOS portability awaits the new revision's CI.

Review found and fixed two correctness defects: output changes after checksum
creation could evade ZIP CRC checks, and reformatted inventory JSON could disguise
copied observations. Exact payload/disk/ZIP checks and canonical result duplicate
refusal now cover both. The first new mutation test matched a nested checksum too
early (**1 failed, 127 passed**); its top-level hook was corrected. No assertion or
security gate was weakened. Windows runtime qualification, Linux namespace
security, signing, frozen research and main remain unchanged; the MEDIUM hostile
parent-replacement limitation is unresolved. No atomic snapshot or hostile
filesystem containment is claimed.
