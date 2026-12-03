# PRELIMINARY research draft — Batch 54 replication readiness

Status: original-host observations only; independent replication NOT RUN.
This draft separates measured findings, record verification and planned work.

See the [readiness guide](batch54-replication-readiness.md), [machine-readable ledger](batch54-evidence-ledger.json) and [unchanged original records](benchmarks/batch53-linux-developer-host/README.md). This benchmark does not supply missing historical campaign evidence.

## Methods

The fixed `trusted_cross_backend_v1` protocol was frozen at source revision
`ce78176b236a6cb68d2fa2992b4da86d7ada3dc6`. Three serial rounds each used six
unchanged trusted workloads: ARM Cortex-M3 positive/negative inputs `(2,1)` and
`(2,0)` on QEMU `mps2-an385`; equivalent RV32 inputs on QEMU `virt`; and Icarus
Verilog testbenches producing a valid verdict or an intentionally missing verdict.
The workload order, repetition count, settings and expected classifications were
fixed. No warmup was discarded, sample removed, seed tuned or automatic retry
performed. This was known-input execution testing, not a search-effectiveness study.

The original developer environment reported Debian 13, Linux 6.18.64, x86_64,
CPython 3.12.14, QEMU 10.0.13, GDB Multiarch 16.3 and Icarus 12.0. It reported a
Xeon Platinum 8573C model, a hypervisor flag, five logical/affinity CPUs, a visible
four-CPU cgroup quota and a 32-GiB memory limit. These guest-reported descriptions
do not independently authenticate physical hardware or establish host independence.

Monotonic command intervals include supervised-worker startup, validation,
execution, persistence and cleanup. Recorded lifecycle intervals use existing
backend evidence and have different scopes; HDL includes compilation. Neither
measure isolates guest-only or individual QEMU/GDB/Icarus costs. Clock resolution
is recorded, but no external clock calibration or timing-accuracy claim is made.
CPU counter deltas have limited driver/reaped-child scope; peak memory is unmeasured.

Verification checks saved bytes, inventories, declarations and summary arithmetic.
It does not attest execution authenticity, publisher trust or atomic snapshots.
The complete original archive was copied read-only from the retained ZIP and
verified: 360 sealed-archive files and 18 observations, with no new guest execution.
The ZIP identity remained `27f1edb21858ec284b4263a58438f906e47b57ac70999d85ebb1c92e3940d8a6`.

## Results — original developer host

All 18 observations matched their predefined classifications, including three
expected HDL `invalid_output` records. These comprise six charged ARM evaluator
attempts, six RV32 observations and six HDL simulations, not 18 physical firmware
executions. No benchmark timeout, infrastructure failure, retry or slow-sample
flag was recorded. Every observation remains retained.

Each row below has n=3. Seconds are rounded to six decimals; original full-precision
values remain in the unchanged public record and complete archive.

| Case | Classification in all three rounds | Command median (s) | Command min–max (s) | Lifecycle median (s) |
|---|---|---:|---:|---:|
| ARM positive | configured_failure_observed | 0.643430 | 0.640646–0.722770 | 0.214694 |
| ARM negative | configured_failure_not_observed | 0.626362 | 0.622236–0.776029 | 0.193625 |
| RV32 positive | triggered | 0.627087 | 0.604327–0.661157 | 0.487797 |
| RV32 negative | passed | 0.595289 | 0.586210–0.677409 | 0.454407 |
| HDL valid verdict | passed | 0.404703 | 0.386295–0.408597 | 0.267402 |
| HDL missing verdict | invalid_output | 0.383202 | 0.359529–0.418471 | 0.240315 |

Round wall intervals were 7.179149099, 6.548815131 and 6.445079084 s. Their sum was
20.173043314 s; the separately bounded complete Python API interval was
21.225916475 s. Their difference includes work outside the round intervals and
must not be labeled pure framework overhead. Different workloads and lifecycle
boundaries prevent a fair cross-backend speed ranking.

## Replication status and evidence ledger — DRAFT

No authorized, independently reviewed second Linux host was established. The
available Cloud environment cannot be relabeled an independent host; existing CI
runner names or containers do not establish physical-host independence. CI
regression archives remain a distinct evidence class. No second-host benchmark,
paired or unpaired cross-host comparison, pooling or inferential test was performed.
Missing replication results are absent, not zero-valued measurements.

| Evidence | Status and supported interpretation | Limitation |
|---|---|---|
| Frozen declaration | Protocol SHA-256 `aaa3046f38880466d513615f47100deb6f60a41f14a9d8181f8c2f639be69d04`; exact source above | A matching protocol alone does not prove identical execution source. |
| Original sealed archive | Read-only saved-record verification passed for 18 observations | Verification does not rerun or independently attest execution. |
| Public excerpt | Five baseline file identities unchanged; [source records](https://github.com/mtalhak003/FIRMAVEX/tree/995fc8d7c3c03e1e58b8cf5b010ee92f77ba401b/docs/product/benchmarks/batch53-linux-developer-host) | Excerpt intentionally omits complete ledgers, logs, images and inventories. |
| Current static tool inventory | Six role entries inventory five unique ELF binaries | Package receipts missing; wrapper-to-binary bindings supplied, not independently proved. No publisher authentication or dependency closure. |
| Current source admission | Development revision `995fc8d7c3c03e1e58b8cf5b010ee92f77ba401b` correctly fails the frozen-source gate | This is an expected negative preflight, not a candidate measurement. |
| Replication readiness bundle | Prepared, not executed as an independent experiment | Operator authorization and reviewed host-independence evidence remain required. |
| Batch 54 focused checks | 399 passed in 6.80 s | Software validation, not experimental evidence. Complete suite: 5,332 passed, 22 skipped, 409.70 s. Counts overlap; these are regression outcomes. |
| Independent comparison | Not produced | No approved second-host archive exists. |

Current binary hashes may match an earlier partial catalog, but a present-file
identity cannot retroactively prove which underlying binary or libraries produced
the original execution. Binary hashes, package provenance and publisher trust
must therefore remain separate ledger fields.

## Interpretation and remaining requirements

This small serial sample characterizes the original software workflow under one
observed environment. Cache state, scheduling, frequency and virtualization were
not controlled; the three repetitions are not independent host trials. With n=3,
nearest-rank p95 equals the maximum. No significance, speedup, general superiority,
AI-based guidance, hardware validation or Windows runtime qualification is claimed.
Linux hostile-workload isolation and the concurrent-parent-replacement limitation
remain unresolved. A future replication must retain exact frozen-source identity,
reviewed independence evidence, original raw archives, real tool identities and
explicitly incomplete provenance. Changed source requires a separately labeled
implementation experiment. Planned work must not be presented as completed results.
