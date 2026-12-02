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

## Pre-measurement validation and results status

Implementation validation precedes the separately recorded measurement run.
Synthetic unit fixtures are not execution proof. Actual integration tests run
their own trusted samples and remain separate from the reported benchmark sample.

At this methodology checkpoint, no formal benchmark measurements are claimed.
Combined units/build-input/packaging checks passed **203 tests in 6.07 s**;
actual benchmark integration passed **9 tests in 30.07 s**. The complete
product/backend/desktop selection passed **3,744 tests, 22 skipped, in 227.00 s**;
the complementary research selection passed **1,392 tests in 164.95 s**. Together
the non-overlapping complete selections cover **5,136 passed, 22 skipped**, zero
failures/errors/deselections. Focused counts overlap and are not added to that
total. Skips cover unavailable native Windows/macOS/candidate paths and the
existing UID-map namespace admission restriction; no missing real Linux runtime
was silently accepted. These are Linux developer-host checks, with offscreen Qt.

Actual observations, exact source revision, host context, checksums and CI links
will be added after the fixed run completes. No retrospective protocol tuning is
authorized by those observations.

## Independent CI artifacts and remaining qualification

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
