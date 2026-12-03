# Batch 53 — Reproducible trusted-workload benchmarking

Protocol: **`trusted_cross_backend_v1`**, declared 2026-12-02 (Asia/Karachi).
Starting development revision: `578f2f02507247f782ca1405a0c8e607b7b39d10`.
This is a new product benchmark, separate from frozen research campaigns and
their historical results. It is not an architecture/strategy superiority study,
hardware validation, Windows runtime qualification or a hostile-input sandbox.

## Fixed methodology, declared before measurement

Run **three sequential rounds**, each in exactly this order, using the unchanged
trusted compiler-free demo inputs:

| Case | Input | Expected recorded observation |
|---|---|---|
| ARM Cortex-M3 `mps2-an385`, positive | `(2, 1)` | `configured_failure_observed` |
| ARM Cortex-M3, negative | `(2, 0)` | `configured_failure_not_observed` |
| RV32 `virt`, positive | `(2, 1)` | `triggered` |
| RV32, negative | `(2, 0)` | `passed` |
| Icarus counter testbench | Existing source | `passed`, with waveform |
| Icarus missing-verdict testbench | Existing source | Expected `invalid_output`, with waveform |

There are **18 case observations**: six charged ARM evaluator attempts, six RV32
observations and six HDL simulations. They are not 18 independently verified
physical firmware executions. Host tool/version probes and worker launches are
additional work. Expected invalid HDL output is a matched benchmark observation,
not a crashed or failed benchmark.

There are no discarded warmups, randomization, seed selection, tuning, automatic
retries or automatic resume. Every repetition is retained. Default settings,
input hashes, expected verdicts and the existing demo-plan digest are pinned in
the protocol; future default drift is rejected before execution rather than
silently changing version 1. ARM signature collection remains enabled. Existing
single-input observation accounting remains one admitted attempt per ARM case.
RV32/HDL keep their existing 10-second, 2-GiB address-space, 512-KiB log and
16-MiB artifact limits. No resource or admission control is weakened.

Three repetitions are a small operational sample, not statistically independent
host trials. Cache state, CPU frequency, background load and virtualization are
not controlled. The first round is not discarded. A diagnostic flag identifies
execution-command samples greater than three times their case median; it never
removes a value or claims a statistical outlier test. Mean, median, minimum,
maximum, sample standard deviation and nearest-rank p95 are descriptive. With
three samples, p95 is simply the maximum. No significance or speedup is inferred.

## Timing and resource boundaries

- **Demo-round wall time:** monotonic interval around the complete existing
  `offline_demo.run()`: readiness, sample preparation, supervised commands,
  inspection, export, original archive verification/sealing and observer I/O.
  It excludes subsequent benchmark collection, inter-round analysis, source
  capture and final benchmark verification. Its sum is not total CLI elapsed.
- **Execution-command wall time:** monotonic interval around the existing
  supervised `observe` / `backend_execute` command. It includes worker startup,
  validation, execution, persistence and cleanup. Optional observer writes are
  outside this interval. Each round records 21 commands: three preparation,
  six execution, six inspection and six export; readiness commands are not
  individually timed. The complete sample has **63 command timings**.
- **Recorded lifecycle interval:** ARM uses its existing
  `evidence.duration_seconds`; RV32/HDL use `evidence.elapsed_seconds`. These
  have different scopes: they include validation/probing and cleanup, while
  HDL includes compilation. They are not pure guest or per-tool execution time.
- Differences between command and lifecycle time include combined orchestration
  work. They cannot be interpreted as pure framework overhead. QEMU and GDB
  overlap, so their individual elapsed/CPU/RSS and pure guest time are **not
  separately measured**. No percentages purporting to isolate those costs are
  reported.
- OS `getrusage` deltas report benchmark-driver user/system CPU and reaped-child
  user/system CPU around each round. Reaped-child counters include worker/tool
  activity and whatever descendant usage the OS returns, not isolated guest CPU
  or independently proven complete aggregate accounting. Missing counters remain
  `null`. Per-round/aggregate peak memory is **not measured** (`null`); cumulative
  RSS high-water marks are not subtracted or added into invented memory usage.

Total Python-API elapsed may be measured separately by an external monotonic
clock, with its boundary stated explicitly. Recorded clock resolution is not a
claim of hardware timer accuracy. UTC timestamps are contextual; monotonic
durations are the timing authority.

## Reproduce and verify

Use an existing reviewed Linux environment with QEMU ARM/RV32, ARM/RV32-capable
GDB with embedded Python/`hashlib`, Icarus/vvp and the Python package dependencies.
No cross-compiler is needed for this protocol. Do not substitute mocked tools or
unqualified Windows runtimes. The command never installs or downloads anything.
After dependencies are installed, local execution needs no external network or
account; QEMU/GDB use loopback communication. Workloads must remain trusted.

From the exact reviewed source revision:

```sh
python -m firmavex.product.benchmark plan
# Choose a new directory outside the checkout, environment and original archives.
python -m firmavex.product.benchmark run "$HOME/firmavex-benchmarks/run-001"
python -m firmavex.product.benchmark verify "$HOME/firmavex-benchmarks/run-001"
```

Installed packages expose the equivalent `firmavex-benchmark` command. A previous
same-version development installation may need explicit reinstallation of the
reviewed wheel to obtain the new entry point. Do not overwrite projects/results
or quietly install new dependencies just to reproduce a measurement.

The plan and context are written before case execution. Every command timing is
flushed/fsynced into `measurements.jsonl`; each round retains the complete sealed
demo archive, ELF/source identities, version records, ledgers, raw outputs,
waveforms and report checksums. The outer `result.json` is derived from those
observations, and `inventory.json` covers the bounded archive. Ordering and
derivations are deterministic; timings, timestamps, UUIDs and process IDs are
expected to differ across executions.

Outputs must be fresh. Interruption or failure retains `INCOMPLETE.json` and/or
`FAILED.json` with partial records; those markers override completed-looking
files. There is no missing-data reconstruction or automatic rerun. An explicitly
requested fresh run can repeat previous work and must use a new directory.
Verification is read-only: it never follows archived absolute paths to launch
tools, probes current tools or reconstructs missing observations. Existing raw
records must validate before version labels and timings are accepted.

The root limit is 2,048 entries and 256 MiB; trace metadata is bounded to 8 MiB.
Existing per-round demo bounds remain. A 1,500-second benchmark admission/sealing
deadline supplements those bounds; it is not a hard host-wide deadline or a
sandbox. Observable source/Git/host/file consistency is non-atomic and does not
resolve the inherited MEDIUM hostile-parent-replacement limitation.

## Provenance and interpretation

The archive records actual source revision/scoped dirty state, selected source
identities, Python/package versions, OS/kernel/architecture, guest-reported CPU
model, CPU affinity/count, visible cgroup limits and clock information. Source
capture disables Git textconv/external diff and optional index locks. No hostname,
credentials or complete environment are collected. Installed code without a Git
checkout reports Git context as unavailable rather than guessing a revision.

Tool versions and selected executable identities are cross-checked against both
preflight and saved execution records. A valid hash alone is not publisher trust.
On this developer host, selected paths can be trusted wrapper scripts: their
identity is not necessarily the underlying binary, shared-library closure or
authenticated vendor build. The retained developer installation is trusted for
these local tests; no fresh publisher authentication is claimed. Hardware CPU
identity is not independently established by a virtual machine's model string.

Raw demo archives contain administrative absolute paths and diagnostics. Review
them before publication. The new summary projects only bounded version/identity
and timing fields. Consistency verification is not independent execution
attestation and cannot authenticate an adversary's internally consistent forgery.
Separate hosts/tool versions produce separate samples and must not be silently
pooled into one result.

## Implementation validation

Implementation validation precedes the separately recorded measurement run.
Synthetic unit fixtures are not execution proof. Actual integration tests run
their own trusted samples and remain separate from the reported benchmark sample.

Combined units/build-input/packaging checks passed **203 tests in 6.07 s**;
actual benchmark integration passed **9 tests in 30.07 s**. The complete
product/backend/desktop selection passed **3,744 tests, 22 skipped, in 227.00 s**;
the complementary research selection passed **1,392 tests in 164.95 s**. Together
the non-overlapping complete selections cover **5,136 passed, 22 skipped**, zero
failures/errors/deselections. Focused counts overlap and are not added to that
total. Skips cover unavailable native Windows/macOS/candidate paths and the
existing UID-map namespace admission restriction; no missing real Linux runtime
was silently accepted. These are Linux developer-host checks, with offscreen Qt.

Python AST, TOML, workflow YAML/seven-job matrix, 181 local Markdown targets and
explicit-file whitespace checks passed. Actionlint was unavailable and not run.
Final independent source review found no blocking issue. See the
[development history](development-progress.md) for failed attempts and repairs;
focused test counts overlap the complete selections above.

Final portability review found that the host-Git hard-link regression relied on
POSIX permission-bit differences that Windows `os.chmod()` does not implement.
That test is explicitly Linux-only, matching the benchmark execution guard;
all its Linux assertions remain. Portable record-schema, runner-failure and
timing-hook tests are now included in the existing six-job platform matrix.
The affected unit/build-input/packaging rerun passed **203 in 6.24 s** on Linux.
After adding the public timing-excerpt consistency regression and source-package
coverage, the final selection passed **204 in 5.96 s**, with zero
skips/failures/errors/deselections. These counts overlap the complete selections;
the one new excerpt test is additional coverage, not a new full-suite result.
This does not establish a native Windows result. No measured execution code or
protocol changed, so the original clean-checkpoint sample remains the reported
sample.

Actual local commands used the existing trusted tool wrappers on `PATH`, their
existing library path, `PYTHONDONTWRITEBYTECODE=1`, and the existing Python
environment. No dependency was installed for this batch:

```sh
python -B -m pytest -q -ra -p no:cacheprovider \
  tests/product/test_benchmarking.py tests/product/test_benchmark_records.py \
  tests/product/test_demo_timing.py tests/product/test_offline_demo.py \
  tests/product/test_build_inputs.py tests/product/test_packaging.py
FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 \
  python -B -m pytest -q -ra -p no:cacheprovider tests/product/test_benchmark_integration.py
QT_QPA_PLATFORM=offscreen FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 \
  python -B -m pytest -q -ra -p no:cacheprovider tests/product tests/backends tests/desktop
FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 \
  python -B -m pytest -q -ra -p no:cacheprovider tests \
    --ignore=tests/product --ignore=tests/backends --ignore=tests/desktop
```

## Actual developer-host sample — 2026-12-02

The separately measured run used the clean implementation checkpoint
[`ce78176b236a6cb68d2fa2992b4da86d7ada3dc6`](https://github.com/mtalhak003/FIRMAVEX/commit/ce78176b236a6cb68d2fa2992b4da86d7ada3dc6).
The methodology was committed before measurement. Scoped Git state was clean and
start/end source/host context matched (`stable_observed`, `atomic=false`). No
other regression suite ran concurrently. The UTC API interval was
**2026-12-02 18:58:29.713363–18:58:50.939291**, corresponding to
**23:58:29–23:58:50 Asia/Karachi**. These are genuine Linux simulator observations,
not synthetic test records, independent physical hardware trials or execution
attestation.

Host: Debian GNU/Linux 13, Linux kernel 6.18.64, x86_64, CPython 3.12.14,
pyelftools 0.33, application 0.3.0.dev2. The VM reported Intel Xeon Platinum
8573C with the hypervisor flag, five logical/affinity CPUs, visible cgroup quota
`400000 100000` (four CPU equivalents) and memory limit 34,359,738,368 bytes
(32 GiB). These are visible guest/container descriptions, not independently
authenticated hardware specifications. Monotonic clock reports 1 ns resolution;
actual measurement accuracy is not established by that declaration.

Observed tools: QEMU ARM and RV32 **10.0.13** (Debian
`1:10.0.13+ds-0+deb13u1`), GNU GDB Multiarch **16.3** (Debian `16.3-1`),
Icarus compiler/runtime **12.0**. Existing preflight verified embedded GDB
Python/`hashlib` and required target capabilities. Selected executable hashes are
in every saved case; on this host those identities describe wrappers. A separate
91-file partial catalog additionally records underlying binaries and selected
GDB data, all rehashed unchanged after measurement. It includes unrelated
cross-compiler identities; no cross-compilation is part of this protocol. It is
not complete dependency closure or fresh vendor authentication. The original
catalog and postcheck are sidecars, not retroactively inserted into the sealed
benchmark archive or treated as independently attested provenance.

All **18/18 expected observations** matched, including all three expected
missing-verdict HDL classifications. There were zero recorded benchmark failures,
timeouts or infrastructure failures, no automatic retries and no diagnostic
slow-sample flags. Read-only verification passed. Independent saved-data review
recomputed every summary field, confirmed six ARM SQLite receipts with six
charged/successful attempts and zero infrastructure failures, and checked all
60 recorded child/probe PIDs: each receipt marked it reaped and none of those PID
directories remained. This is evidence about recorded owned processes, not
host-wide containment or protection from PID reuse.

Each row has **n=3**, in seconds; displayed values are rounded to six decimals.
Full-precision samples and all descriptive statistics remain in `result.json`.

| Case | Recorded status, all three rounds | Command median (s) | Command min–max (s) | Lifecycle median (s) |
|---|---|---:|---:|---:|
| `arm-positive` | `configured_failure_observed` | 0.643430 | 0.640646–0.722770 | 0.214694 |
| `arm-negative` | `configured_failure_not_observed` | 0.626362 | 0.622236–0.776029 | 0.193625 |
| `rv32-positive` | `triggered` | 0.627087 | 0.604327–0.661157 | 0.487797 |
| `rv32-negative` | `passed` | 0.595289 | 0.586210–0.677409 | 0.454407 |
| `hdl-pass` | `passed` | 0.404703 | 0.386295–0.408597 | 0.267402 |
| `hdl-invalid` | `invalid_output` | 0.383202 | 0.359529–0.418471 | 0.240315 |

Round wall seconds in order: **7.179149099, 6.548815131, 6.445079084**;
sum **20.173043314**, mean **6.724347771**, median **6.548815131**. The separately
timed complete Python API call was **21.225916475 s**, including benchmark
context/sealing/verification and inter-round collection, excluding interpreter
startup, the subsequent independent verification and sidecar writes. The
1.052873161 s difference is work outside the declared round intervals; it does
not isolate guest execution or pure framework overhead.

Recorded round CPU deltas summed to driver user **0.503004 s**, driver system
**0.105029 s**, reaped children user **15.030745 s**, reaped children system
**3.722835 s**. These are OS cumulative-counter differences under the scope above,
not full API CPU, individual QEMU/GDB costs or reliable peak memory. Memory stays
unmeasured (`null`). Different lifecycle scopes and workloads prevent a fair
cross-backend speed ranking. No statistical significance, speedup or general
performance/qualification conclusion follows from this sample.

### Raw evidence and checksums

The fresh private archive is
`/tmp/firmavex-batch53-official-22tbhhnl/benchmark` on the developer host.
Its result/inventory/raw trace SHA-256 values are respectively:

```text
result.json        b746e5da1a32a9d071fda7688c319c4a6d6696f472cd870ce04fa2b1d9c400ff
inventory.json     bacc6aa9ddd5191a028fe2b80aa576e6342c84e6cb4ec15825d1120bc540636a
measurements.jsonl 7f04d351f6914ba3880e2c4a16daf7a357d51e9578a12dc7e277f96203c99807
protocol.json      aaa3046f38880466d513615f47100deb6f60a41f14a9d8181f8c2f639be69d04
```

A separate transfer ZIP is retained outside Git at
`/workspace/firmavex-batch53-delivery-20261202/firmavex-batch53-local-evidence.zip`:
**331,820 bytes, 366 files**, SHA-256
`27f1edb21858ec284b4263a58438f906e47b57ac70999d85ebb1c92e3940d8a6`.
It contains the unchanged sealed archive, original external API timing script and
record, operator output, the partial tool catalog/postcheck and per-file
`SHA256SUMS`. ZIP integrity and every listed checksum passed. No tool binaries
are redistributed; compiled artifacts and administrative tool logs remain
outside Git. An initial packaging
check rejected two hard-linked compiler aliases in the administrator-trusted
sidecar catalog; the corrected read-only metadata check preserves file identity,
hash and non-writable regular-file checks without changing workload admission.
No case was rerun or removed.

These cloud-host paths are retention locations, not promises of outgoing chat
attachment access. The repository stores methodology, code and these identities;
independent CI is configured to supply a separate downloadable fresh archive as
described below, subject to its actual run/step outcome.
Review administrative paths/diagnostics before publishing raw local archives.

A deliberately bounded, path-free [timing record excerpt](benchmarks/batch53-linux-developer-host/README.md)
is also published in Git and the source distribution: the unchanged protocol,
start context, raw timing trace and result record, with `SHA256SUMS`. It omits
tool logs, ledgers, waveforms, compiled images and full round inventories.
Its schema/hash/trace/summary regression does not rerun firmware or establish
execution authenticity. This is **not a complete benchmark archive** and cannot
pass the complete-archive verifier; do not fill its intentional omissions with
reconstructed evidence. The full archive's status was verified separately above.

## Independent CI artifacts and remaining qualification

The original final tip later produced product run
[46950058111](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46950058111):
five jobs passed, both Windows jobs failed. See the
[Batch 53.1 repair](batch53-1-windows-regression.md) for original failure
annotations, checkout/metadata/path causes and exact-revision validation. Its
fixes preserve this sample's original bytes and values. Earlier bounded zero-run
visibility did not establish a trigger defect. New CI is reported in Issue #16.

The real-Ubuntu product job runs the same fixed protocol and read-only verifier,
then uploads only its fresh dedicated directory as
`firmavex-trusted-benchmark-<commit>`. Failed/partial outputs can be uploaded for
diagnosis but remain rejected by verification. Download from the exact run's
Artifacts section after reviewing its status; an artifact name is not proof of
successful execution. CI and local host measurements are distinct, even when
the protocol matches. Original artifact bytes require their own download/hash
verification; a passing CI step is only CI-observed evidence.

Windows runtime admission, Linux namespace isolation, macOS execution/runner
restrictions and consumer installer acceptance remain separate unresolved gates.
No frozen research protocol, predicates, data, runtime pins, signing or security
policy changes. This product-specific benchmark is not a standalone main patch;
main lacks its product/backend dependencies. A future main integration would need
its own reviewed architecture and validation, not an automatic merge.
