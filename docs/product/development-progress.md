# Development progress

This is the primary chronological engineering history for FIRMAVEX. Its initial
retrospective audit covers major milestones in the 159 commits reachable from
the audited checkpoint
`e518342ede28ef462a0d6054f04b17e5bcb27821`, from September 14 to November 9, 2026.
Related repair commits are grouped; README-only maintenance is not presented as
new engine work. Later dated entries extend that history with their own evidence
and date basis. The retrospective audit does not establish development hours,
contemporaneous approval meetings or new execution results.

**Date basis:** unless explicitly marked otherwise, retrospective dates are
recorded Git **committer** timestamps converted to **Asia/Karachi**, not inferred
execution/completion dates. Review date: November 9, 2026. Unknown event dates stay
unknown. Commit identities and original history are preserved.

**Evidence labels:** Git/source facts describe retained implementation;
CI observations describe a named run/revision; historical records attribute
counts to versioned reports; user reports remain attributed; missing evidence
is NOT PROVEN. These labels are separate from PASS/FAIL outcomes. Earlier failures
and limited passes remain visible; no Windows candidate result grants production
approval. See the [evidence audit](../development/history-audit.md),
[documentation index](../README.md), [decision records](../decisions/README.md),
and [future-entry template](../development/milestone-template.md).

**Expanded Batch 30 coverage:** the
[source register](../development/history-sources.md) catalogues all **162 commits**
through Batch 29 checkpoint `da22cc6853d21cfa45fd851aa77108357f62dd7e`.
The [research contract map](../development/research-history.md),
[validation history](../development/validation-history.md) and
[chronological troubleshooting register](../development/troubleshooting-history.md)
add detail and evidence gaps to this primary timeline. The original 159-commit
audit/counts above remain the earlier review's scope, not a current test result.

| History segment | Coverage |
|---|---|
| [Research foundation](#research-foundation) | Static analysis, Cortex-M execution, blind evaluation, frozen comparisons, durable campaigns |
| [Desktop and backend foundation](#desktop-and-backend-foundation) | Batches 1–11, GUI/runtime packaging, RV32/HDL, platform and release blockers |
| [Product workflow and evidence review](#product-workflow-and-evidence-review) | Batches 12–22, result review/verification, regression sets and Windows repairs |
| [Windows candidate evidence and provenance](#windows-candidate-evidence-and-provenance) | Batches 23–28, isolated qualification, installed rejection and provenance tools |
| [November 9 progress update](#november-9-2026--windows-candidate-evidence-and-release-preparation) | Preserved CI observations and user-reported original-ZIP verification |
| [Batch 29 desktop workflows](#2026-11-10--batch-29-desktop-project-readiness-and-export-workflows) | Project reset, static ELF feedback, recent-list recovery, runtime/progress presentation and confirmed exports |

## Research foundation

### 2026-09-14–21 — Initial analysis pipeline and FIRMAVEX identity

- **Objective and implementation — verified Git history:** Establish the initial CodePulse repository, C firmware fixtures, compiler and static analyzer, then rename the project to FIRMAVEX. Follow-up commits addressed comment/string handling, format-string detection and numeric/context-aware copy checks.
- **Recorded decisions:** Source separation into compiler/analyzer/pipeline components and benchmark tests is visible in the commits. The historical reasoning for each heuristic or the project rename is not retained; no retrospective motivation is inferred.
- **Commits:** [initial repository `e189416`](https://github.com/mtalhak003/FIRMAVEX/commit/e189416b0efedf219def144b7e1aa2044ac87fb1), [initial analyzer `3b8714d`](https://github.com/mtalhak003/FIRMAVEX/commit/3b8714d1b45f1d637fc2238db62f991c6f4df935), [pipeline `72cf215`](https://github.com/mtalhak003/FIRMAVEX/commit/72cf2158cf2442e89a991d25b85119efb53eb961), [rename `1381da2`](https://github.com/mtalhak003/FIRMAVEX/commit/1381da24366da5a374e3e05b2287688269f72242), [copy-analysis repair `c70449e`](https://github.com/mtalhak003/FIRMAVEX/commit/c70449eeb5c99104dd5bf522a97eb071353af4d8).
- **Validation and failures:** Commits retain analyzer/compiler/pipeline/benchmark tests and explicit comment/string-handling repairs. No exact aggregate passing-test result or original CI artifact was established by this audit.
- **Limitations and next step:** Heuristic source analysis is not a firmware execution or security guarantee. The later Cortex-M path introduced observable execution and triggering-input workflows. Intervening README-maintenance commits through September 28 are not represented as new engine milestones.

### 2026-10-03–04 — Cortex-M execution, monitoring and failure workflows

- **Objective and implementation — verified Git history:** Add a minimal Cortex-M3 target, QEMU execution, GDB symbol monitoring, runtime failure detection, automated search, reproduction, integer minimization and structured reports.
- **Recorded decisions:** The staged component boundaries are visible in the implementation commits; later research documentation identifies QEMU `mps2-an385` and debugger-controlled inputs/completion observation. This is a simulator/debugger path, not physical hardware qualification.
- **Commits:** [target `5f5c17a`](https://github.com/mtalhak003/FIRMAVEX/commit/5f5c17abb22924d4c53222a807b6ff4455723b23), [QEMU backend `23aa92b`](https://github.com/mtalhak003/FIRMAVEX/commit/23aa92b619878c8615b96ce107bec4fc8c5003ad), [GDB monitor `d0ab657`](https://github.com/mtalhak003/FIRMAVEX/commit/d0ab65746dbfa94a73a5f12e4c2ac108357e3104), [detection `c9651df`](https://github.com/mtalhak003/FIRMAVEX/commit/c9651dfbdba6db25c2801f4e82f40516cd8b9509), [search `31ba157`](https://github.com/mtalhak003/FIRMAVEX/commit/31ba157b4c4d261f2cd046b367eebbfafd0b9747), [reproduction/minimization `0ebbf11`](https://github.com/mtalhak003/FIRMAVEX/commit/0ebbf113f35a9d86fcd952101cff6235adf6f9d0), [reporting `f0a92d8`](https://github.com/mtalhak003/FIRMAVEX/commit/f0a92d8112a0ab242e28e7f12dbd39c8ea1febfd).
- **Validation and failures:** Component tests are retained in Git; a dated aggregate test transcript was not established here. Later Step 15A explicitly fixes failed-observation masking and shared debugger-port assumptions.
- **Limitations and next step:** The initial tests depended on prebuilt ignored firmware images. Step 15A replaced that dependency with versioned, automated benchmark builds.

### 2026-10-06 — Steps 15A–15B: reproducible corpus and opaque evaluation

- **Objective and implementation — verified Git/history documents:** Replace manually prebuilt ELFs with shared `arm-none-eabi-gcc` build logic and five scalar v1 conditions; then add eight v2 fixtures with four input coordinates, each ranging from 0 to 15, administrative development/held-out splits and an opaque evaluation API.
- **Recorded decisions:** Ground truth remains test-only; the evaluator owns budgets, diagnostic data and accounting. Infrastructure failures abort searches/sessions rather than becoming safe observations. Admitted `KeyboardInterrupt`/`SystemExit` attempts remain charged and aborted before interruption propagates. Dynamic localhost GDB ports replace fixed-port dependence. See [Step 15B's contract](../development/evaluation.md) and [benchmark build documentation](../../firmware/benchmarks/cortex_m/README.md).
- **Commits:** [Step 15A `e03ff47`](https://github.com/mtalhak003/FIRMAVEX/commit/e03ff47f0f739517ae6c1b5c9db958ca756d7c8e), [Step 15B `944bdb5`](https://github.com/mtalhak003/FIRMAVEX/commit/944bdb52867f12e0004959a45d33febf8be1526c).
- **Validation and failures — retained documentation:** Compiler/output-safety, oracle, runtime-integrity and evaluator tests are committed. Step 15B documents exhaustive host-oracle checks over the finite domains and 52 defined QEMU v2 trials; those are historical documented assertions, not executions rerun by this audit. No aggregate passing-suite count is asserted here.
- **Limitations and next step:** The Python information boundary is cooperative, not adversarial isolation; public held-out fixture sources are inspectable. Toolchain/layout dependence, fresh-process startup and port handoff remain limitations. The next milestones standardized strategy execution and experiment records.

### 2026-10-07 — Steps 16A–16E: strategies, experiment records and frozen baselines

- **Objective and implementation — verified Git/history documents:** Add the common `SearchStrategy` lifecycle/runner, deterministic last-position-fastest enumeration, seeded uniform random sampling without replacement, immutable single-experiment records and campaign/protocol summaries.
- **Recorded decisions:** Strategies use only public immutable records; evaluator admission/accounting remains authoritative. Enumerative ordering is feedback-independent and O(width); random uses private seeded lazy Fisher–Yates state. `standard_baseline_protocol` freezes one enumerative run plus random seeds 0–9, preserving order and official serialization. See [strategy contract](../development/strategies.md), [experiment records](../development/experiments.md) and [baseline protocol](../development/evaluation-protocol.md).
- **Commits:** [16A `26d0e7c`](https://github.com/mtalhak003/FIRMAVEX/commit/26d0e7c6aeb2e1289b01cb51849c49e9244773ad), [16B `0694e99`](https://github.com/mtalhak003/FIRMAVEX/commit/0694e99dd46d477881c537ea697999e692f917e1), [16C `aeede4d`](https://github.com/mtalhak003/FIRMAVEX/commit/aeede4d2475c81120c9afe74493fe2bd77c391f5), [16D `ebeb9fa`](https://github.com/mtalhak003/FIRMAVEX/commit/ebeb9faac1491065b9fef593b40115d4758f7af5), [16E `e64d036`](https://github.com/mtalhak003/FIRMAVEX/commit/e64d036476ca2b8607b1dc050f695e6000364f02).
- **Validation and failures:** Dedicated strategy, experiment and protocol tests are committed, including replay/order/uniqueness, invalid-output and abort/censoring contracts. No independently retained aggregate test transcript was reviewed here. The records preserve infrastructure aborts and invalid outputs rather than treating them as ordinary non-discoveries.
- **Limitations and next step:** Conditional discovery costs must accompany discovery rates; a censored run is not assigned an invented first-failure index. These milestones establish framework and methodology, not strategy-performance results. Step 17 adds runtime feedback and a guided participant separately.

### 2026-10-08 — Steps 17A–17B: bounded runtime signatures and feedback-guided search

- **Objective and implementation — verified Git/history documents:** Add an immutable execution signature from an ordered bounded guest-PC prefix, then a deterministic feedback-guided strategy using signature novelty, a bounded FIFO parent archive, coordinate mutation and sparse random fallback.
- **Recorded decisions:** Versioned SHA-256 framing includes ordered uint32 PCs and a truncation marker; the completion PC is excluded, and exactly 4,096 samples immediately followed by completion is untruncated. The signature is an equality label, not distance, coverage or AI guidance. The strategy-facing API does not expose source, oracle, partition or administrator-diagnostic data; this remains a cooperative information boundary, not adversarial isolation. Baseline behavior and official serialization remain unchanged. See [signature semantics](../development/runtime-signature.md) and [guided algorithm](../development/guided-search.md).
- **Commits:** [17A `4449f6f`](https://github.com/mtalhak003/FIRMAVEX/commit/4449f6f870e695b911a742405cd44a7acce5a144), [17B `d62cc71`](https://github.com/mtalhak003/FIRMAVEX/commit/d62cc715d82cf26359dc34ae96c48749bdb43403).
- **Validation and failures — retained documentation:** Step 17A records 85 focused tests and three fresh QEMU trials proving controlled safe-input replay/differentiation. Step 17B records tests for causal feedback changes, deterministic replay and finite-domain progress, plus a two-observation real Cortex-M integration. These are historical documentation, not reruns or comparative campaigns.
- **Documentation clarification — Batch 30:** the original signature page described reaching the cap too broadly. Its collection paragraph now matches the already-committed collector and boundary tests: 4,096 samples immediately followed by completion is untruncated; execution beyond the sampled prefix is truncated. Neither code nor historical results changed.
- **Limitations and next step:** Single-stepping adds cost; identical paths with different data can share signatures and behavior beyond the prefix is invisible. No novelty, AI, hardware or superiority claim follows. The next step freezes a controlled comparison protocol.

### 2026-10-08 — Step 18A: controlled three-strategy protocol

- **Objective and implementation — verified Git/history documents:** Add `controlled_cortex_m_v1`, separate from the standard baseline: all eight v2 fixtures (six development/two held out), 256 evaluator attempts per run, enumerative once, random seeds 0–9 and guided seeds 0–9 with settings 32/8. This yields 21 runs/fixture and 168 overall; development alone has 126 runs/32,256 maximum charged attempts.
- **Recorded decisions:** Freeze configuration/ordering, reject guided-default drift and keep partitions administrative. Preserve infrastructure aborts and right-censored non-discoveries. The retained immutable expansion prevents an already-constructed preset silently adopting changed defaults. See [controlled protocol](../experiments/controlled-evaluation-v1.md).
- **Commit:** [18A `d14ca90`](https://github.com/mtalhak003/FIRMAVEX/commit/d14ca9079a5d3465711e5c7cd95ba448a3da58db).
- **Validation and failures:** Dedicated controlled-protocol tests are committed. The document explicitly records a severe floor effect: the cap guarantees no enumerative discoveries across these fixtures; the earliest is at attempt 3,328. No aggregate passing-suite count or full-campaign result is inferred here.
- **Limitations and next step:** Equal attempt budgets are not equal effectiveness across search orders; this preset alone cannot support general superiority. A higher-budget sensitivity study would need separate predeclaration. Step 18B measured runtime feasibility without changing the frozen settings.

### 2026-10-08 — Step 18B: bounded real-firmware feasibility and provenance

- **Objective and implementation — verified Git/history documents:** Add opt-in provenance capture, a predeclared 12-attempt real QEMU/GDB pilot and separate timing/reproducibility reporting; harden observable file/Git races, synthetic/real labels, partition/vector checks and final-inspection failure handling.
- **Recorded decisions:** Reject inconsistent capture while explicitly reporting non-atomic snapshots; private administrative provenance is separate from public research artifacts. Synthetic observations cannot be relabelled as real firmware, and a failed final inspection cannot count as fully verified completion. See [runtime feasibility](../experiments/runtime-feasibility.md).
- **Commit:** [18B `24c53e2`](https://github.com/mtalhak003/FIRMAVEX/commit/24c53e2a917548b3bbb3b82191783adcc7fe1325).
- **Validation — retained documentation:** The original pilot reports 12 successful admitted attempts (six prescribed safe, six prescribed triggered), zero timeouts/infrastructure/cleanup failures and mean 0.950239351 seconds per attempt. After hardening, the document records 103 focused tests and 978 complete-suite tests passed without failures/skips. Raw external pilot archives were not re-inspected in this history audit.
- **Limitations and next step:** Prescribed triggers are not search discoveries, and extrapolated campaign costs are estimates. No strategy ranking follows from the pilot. Reliable interruption/recovery becomes the next prerequisite.

### 2026-10-09 — Step 18C: durable campaign execution and recovery

- **Objective and implementation — verified Git/history documents:** Add a versioned, checksummed administrator journal, ordered completed-prefix persistence, fresh attempt ownership, explicit experiment-boundary restart authorization, context compatibility, record codec and recovery-history export.
- **Recorded decisions:** Preserve official experiment schemas, evaluator accounting and frozen protocol. Completed experiments are not rerun; abandoned/unknown partial work remains disclosed. Interruption is propagated after truthful accounting and cleanup. Cooperative POSIX locking, file synchronization and replacement do not imply universal crash durability. See [campaign recovery](../experiments/campaign-recovery.md).
- **Commit:** [18C / current research checkpoint `4cdedd2`](https://github.com/mtalhak003/FIRMAVEX/commit/4cdedd23997aa3455585512f03bbe69b179ad887).
- **Validation — retained documentation:** Final targeted suites recorded 514 passed; the complete suite recorded 1,365 passed with no failures/skips. The document states that no controlled campaign or new pilot was run for this milestone. These historical totals were not rerun by this audit.
- **Limitations and next step:** POSIX advisory locks are cooperative; unsupported directory synchronization and unknown interrupted accounting remain explicit. Selective restart can bias comparisons, and recovery does not repair the enumerative floor effect. Step 19 concerns separately authorized development-only campaign execution and analysis.

### Step 19 follow-on — local development campaign and preliminary analysis (dates not established here)

- **Objective and implementation — user/conversation-reported:** Prepare portable administrative launch/analysis tools for local Ubuntu WSL, six development ELF builds, local tool/artifact provenance and durable execution of the unchanged 126-experiment plan at research checkpoint `4cdedd2`. External preparation packages and local campaign archives are not versioned milestones established by the commits inspected here.
- **Recorded research requirements:** Keep held-out work separate; preserve all seeds, budgets, strategy settings, journal accounting and original evidence. Local firmware/toolchain provenance must not be replaced with cloud builds. Read-only analysis outputs remain separate from original archives and backups.
- **Evidence/date gap:** The conversation reports completed preliminary journal-derived analysis, but no actual Step 19 journal, original execution archive, analysis tables or local WSL files were inspected in this audit. The execution/completion date and numerical comparative findings therefore remain unestablished here; the research-code anchor is the October 9 `4cdedd2` checkpoint, not proof of campaign timing.
- **Known reported failure:** Execution verification remained **FAILED**, with supplementary evidence missing at zero-based position **7** (`multi_variable`, random seed **6**). Results were restricted to preliminary, journal-derived observations; no missing evidence may be fabricated. This is a different archive and question from the later user-reported PASSED Batch 27 Windows ZIP verification.
- **Limitations and next step:** Preserve the evidence gap, censoring/replication limitations and charged-attempt terminology. No held-out, hardware, statistical-significance, AI-guidance or general-superiority claim is supported. Research-paper work was subsequently paused for desktop product development; original research data and protocol remain preserved.

## Desktop and backend foundation

### 2026-10-11 — Batch 1: supervised ARM product foundation

- **Objective / changes (Git and recorded implementation):** add an installable CLI/product namespace, strict compatible Cortex-M3 ELF/project contract, fresh QEMU/GDB observations, a versioned supervised worker, SQLite evidence, bounded replay/export and explicit recovery/restart. [Implementation d0a42c79](https://github.com/mtalhak003/FIRMAVEX/commit/d0a42c79fd20172184135d1ccf6d2ab8907a7c69).
- **Recorded decision:** keep `firmavex.product` separate from the canonical `src.firmavex` research engine; reuse its strategies, evaluator-owned accounting and signature semantics. Inputs are injected after readiness and completion remains mandatory. [Batch 1 architecture and evidence](validation.md).
- **Validation (historically recorded, not rerun here):** 397 product tests and 1,762 complete-suite tests passed, with no failures/skips. The installed-wheel example found `[2, 1]` at charged attempt 10 and replayed it 3/3 times; 13 retained receipts and 26 reaped child processes are documented.
- **Limit / next at checkpoint:** Linux example execution only; Windows dispatch gated, macOS/WSL native execution unverified. No arbitrary MCU/BIN/hardware or hostile-workload sandbox. Add the GUI and independently qualify host supervision.

### 2026-10-12 — Batch 2: responsive desktop and portable host supervision

- **Objective / changes (Git):** add PySide6 project/configuration, background filesystem work, live progress/cancellation, results, replay/export and read-only history/recovery. [Implementation 406dfe0f](https://github.com/mtalhak003/FIRMAVEX/commit/406dfe0f3e1e26689869951e69b4b01ba486b119); [validated checkpoint 06e6c241](https://github.com/mtalhak003/FIRMAVEX/commit/06e6c241252096d258ffbd627798928d72b6bdc4).
- **Recorded decision / failure resolution:** immutable command snapshots prevent later GUI edits from changing admitted runs; original Windows path/handle metadata must agree. Repairs retain UTF-8 and byte-integrity checks instead of accepting inconsistent `stat`/`fstat` observations. [Batch 2 validation](batch2-validation.md).
- **Validation (recorded local and CI):** final local suite 1,911 passed, 4 native-Windows skips. Historical CI [38255127322](https://github.com/mtalhak003/FIRMAVEX/actions/runs/38255127322) is recorded as passing all six OS/Python jobs plus Ubuntu real-firmware regression at `84c0561f`. Earlier Batch 1 run `38166140242` failed; its inaccessible detailed logs were not replaced by a passing local reproduction.
- **Limit / next at checkpoint:** host GUI/ownership passes did not qualify native Windows/macOS ARM execution or installers. Keep those gates until actual firmware paths pass.

### 2026-10-12 — Batch 3: native packaging, runtime profiles and command-channel repair

- **Objective / changes (Git):** add distribution candidates and verified runtime-pack management in [1bc188e1](https://github.com/mtalhak003/FIRMAVEX/commit/1bc188e18c6c5d12093970968430526c10912aaa); admit only the independently tested exact Windows runtime in [32515bad](https://github.com/mtalhak003/FIRMAVEX/commit/32515bad177dfecbb02987e3608e46ea45b3fc5e).
- **Recorded decision / failures:** qualify an exact version/hash/platform combination, not tool availability alone. A vanished procfs entry is accepted only for ENOENT/ESRCH. Supervised GDB probes had inherited command stdin; [bb77217d](https://github.com/mtalhak003/FIRMAVEX/commit/bb77217d6d254d3c231723213f3b895a4ad4372c) supplies DEVNULL without relaxing timeouts. [Detailed validation](batch3-validation.md).
- **Validation (recorded):** local final suite 1,967 passed, 4 skips. CI [38282319695](https://github.com/mtalhak003/FIRMAVEX/actions/runs/38282319695) records five passing package/native jobs, including actual Windows source/Qt/frozen ARM and Apple Silicon example paths; [38282319967](https://github.com/mtalhak003/FIRMAVEX/actions/runs/38282319967) records seven passing regression jobs. [Documentation checkpoint 4a1b24f4](https://github.com/mtalhak003/FIRMAVEX/commit/4a1b24f419b822d931f0f6deee516fe629d4bb63).
- **Limit / next at checkpoint:** unsigned/unnotarized candidates and narrow example qualification only. Historical ARM-only macOS passes do not qualify the later unified resource contract. Qualify setup and compiler-free installed journeys next.

### 2026-10-13 — Batch 4: compiler-free first launch and managed runtime generations

- **Objective / changes (Git):** first-launch wizard, verified embedded MIT example, explicit Windows vendor-install consent, checksum-pinned bootstrap/signed packages, inventoried runtime generations, repair/rollback and windowed packaging. [Implementation e20bf759](https://github.com/mtalhak003/FIRMAVEX/commit/e20bf759040d5cdc300c1a82dd25717efb1ced99); [final code 11b93dca](https://github.com/mtalhak003/FIRMAVEX/commit/11b93dcab5726e372b5ce3eb2c741a7f817cfc04); [record 78f06221](https://github.com/mtalhak003/FIRMAVEX/commit/78f062217775c5e0325c7c5de973a62ba4292a7c).
- **Recorded decision / failures:** obtain publisher runtimes separately rather than silently redistribute them; keep old verified generations. Repairs covered CRLF source identities, worker-name case, vendor snapshot limits/cleanup, Qt shutdown and redundant validation. [Batch 4 record](batch4.md).
- **Validation (recorded):** local complete suite 2,022 passed, 4 skips. The document records passing regression [38414421922](https://github.com/mtalhak003/FIRMAVEX/actions/runs/38414421922), distribution [38414422195](https://github.com/mtalhak003/FIRMAVEX/actions/runs/38414422195), and beta setup [38414422220](https://github.com/mtalhak003/FIRMAVEX/actions/runs/38414422220) at `11b93dca`, including compiler-free native workflows and cleanup.
- **Limit / next at checkpoint:** rolling package feeds are not immutable dependency closure. Reinstall is not proof of every cross-version upgrade; signing, consumer acceptance, legal/source audit and WSLg remain open.

### 2026-10-14 — Batch 5: independent RV32 and HDL backends

- **Objective / changes (Git):** introduce versioned target/capability/backend contracts independent of Qt and add real QEMU RV32IM `virt` and single-file Icarus Verilog testbench execution. [Foundation a9810669](https://github.com/mtalhak003/FIRMAVEX/commit/a9810669277dad8f531f2410f40c4638d610b0f7); [ARM accounting preservation d49a85eb](https://github.com/mtalhak003/FIRMAVEX/commit/d49a85ebbefc53f76564fa5d2ae7f8e80ffc4632).
- **Recorded decision:** capabilities distinguish search, symbol observations and HDL assertions; the ARM adapter delegates to existing product services and preserves authoritative outcomes. No C++ rewrite was justified by measured administration costs. [Backend contracts and measurements](universal-backends.md).
- **Validation (recorded Linux pilot):** RV32 safe/triggering observations took 0.3159/0.3191 seconds and HDL pass 0.1282 seconds, including probes/startup/cleanup. These single observations are not comparative throughput or strategy results. Test evidence must remain scoped to the named example and host.
- **Limit / next at checkpoint:** no native Windows/macOS qualification for new backends at that point; no RISC-V signatures/search, VHDL, physical FPGA or remote service. Integrate GUI/frozen launchers and independently qualify each platform.

### 2026-10-14 — Batch 6: unified desktop, trusted execution and Windows repair

- **Objective / changes (Git):** integrate ARM/RV32/Verilog controls, trusted-workload admission, frozen launchers, persistence/reopening and exports in [c8478ce6](https://github.com/mtalhak003/FIRMAVEX/commit/c8478ce65af073e817994643afc885bd8a2a8f98). [Unified desktop record](unified-desktop.md).
- **Recorded decision / failures:** OS process ownership and resource limits are defense in depth, not a hostile-input sandbox. Failed run [38548476770](https://github.com/mtalhak003/FIRMAVEX/actions/runs/38548476770) exposed Windows zero link counts/deferred timestamp visibility; uncached no-follow metadata and byte rereads preserve fail-closed validation. HDL transport accepts LF/CRLF while retaining exactly-one-marker validation. [Repair checkpoint 993a506e](https://github.com/mtalhak003/FIRMAVEX/commit/993a506e4c082645d1a48644670aa9a2a4c78fe2).
- **Validation (recorded CI):** [38546993532](https://github.com/mtalhak003/FIRMAVEX/actions/runs/38546993532) records Ubuntu source/frozen/installed ARM/RV32/HDL example passes. The exact Windows RV32/HDL catalog identifies [38590752705/job/115944662408](https://github.com/mtalhak003/FIRMAVEX/actions/runs/38590752705/job/115944662408) at `0d3011ab` and scopes qualification to source/frozen/installed examples, replay, cancellation, cleanup and export.
- **Limit / next at checkpoint:** only matching runtime hashes gain those historical scopes; no arbitrary workloads or current rolling-runtime approval. macOS remained blocked and required a separately defensible memory boundary.

### 2026-10-14 — macOS resource-admission failure retained, preview policy recorded

- **Objective / changes (Git):** investigate Apple Silicon `RLIMIT_AS` admission with bounded native probes in [8ab7f41d](https://github.com/mtalhak003/FIRMAVEX/commit/8ab7f41d253f95e397a9b45eb178ebe4b963ecd3); retain complete findings in [0d3011ab](https://github.com/mtalhak003/FIRMAVEX/commit/0d3011abbe2f6b9b1b758d067ad7bb566f81ac66).
- **Recorded decision:** do not enlarge/disable the resource cap or substitute a polling sampler as equivalent enforcement. [Kernel/source and alternative analysis](macos-memory-admission.md) distinguishes virtual mappings from resident RAM and requires independent native enforcement evidence.
- **Validation (recorded native diagnostic):** [38590177869/job/115942649651](https://github.com/mtalhak003/FIRMAVEX/actions/runs/38590177869/job/115942649651) records small-C virtual mappings around 420 GB with resident memory around 1 MiB; AS admission still returned EINVAL. Mach footprint and memorystatus attempts failed with KERN_NO_ACCESS/EPERM. These were zero-firmware OS probes, not successful enforcement qualification.
- **Limit / next:** macOS Apple Silicon unified native execution stays unsupported/desktop preview; earlier ARM-only passes do not close this contract. A privileged helper, VM or alternate hard boundary needs separate design and native qualification; Windows/Ubuntu controls are not weakened.

### 2026-10-14–17 — Batch 7: local interface and Windows CI stall diagnosis

- **Objective / changes (Git):** readable summaries and an asynchronous, versioned local stdio interface over the existing Supervisor in [9b519184](https://github.com/mtalhak003/FIRMAVEX/commit/9b51918452eeb6f7e84585cb2fac6dea4c7bb2eb); exact Windows runtime discovery qualification recorded in [ac8e0723](https://github.com/mtalhak003/FIRMAVEX/commit/ac8e07233241eb294e2f6aa07216624b78ebb771). [Local contract](local-worker-interface.md).
- **Recorded decision:** retain one execution path, ephemeral bounded sessions and explicit trusted inputs; a local pipe/UUID is not remote authentication or a durable service. No public endpoint is added.
- **Failure / resolution (recorded):** Windows product jobs stalled before later packaging. Bounded per-test/collection/shutdown diagnostics and owned output files were added from [18e9cc5c](https://github.com/mtalhak003/FIRMAVEX/commit/18e9cc5c98ca8f28887f0d31347c0ddbb2fcf837). [1793d9ab](https://github.com/mtalhak003/FIRMAVEX/commit/1793d9abbacd84db582a0c81a9df999ef52be21a) bounded pytest IDs: a 1,048,659-character node ID had entered `PYTEST_CURRENT_TEST` and exceeded Windows limits. Payload/assertions and job budgets were retained. [Diagnostic evidence and limits](ci-diagnostics.md).
- **Evidence limit / next:** the original raw exception was not recoverable from the truncated annotation; later native outcomes must be checked at their own SHA. Missing or interrupted JUnit is not success. Preserve Windows/Ubuntu scope and macOS preview policy; remote authorization/isolation/persistence remain design work.

### 2026-10-17 — Batches 8–9: preview integrity, inventories and locked build inputs

- **Objective / changes (Git):** [b55b0dc2](https://github.com/mtalhak003/FIRMAVEX/commit/b55b0dc276189c88ead2f7c947a51f9d59ed5901) adds hash-bound release bundles and scoped Python SPDX inventory; [9d5b48b4](https://github.com/mtalhak003/FIRMAVEX/commit/9d5b48b4fd9df666c18ff884f7acdedb9579db7a) adds immutable action/build inputs and actual collected-file inventory, with portability repairs through [19cd4573](https://github.com/mtalhak003/FIRMAVEX/commit/19cd45736337243c64a2298285781a27499981fa).
- **Recorded decision:** integrity sidecars and build lineage do not establish publisher authenticity, complete native composition or legal clearance. Observable-race checks report `atomic=false`; unknown owners/licenses remain unresolved. [Batch 8 scope](batch8-release-readiness.md); [Batch 9 hardening](batch9-public-beta-hardening.md).
- **Validation (recorded local):** Batch 8 documented a frozen Linux ARM example in an externally denied network namespace, with search attempt 10 and three replay attempts, plus independent SPDX validation with zero issues. Batch 9 documented 44 focused checks and a fresh frozen ARM/RV32/HDL/cancellation/export journey. These are example/mechanism observations, not a hostile-workload sandbox or new current-commit CI claim.
- **Limit / next:** unsigned/unnotarized artifacts, unresolved native licenses/source, consumer acceptance and distinct-version lifecycle proof remain blockers. Fixed namespace checks lacked delegated aggregate quotas/VM isolation and did not authorize hostile workloads.

### 2026-10-17 — Batch 10: native ownership evidence and genuine installer transitions

- **Objective / changes (Git):** component-level byte lineage, bounded payload inspection, genuine baseline/candidate installer comparison, detached artifact signatures and fail-closed release approval in [bba2958d](https://github.com/mtalhak003/FIRMAVEX/commit/bba2958dc9260dd64c8fde802131f7cb7aa76070). Baseline installer revision is `19cd4573`, not a renamed copy of the candidate. [Batch 10 design/evidence](batch10-release-blockers.md).
- **Recorded decision / failure resolution:** Inno's initial uninstaller can exit before descendants finish removal. [b56400e4](https://github.com/mtalhak003/FIRMAVEX/commit/b56400e48f6f2025435ef70e17a794a0c652d779) waits for the entire owned tree before accepting removal or moving to another transition. Offline Ed25519 identity signatures remain distinct from Authenticode/notarization.
- **Validation (recorded partial CI):** hosted assessment [39049249940](https://github.com/mtalhak003/FIRMAVEX/actions/runs/39049249940) observed CPU throttling, process-count denial and kernel memory OOM, but Bubblewrap loopback setup failed with `Operation not permitted`; cleanup was retained. Installer workflow definitions alone are not evidence of every transition passing.
- **Limit / next:** component ownership/source review, actual signing, consumer acceptance and aggregate isolation remain open. Do not turn a successful packaging/native job into approval or conceal the failed namespace stage.

### 2026-10-17–20 — Batch 11: signed review evidence and host-policy diagnostics

- **Objective / changes (Git):** retained unresolved component diagnostics at [d9e3877f](https://github.com/mtalhak003/FIRMAVEX/commit/d9e3877fbe71489a60640855ce9994c41e852b35), followed by byte-bound notices/review attestations and restored qualification workflows in [7965ac72](https://github.com/mtalhak003/FIRMAVEX/commit/7965ac72907054130ca0e31fa56fdcdf71819744). [Batch 11 protocol and follow-up](batch11-release-evidence.md).
- **Recorded decision:** an independently provisioned reviewer policy authorizes exact checks over an exact manifest; a review signature cannot sign an installer, authenticate its substantive conclusions or override mandatory ownership/signing gates. Unknown file owners are not guessed from filenames or TOC lineage.
- **Validation / failures (recorded):** local product selection 750 passed, 4 skipped; final targeted attestation/consistency/cleanup selection 31 passed. CI [39303862810](https://github.com/mtalhak003/FIRMAVEX/actions/runs/39303862810) retained AppArmor `unprivileged_userns` denials for `setpcap`/`net_admin`. [39303862786](https://github.com/mtalhak003/FIRMAVEX/actions/runs/39303862786) retained positive quota observations but failed loopback setup. [72fe794e](https://github.com/mtalhak003/FIRMAVEX/commit/72fe794ec391f85ca432ac75110c627a5e267289) explicitly closes the Python 3.14 buffered-write fixture so destructor errors cannot falsely pass a file-limit test; production caps are unchanged. Subsequent Windows installer diagnostics include [15661b56](https://github.com/mtalhak003/FIRMAVEX/commit/15661b560f4bfb357b38f886b6efc85866984bd6).
- **Limit / next:** authentic external reviewer/signing inputs, complete native component/source evidence, standard-user/offline/low-disk consumer trials and hostile-workload isolation remain unresolved. No private trial evidence is needed or consulted to record these gaps.

## Product workflow and evidence review

### 2026-10-21 — Compiler/reproduction diagnostics and original Windows process identity

- **Objective and implementation (Git/source facts):** expose bounded Verilog compiler diagnostics and understandable ARM reproduction summaries; verify child termination with original Windows handles rather than numeric PID/exit-code assumptions. Commits: [0ddb41b](https://github.com/mtalhak003/FIRMAVEX/commit/0ddb41b10a2d1fe72001e5239527f9e1528d68ff), [b3c4e01](https://github.com/mtalhak003/FIRMAVEX/commit/b3c4e014147978b33fcaf6d6ee36442eb8eea26a), [b967c1b](https://github.com/mtalhak003/FIRMAVEX/commit/b967c1ba2ca07fe337619e75c47c191af186c20d).
- **Recorded decisions/evidence:** those commits add pure, Qt and native test assertions; [Batch 17's qualification notes](batch17-custom-workflow.md#qualification-and-limitations) retain the original-handle requirement. No numerical test result for this grouped change was independently established in this audit.
- **Limits and next recorded work:** diagnostic rendering does not prove execution; numeric PID/259 alone remains insufficient cleanup proof. Subsequent shared-workspace work added explicit result context and read-only navigation.

### 2026-10-21 — Batches 12–13: guided workspace and read-only history

- **Objective and implementation (Git/source facts):** explain disabled actions, separate administrative operation output from selected execution evidence, add bounded recent-project shortcuts, explicit history opening and saved-run comparison. Commits: [06405c9](https://github.com/mtalhak003/FIRMAVEX/commit/06405c959a27e8fd6b0dd287f6c877d65a0a6a82), [fa416e0](https://github.com/mtalhak003/FIRMAVEX/commit/fa416e0b838f5d8a98ffb7da030d1b89564826d6).
- **Recorded decisions/evidence:** [Batch 12](batch12-usability.md) and [Batch 13](batch13-review.md) reuse supervised inspection and existing formats, preserving trust/consent and selected results. They describe product/Qt coverage without a retained numerical result for this entry; no tests were rerun for this history audit.
- **Limits and next recorded work:** summaries are session observations, preferences are not an evidence ledger, and comparison is not replay or authenticity verification. Batch 14 next unified supported archive inspection while preserving scope distinctions.

### 2026-10-21 — Batch 14: scoped archive integrity and comparison

- **Objective and implementation (Git/source facts):** compare supported standalone ARM and shared ARM/RV32/Verilog archives, preserve unavailable fields and show explicit integrity scope. Commit: [0a3fca3](https://github.com/mtalhak003/FIRMAVEX/commit/0a3fca3a0a38319574d4e8e803bffc09dbb1d32a).
- **Recorded decisions/evidence:** [Batch 14](batch14-history.md) reuses established artifact/inventory verifiers; `verified` requires actual nonempty listed-artifact hash/size checks, not a recorded digest alone. No exact historical test count is retained in that document.
- **Limits and next recorded work:** listed shared-wrapper files do not establish nested ARM receipt validity; sequential checks are not atomic snapshots, authenticity or execution proof. The document explicitly proposes cancellable verification and finer progress as subsequent work.

### 2026-10-21 — Batches 15–16: cancellable verification and observation reports

- **Objective and implementation (Git/source facts):** add worker-owned verification progress/cancellation, preserve current evidence/logs, and record session/freshness provenance with bounded report export. Commits: [b082886](https://github.com/mtalhak003/FIRMAVEX/commit/b08288658037f86136d8afafcd2e22bf8c85277b), [0a097c8](https://github.com/mtalhak003/FIRMAVEX/commit/0a097c89201d3949d238a928fe714860166dbc30), plus [34e3c5e](https://github.com/mtalhak003/FIRMAVEX/commit/34e3c5e9f0e13d4dbbb0be9c76ba033fe39b745d) rejecting report destinations through path aliases.
- **Recorded decisions/evidence:** [Batch 15](batch15-verification.md) keeps verification in the supervisor, retains partial observations on interruption and fails on final consistency errors. [Batch 16](batch16-verification-reporting.md) separates historical hashes from explicit metadata-only change checks and creates reports outside original archives. The documents' historical matrix-success statements are recorded claims, not newly verified CI here; they provide no exact count for these grouped changes.
- **Limits and next recorded work:** reports are unsigned observations; metadata freshness does not rehash content or lock writers. Subsequent Batch 17 work captured reusable immutable custom-input configurations.

### 2026-10-22 — Batch 17: repeatable custom projects and revisions

- **Objective and implementation (Git/source facts):** preserve ARM project handoffs/new builds and introduce named RV32/Verilog input snapshots with explicit revision lineage and static preflight. Commits: [96ab00b](https://github.com/mtalhak003/FIRMAVEX/commit/96ab00b27b8720512f116ef8e1145a0d9599dda1) through [0b61e5a](https://github.com/mtalhak003/FIRMAVEX/commit/0b61e5a41d0c9ab07016fade67baf0af8f654b21).
- **Recorded decisions/evidence:** [Batch 17](batch17-custom-workflow.md) reuses the existing Request/Limits, managed ARM and constrained single-file HDL contracts, hashes/copies selected inputs before dispatch, and never grants consent through navigation. Pure, supervised, Qt and native fixture coverage is described; no numerical result is retained there.
- **Limits and next recorded work:** no arbitrary build system, recursive project index, archive migration or broader HDL support. macOS memory admission and Linux/release-evidence gaps remain; the document's next step is bounded failure diagnosis and identity-aware comparison.

### 2026-10-23 — Batch 18: bounded failure diagnosis

- **Objective and implementation (Git/source facts):** distinguish configured failure, infrastructure error, cancellation and unavailable evidence; add sanitized retained-log/VCD metadata inspection and identity-aware comparison. Commit: [ca8a30c](https://github.com/mtalhak003/FIRMAVEX/commit/ca8a30ca566043352e5d14ecde27760c36be6081).
- **Recorded decisions and validation (historical document):** [Batch 18](batch18-diagnosis.md#local-validation) records **1,153 passed, 13 skipped**, and a separate **266 passed** focused selection. Socket-denied sandbox runs were distinguished from host execution; existing policies were retained. Missing outcomes are not reconstructed from log text, and VCD inspection remains bounded metadata parsing.
- **Limits and next recorded work:** no waveform viewer, hardware equivalence or complete environmental reproduction is established. The report proposes explicit future-run provenance, implemented in Batch 19; these historical counts were not rerun in this audit.

### 2026-10-24 — Batch 19: explicit RV32/Verilog regression sets and provenance

- **Objective and implementation (Git/source facts):** save immutable 1–16-entry regression sets, execute explicitly consented entries in order, retain entry associations and link explicit reruns without rewriting prior results. Commit: [3d9ffcb](https://github.com/mtalhak003/FIRMAVEX/commit/3d9ffcb5cc0ef1c9b91796d7cab9a0835d389ec3).
- **Recorded decisions and validation (historical document):** [Batch 19](batch19-regression-workflows.md#validation-and-remaining-work) records **1,215 product/desktop passed, 7 skipped**; **215 backend passed, 9 skipped**; **256 focused passed**; and **3 native regression-workflow passed**. These overlapping selections are not additive. Infrastructure errors stop later admissions; no automatic retries/resume are added. The cited baseline Product run [40003710619](https://github.com/mtalhak003/FIRMAVEX/actions/runs/40003710619) concerns Batch 18, not proof of every subsequent Batch 19 change.
- **Limits and next recorded work:** ARM retains search/reproduction rather than these test sets. Host/tool declarations do not prove every dependency. Next recorded work is aggregate regression review/dashboard export.

### 2026-10-24 — Batch 20: regression reports and Windows failure repairs

- **Objective and implementation (Git/source facts):** add bounded regression dashboards, entry/artifact association checks and fresh-verification text reports; repair test-harness and native directory failures without relaxing admission. Commits: [c077ee7](https://github.com/mtalhak003/FIRMAVEX/commit/c077ee71cb093be55566ee478f530a92f65f38a0), [c7050f4](https://github.com/mtalhak003/FIRMAVEX/commit/c7050f40de2de36681cd4dc916fe5a4fe4a4752a), [d474fab](https://github.com/mtalhak003/FIRMAVEX/commit/d474fab63500e6a2e726caf77c207060efecaa55).
- **Recorded failures/decisions/evidence:** [Windows repair record](batch20-windows-repair.md) identifies a 131,073-byte pytest parameter ID exceeding Windows' environment-value limit, corrected with stable short IDs; it records Windows Python 3.11/3.12 success in [run 40022757709](https://github.com/mtalhak003/FIRMAVEX/actions/runs/40022757709). Separate RV32 and Verilog diagnostics identified `WinError 267` at 286-character native cwd paths. The repair uses an existing, validated same-directory short spelling, failing closed if unavailable; it creates no junction/evidence copy or security exception.
- **Recorded validation/limits/next:** [Batch 20](batch20-regression-review.md#baseline-and-validation) records separate **1,245 passed/7 skipped** product+desktop and **215 passed/9 skipped** backend selections. The repair document records **1,472 passed/16 skipped** locally before the path-correction commit; these are not a fresh post-correction Windows count. Aggregate integrity is not authentic execution; Batch 21 next audited native/user-visible journeys.

### 2026-10-24 — Batch 21: scoped product acceptance and four usability corrections

- **Objective and implementation (Git/source facts):** fix ARM new-project import selecting the wrong image, preserve individual evidence during regression administration, retain regression error/partial-session context, and reuse consistent padded-decimal/hex RV32 parsing. Commits: [bc55692](https://github.com/mtalhak003/FIRMAVEX/commit/bc556923b37f8d4641f95f820a89ac936afda60b), followed by [d8e071e](https://github.com/mtalhak003/FIRMAVEX/commit/d8e071ee370d5fad03b8a04958033a653e1a78aa) for path-identity/CI diagnostics.
- **Recorded evidence/failures:** [Batch 21](batch21-acceptance.md#resume-validation-2026-10-24) separates sandbox permission failures, an extracted-QEMU/module build mismatch repaired by matching publisher modules, and a baseline 300 ms timing failure left unchanged. Final separate selections recorded **1,270 product/desktop passed, 7 Windows-only skips**, including **13 native desktop tests**, and **224 backend passed, 9 skipped**. Its baseline CI links [40024230126](https://github.com/mtalhak003/FIRMAVEX/actions/runs/40024230126) and [40024229596](https://github.com/mtalhak003/FIRMAVEX/actions/runs/40024229596) apply to starting `d474fab`, not automatically to every later commit.
- **Limits and next recorded work:** programmatic native Qt journeys are not human accessibility/standard-user consumer acceptance; macOS memory, Linux isolation and release evidence remain unresolved. The report explicitly proposes discoverable retained-input verification for Batch 22.

### 2026-11-03 to 2026-11-06 — Bundled MPS2 regression and Batch 22 verification consistency

- **Objective and implementation (Git/source facts):** preserve the original bundled ARM image/linker and test the real `mps2-an385` startup/readiness/completion contract; align individual RV32/Verilog verification with regression retained-input checks. Commits: [f0e633c](https://github.com/mtalhak003/FIRMAVEX/commit/f0e633c44bd1cad6cb3a0f0f2b94f77a1de8f065) (Nov 3), [be5cdb9](https://github.com/mtalhak003/FIRMAVEX/commit/be5cdb97b8b7fba8bda6601d09866445d6eefc3d) (Nov 6).
- **Recorded decisions/evidence:** `test_actual_bundled_mps2_startup_and_behavior` adds four fresh-session scalar observations: `(2,1)`/`(2,0)` failure flags and separately initialized data, using existing executor/tool detection/cleanup. These assertions' presence is a source fact, not proof they ran in this audit. [Batch 22](batch22-verification-consistency.md#local-validation) records **138 focused passed/1 skipped** and **1,293 broader passed/17 skipped**, no failures/errors.
- **Limits and next recorded work:** retained input is opt-in; ARM wrappers do not silently traverse/reconcile nested receipt accounting. The recorded broader run lacked native RV32/Verilog tools, so it did not freshly qualify those journeys. Hash checks remain recorded-identity consistency, not authenticity. Windows runtime acquisition/qualification diagnostics became the next documented workstream.

## Windows candidate evidence and provenance

### 2026-11-07 — Batch 23A/C: diagnose runtime drift and preserve strict admission

- **Objective / implementation (Git/source):** retain sanitized expected/observed QEMU/GDB versions and hashes before private vendor cleanup. [23A `88ef1e1`](https://github.com/mtalhak003/FIRMAVEX/commit/88ef1e1f9f6dbb773f43dc30918fa6f9a16d16ef) preserves diagnostic contracts; [23C investigation](batch23-acquisition-investigation.md) records why rolling acquisition could not safely recreate the qualified older package set.
- **Recorded decision:** QEMU 11.1.3 is a different subject from the qualified 11.1.2 profile; GDB matching does not authorize the QEMU change. Missing immutable archives/dependencies cannot be repaired through a partial downgrade or weaker signatures. [Diagnostic contract](batch23-runtime-diagnostics.md).
- **Evidence / failures:** retained records attribute the mismatch to package 11.1.3-1/executable 11.1.3, while GDB 18.1 matched. This audit inspected the documents and code, not the original vendor-install artifact. A safe immutable old package closure was not established; no acquisition workaround was implemented.
- **Next recorded work / limits:** [candidate isolation `4d13cde`](https://github.com/mtalhak003/FIRMAVEX/commit/4d13cdea75df0cf6ca272430f412bcce7dbacac3) prepared a manual-only evidence workflow without changing production admission. [Runner-context fix `60d9e63`](https://github.com/mtalhak003/FIRMAVEX/commit/60d9e639a643e596860de75f8b5d014785c75d0d) corrected unsupported job-level `runner.temp` expressions; workflow acceptance alone did not qualify execution.

### 2026-11-08 — Batch 23D: candidate preflight, inventory and launcher repairs

- **Objective / changes (Git/source):** make isolated native evidence collection accept valid vendor layouts while keeping malformed/unsafe inputs rejected. Repairs cover [inherited signature policy `012adeb`](https://github.com/mtalhak003/FIRMAVEX/commit/012adeb1662bacf869bc48e38667061393a2f3a1), [case-sensitive package names `2e9a35f`](https://github.com/mtalhak003/FIRMAVEX/commit/2e9a35f7868560d09cc1426bb7d880cf9cdb9eb3), [closed vendor hardlink groups `2c1d335`](https://github.com/mtalhak003/FIRMAVEX/commit/2c1d335bdbccfa3eb8a340005d74d2c4f93f4272), [Python/module launcher `e27456c`](https://github.com/mtalhak003/FIRMAVEX/commit/e27456c297d6aacb4365005347b6afdf944f70bb), and [directory validation `237e9f6`](https://github.com/mtalhak003/FIRMAVEX/commit/237e9f64352d1aac7105f7461db5d76dacf57612).
- **Recorded decisions / failures:** only successful empty repository SigLevel inherits the global required/trusted policy; weak/failed queries still stop. All aliases in an accepted vendor hardlink group must remain inside the captured prefix; shared product checks are unchanged. Explicit setup-Python/module invocation avoids MSYS2 interpreter/direct-script import drift. Existing directories need directory validation, not a regular-file exception. [Candidate contract](batch23-runtime-candidate.md).
- **Validation:** source/tests retain focused regressions for each correction. Exact original logs and test totals for every failed attempt were not retrieved in this audit; implementation fixes do not prove every prior failure had the same cause. Later successful candidate evidence is recorded separately below.
- **Limits / next:** acquisition remains a signed rolling transaction, not an immutable distribution. Candidate-only source execution and production rejection do not qualify positive product paths, consumer acceptance or a new runtime profile.

### 2026-11-09 — Batches 24–26: candidate evidence review and offline verification

- **Objective / changes (Git/source):** [24 `0942b19`](https://github.com/mtalhak003/FIRMAVEX/commit/0942b199b9a8162854953ed29d47456e5bb59dca) classifies qualification gaps; [25 `8c4a6fa`](https://github.com/mtalhak003/FIRMAVEX/commit/8c4a6fa7d8611a93eb717b3231b84a6a5ff79dfe) adds bounded ZIP and signed-package verification; [26 `43f932a`](https://github.com/mtalhak003/FIRMAVEX/commit/43f932a2f8fa1c34762ae8088a427b328ee6fc54) links product rejection reports to identities and required native JUnit cases.
- **Recorded decisions:** distinguish archive consistency, publisher trust, complete DLL/package closure and promotion approval. Independently provisioned signing inputs must not come from the payload. Source/GUI/frozen rejection reports cannot be treated as positive execution. [24 gaps](batch24-qualification-gaps.md), [25 tooling](batch25-runtime-qualification.md), [26 readiness](batch26-promotion-readiness.md).
- **Evidence / failures:** public [source-stage run 42505041359](https://github.com/mtalhak003/FIRMAVEX/actions/runs/42505041359) succeeded at `237e9f6`; a fresh public-page check in this audit confirms the overall conclusion, not original receipt contents. Historical artifact IDs differed across requested/listed metadata; API downloads were forbidden, and missing bytes were not reconstructed. Batch 26 records 303 focused passed/5 skipped and 1,081 broader passed/21 skipped/27 deselected, not a new run here.
- **Limits / next:** actual signed archive closure, original-artifact review, full installed journeys and positive product execution remained open. Keep source/run/attempt/artifact identities bound before interpreting retained results.

### 2026-11-09 — Batch 27: installed lifecycle and normal product rejection

- **Objective / changes (Git/source):** [implementation `c42cdd0`](https://github.com/mtalhak003/FIRMAVEX/commit/c42cdd000dbd117dee558fd346aa8b653ac7bf3f) adds a private owned native installation lifecycle, console/GUI identity comparisons, installed worker/CLI rejection, startup smoke, same-package reinstall, sentinel preservation and awaited uninstall. ZIP validation links lifecycle/admission/frozen identities and the exact passed native test. [Scope and limits](batch27-qualification-closure.md).
- **Recorded decision:** refuse existing registered installations; keep binaries out of uploaded evidence roots; persist failures and preserve cancellation. No gate bypass enables candidate positive execution. Missing early uninstaller creation can leave a failed partial installation, never a successful cleanup claim.
- **Validation:** the historical local selections recorded 385 focused passed/6 skipped and 1,163 broader passed/22 skipped/27 deselected. [Run 42618949135](https://github.com/mtalhak003/FIRMAVEX/actions/runs/42618949135), attempt 1 at `c42cdd0`, subsequently passed the installed and earlier candidate checks; public job conclusions were inspected separately from its artifact. The user reports original artifact 13675538108 passed both verifier scopes with 19 receipts, 97 JUnit passed/10 skipped/zero failures/errors; original bytes/output remain independently unreviewed here. Full archive identity is preserved in the November 9 update below.
- **Limits / next:** this is rejection and narrow lifecycle evidence, not positive source/frozen/installed firmware qualification, distinct-version transition proof or real consumer acceptance. Freeze and authenticate complete runtime provenance before any separately authorized profile decision.

### 2026-11-09 — Batch 28: provenance controls and explicit readiness requirements

- **Objective / changes (Git/source):** [implementation `66fba9b`](https://github.com/mtalhak003/FIRMAVEX/commit/66fba9b9a339b300a57df0974487d675bdc9ea8c) adds read-only artifact-metadata binding and bounded static PE import auditing, with [repeatable original-ZIP procedure](batch28-artifact-verification.md), [runtime provenance workflow](batch28-runtime-provenance.md), [positive-execution proposal](batch28-positive-qualification-proposal.md) and [consumer checklist](batch28-consumer-windows-checklist.md).
- **Recorded decision:** required evidence stages fail closed; metadata/time consistency does not authenticate GitHub, and ordinary static imports do not establish complete Windows loader, package ownership or dynamic DLL closure. The unchanged production gate remains authoritative; qualification proposals do not execute or approve a new profile.
- **Validation / failures (historical record):** [readiness matrix](batch28-release-readiness.md) records 103 new-tool tests passed, 488 focused passed/6 skipped and 1,291 broader passed/26 skipped/31 deselected; overlapping selections are not additive. API `Forbidden` and publisher CONNECT HTTP 403 blocked original-archive/vendor acquisition; the later user-reported Windows ZIP pass is a separate evidence class, not an independent rerun of those blocked checks.
- **Limits / next:** authentic immutable signed packages/trust inputs, archive-to-installed ownership, native DLL behavior, notices/corresponding source, positive product journeys and standard-user/offline/accessibility/low-disk/recovery/signing acceptance remain unresolved. No production qualification or public-beta readiness is inferred.

## November 9, 2026 — Windows candidate evidence and release preparation

**CI observations.** Batch 27 native Windows [run 42618949135][run], attempt 1,
succeeded at `c42cdd000dbd117dee558fd346aa8b653ac7bf3f`. Successful checks included
ARM execution/resource behavior, source/GUI/frozen admission rejection, and the
installed-product lifecycle: installation, same-package reinstall, GUI startup,
external sentinel preservation and owned uninstall cleanup. These scoped checks
do not establish positive candidate product execution, distinct-version upgrades,
preservation of authoritative saved results or consumer-machine acceptance.

**User-reported artifact verification.** The user reports that the original
Batch 27 ZIP verifier **PASSED**, requiring both product-path and installed-path
checks: **19 receipts; 97 JUnit passed, 10 skipped, zero failures and zero errors**.
Artifact ID: `13675538108`. Original archive SHA-256:
`f66dd8611f9c149793114eaf9d3156118d93846bd96299e5cb00c7a91c793fd8`.
This result is user-reported; the original bytes and verifier output were not
independently reviewed in this Codex environment. Earlier retrieval limitations
remain historical observations, not a claim that the user's verification failed.

**Batch 28 delivery.** Commit
`66fba9b9a339b300a57df0974487d675bdc9ea8c` added read-only artifact-metadata
binding, bounded static PE import auditing, fail-closed provenance procedures,
a positive product-path qualification proposal and a consumer-Windows checklist.
Local validation recorded 488 focused tests passed with 6 skips, and 1,291 broader
regression/security tests passed with 26 skips and 31 deselections; neither
selection establishes native Windows qualification. See the
[Batch 28 readiness matrix](batch28-release-readiness.md) for scope and limitations.

**Remaining requirements.** Production qualification still requires authentic,
immutable signed packages and independent trust inputs; package/archive-to-installed
and native DLL closure; license/corresponding-source review; and separately
authorized positive source, frozen and installed product execution/reproduction/
export testing. Consumer acceptance still requires standard-user and enforced
offline operation, accessibility, low-disk/failure/recovery handling, real saved-data
preservation and release-signing review. QEMU 11.1.3 remains production-rejected;
no runtime approval or public-release readiness is claimed. Batch 29 has not begun.

[run]: https://github.com/mtalhak003/FIRMAVEX/actions/runs/42618949135

## 2026-11-10 — Batch 29: desktop project, readiness and export workflows

**Date basis:** execution/report date, November 10, 2026, UTC, from this development
session. This is a new implementation entry, not a retrospective completion-date
inference or a statement of work duration.

**Objective:** improve ordinary desktop project creation, firmware selection,
runtime feedback, cancellation states, saved-result navigation and report export
without changing execution contracts or runtime admission.

**Changes:** New Project clears the old project/result selection and asks before
discarding unsaved editor changes. A background static ELF check validates the
selected import image while distinguishing the open project's pinned image.
Recent-list reset recovers corrupt shortcut preferences without deleting projects.
Backend readiness persists visibly; cancellation remains visible despite late
progress, and terminal execution states preserve the recorded outcome. History
controls scroll and tab labels remain readable. Export feedback requires the
worker's successful response, matching destination and file/hash metadata; rejected
or malformed responses cannot leave an earlier export shown as successful. The
ARM workspace can explicitly open a confirmed export folder. See the
[operator and validation guide](batch29-desktop-workflows.md).

**Decisions and reasoning:** reuse the existing ELF validator, background project
task, supervised worker/export services and safe preference writer. Keep static
compatibility, tool availability and execution qualification distinct. Validate
export reply fields for truthful presentation; file hashing/writes remain service
responsibilities. Preserve exact error categories with bounded plain-text recovery
guidance. No evaluator, backend, protocol, runtime pin or admission changes.

**Commit references:** baseline
[`677bb7e94097ed9512be200ffb544350b4c4523e`](https://github.com/mtalhak003/FIRMAVEX/commit/677bb7e94097ed9512be200ffb544350b4c4523e);
implementation and five new test files
[`feb1fab8b65d3626a4389a2cc1424cd8f352d01f`](https://github.com/mtalhak003/FIRMAVEX/commit/feb1fab8b65d3626a4389a2cc1424cd8f352d01f).
This entry is a separate documentation follow-up to that implementation.

**Validation:** independently run on Linux x86_64, Python 3.12.14, PySide6 6.11.1,
pytest 9.1.1 and offscreen Qt. Exact commands, exclusions and skip reasons are in
the [validation section](batch29-desktop-workflows.md#validation-performed).
Overlapping selections are not additive.

| Claim | Result | Evidence class | Source and exact scope |
|---|---|---|---|
| New Batch 29 tests | PASS: 143 passed, no skips/failures/errors/deselections | Independently run local tests | Five `tests/desktop/test_batch29_*.py` files |
| Desktop and recent-project regressions | PASS within scope: 389 passed, 16 skipped | Independently run local tests | `tests/desktop tests/product/test_recents.py`; missing runtime/native platform cases skipped |
| Unfiltered application regression attempt | FAIL (environment): 2,079 passed, 106 skipped, 1 failed, 6 errors | Independently run local tests | Product/desktop/backend suites before final layout addition; missing ARM compiler causes the failure and setup errors |
| Final available-environment regressions | PASS within scope: 2,080 passed, 106 skipped, 6 deselected | Independently run local tests | Product/desktop/backend suites; one integration test excluded and six compiler-dependent cases deselected; not a complete-suite pass |
| Worker export round trips | PASS within synthetic-record scope | Independently run local tests | Real worker transport/Qt/files, synthetic saved inputs; hashes checked and source archives unchanged |
| Syntax, build inputs, workflow lint and whitespace | PASS within scope | Independently run local checks | Ten Python files; existing lock check; two relevant workflows via actionlint without unavailable ShellCheck; changed/additional files |
| Native Windows, macOS and firmware qualification of this revision | NOT PROVEN | Not run | Native hosts/runtime tools unavailable; no CI dispatch |

**Failures and resolutions:** initial new GUI tests exposed incorrect test-harness
assumptions about temporary Qt menu wrappers, wait predicates and signal-dictionary
identity. Tests now retain the menu owner, use bounded boolean/event waits and
compare record contents. Review also found stale export-success feedback on local
destination/start failures and insufficient confirmation of malformed worker
responses; implementation and regression tests address those cases. The unfiltered
ARM-tool failures remain disclosed and the existing tests remain unchanged.

**Limitations and blockers:** no ARM GCC, QEMU, ARM-capable GDB, RISC-V compiler or
Icarus here; no actual firmware execution is claimed. Linux offscreen UI and
synthetic archive tests do not establish Windows acceptance. Consumer usability,
installed/frozen journeys for this exact revision, accessibility, offline and
low-disk/recovery checks remain open. QEMU 11.1.3 remains production-rejected;
macOS remains preview-only. Prior provenance and signing blockers are unchanged.

**Next steps:** run equipped native regression/GUI checks for this revision, then
exercise project creation, real bounded execution, cancellation, saved-result
reopening and export through an installed application. Keep runtime qualification
and consumer acceptance separate from presentation improvements.

**Approval/traceability:** the user's Batch 29 task authorized implementation,
tests, commits and normal fast-forward delivery to `product/desktop-batch11`.
No CI dispatch, release or runtime-profile promotion was authorized. Main, frozen
research and protected private evidence remain outside this batch's work.

## 2026-11-11 — Batch 31: Windows-focused desktop regressions and transition fixes

**Date basis:** report/validation date, November 11, 2026, Asia/Karachi. The
implementation commit records the same local date. This resumed batch's report
does not assign all investigation or work to one day or imply elapsed effort.

**Objective:** exercise practical desktop failure/retry behavior, prepare native
Windows checks and close confirmed source-GUI defects while preserving admission,
evidence and backend execution contracts.

**Changes and reasoning:** new tests reproduced silent discard of unsaved edits
on Open/recent and stale result/export context after switching projects. The
desktop reuses a default-No discard confirmation for New, Open/recent and both
example entry points. Verification completes before the old editor/selection is
replaced. Successful project adoption clears prior result/export/progress
presentation without deleting files or resetting evaluator accounting.

Two new test files add 28 cases: real bundled-ELF import/static inspection at
multilingual/metacharacter paths; retry after invalid destinations, corrupt
preferences, synthetic runtime rejection, export/file-manager failure and
interrupted-state inspection; and six actual-Windows sharing/attributes/locking/
case-normalization cases. Native tests use real Win32 APIs and a second Python
process, and explicitly skip on other operating systems. Qt URL capture does not
launch or qualify Explorer. The [Windows procedure](batch31-windows-validation.md)
separates source host tests, admitted real ARM execution, frozen/installed paths
and manual consumer acceptance, with private outputs outside the checkout.

**Commit references:** baseline
[`bd875f22cc2604a7e397166177cd82c6e81bc07f`](https://github.com/mtalhak003/FIRMAVEX/commit/bd875f22cc2604a7e397166177cd82c6e81bc07f);
implementation and regression tests
[`31037ac904ed0affb1e3359781d40ebd546fc56d`](https://github.com/mtalhak003/FIRMAVEX/commit/31037ac904ed0affb1e3359781d40ebd546fc56d).
This documentation follows that implementation as a separate commit.

**Validation:** independently run on Linux x86_64, Python 3.12.14, PySide6 6.11.1,
pytest 9.1.1, with `QT_QPA_PLATFORM=offscreen`. Exact commands/exclusions are in
the [local validation record](batch31-windows-validation.md#validation-performed-in-this-development-environment).
Overlapping selections are not additive.

| Claim | Result | Evidence class | Scope |
|---|---|---|---|
| Existing Batch 29 baseline | PASS: 143 passed | Independently run local tests | Five existing test files before fixes |
| New regressions after fixes | PASS within scope: 22 passed, 6 skipped | Independently run local tests | Real Qt/temporary filesystem and explicit synthetic feedback; Windows-only cases skipped |
| Desktop/recent regressions | PASS within scope: 411 passed, 22 skipped | Independently run local tests | Existing runtime/native skips plus six new Windows skips |
| Unfiltered application tests | FAIL (environment): 2,102 passed, 112 skipped, 1 failed, 6 errors | Independently run local tests | ARM compiler unavailable; existing assertions retained |
| Available-environment regressions | PASS within scope: 2,102 passed, 112 skipped, 6 deselected | Independently run local tests | Product/desktop/backend suites; one integration test excluded and six runtime cases deselected; no full-suite pass claimed |
| Syntax, lock versions, workflow lint and whitespace | PASS within scope | Independently run local checks | Three Python files and existing workflow/build inputs; ShellCheck unavailable |
| Native Windows source/frozen/installed behavior at this revision | NOT PROVEN | Not run | Linux host; no Windows runner, runtime tools or PowerShell available; no CI dispatch |

**Failures and resolutions:** three initial targeted tests failed before repair,
demonstrating missing discard confirmation and stale selection. Those journeys
now pass alongside their failure/retry cases. The unfiltered missing-ARM-tool
failure and six setup errors remain visible; explicit local exclusions do not
weaken the tests or qualification policy.

**Limitations and next steps:** execute the new host tests and unchanged
required-runtime tests on native Windows using the exact reviewed revision and
admitted runtime. Keep QEMU 11.1.3 production-rejected. Obtain matching native
frozen/installed builds, then test visible GUI, actual Explorer opening,
standard-user ACLs, offline behavior, accessibility, low-disk/recovery and
data-preserving lifecycle transitions. The targeted discard guard does not
cover Quit or every configuration handoff; do not describe it as universal
unsaved-edit protection. Host CI selection already includes `tests/desktop`;
neither its definition nor old successful runs prove these new native cases ran.

**Approval/traceability:** the user authorized Batch 31 implementation, testing
and normal fast-forward delivery to the development branch. No workflow dispatch,
installer release, runtime promotion, main change or private-evidence access was
authorized or performed.

## 2026-11-12 — Batch 31 Windows regression repair: oversized test identity

**Date basis:** repair report date, November 12, 2026, Asia/Karachi. The actual
date of the user's Windows execution was not independently established.

**Original observation — user report:** native Windows at
`be355eec3760c9d0d6a01246b30a0e10d88b6c10` reported **169 passed, 1 skipped,
2 errors** in Batch 29+31, including an environment variable over 32,767
characters for the oversized corrupted-preference case. The complete original
traceback was not available; those counts are not an independently reviewed
native transcript.

**Cause and repair — independently inspected source/collection:** pytest used the
65,537-byte input as part of a 65,652-character node ID, then assigned it to
`PYTEST_CURRENT_TEST`. Both setup and teardown perform that assignment. Linux
diagnostic emulation of Windows' size admission reproduced two errors before the
test body on that case. Explicit short IDs now label all seven inputs; the full
oversized bytes and all assertions remain unchanged. A collection guard, following
the existing malformed-frame regression pattern, enforces seven stable IDs and
bounded node/stage labels. It failed before repair and passes afterward.

**Validation — independently run on Linux:** affected preference plus complete
CI-diagnostics modules: **46 passed**, zero skips/failures/errors/deselections.
Original Batch 29+31 selection: **165 passed, 6 native-Windows skips**, zero
failures/errors/deselections. The 171-case collection's largest node ID is now
169 characters; its largest full environment entry is 200 UTF-16 units. All seven
affected cases pass the limit emulation. Desktop/recent regressions passed
**411 tests, 22 skipped**, zero failures/errors/deselections. No native Windows
execution or CI dispatch occurred here. See the
[repair record and rerun procedure](batch31-windows-validation.md#native-windows-follow-up-corrupted-preference-parameter-id-repair).

**Scope and remaining evidence:** this repeats a test-identity failure class
previously seen in [Batch 7 diagnostics](ci-diagnostics.md) and
[Batch 20](batch20-windows-repair.md); application resource limits and firmware
execution are not the failing boundary. Production code, runtime pins, security
policy, frozen research and workflows are untouched. Retain the original Windows
failure alongside the forthcoming native rerun; do not infer its success from
collection checks or Linux emulation. The user authorized only this tested repair
and normal fast-forward delivery to the development branch, with no main change
or runtime promotion.

## 2026-11-12 — Batch 31 user-reported native Windows regression rerun

**Date basis and evidence:** report recorded November 12, 2026, Asia/Karachi.
The exact execution timestamp was not supplied. This is **user-reported native
Windows host/UI test execution**, not a run independently executed by Codex or
an independently reviewed original log/JUnit artifact.

**Tested revision and environment:**
[`f8efe1e109d608789a75f154a8516b8e053bc014`](https://github.com/mtalhak003/FIRMAVEX/commit/f8efe1e109d608789a75f154a8516b8e053bc014),
native Windows PowerShell **7.7**, Python **3.12.10**. The user reports
**171 passed, 1 skipped, zero failures/errors, 20.58 seconds** for the seven
selected Batch 29/31 desktop files and targeted diagnostic collection guard.
The single skip's reason and per-case output were not provided.

**Failure and repair chain:** preserve the earlier user-reported **169 passed,
1 skipped, 2 errors** at `be355eec…`. The oversized corrupted-preference input
produced an excessive pytest identity; `f8efe1e…` supplied short explicit IDs and
a collection guard while preserving the full input and assertions. The latest
user-reported rerun supports resolution of that overflow in the tested selection.
It does not relabel the Linux emulation or earlier local results as native tests.
See the [full scoped record](batch31-windows-validation.md#user-reported-native-windows-rerun-at-the-repair-revision)
and [troubleshooting chain](../development/troubleshooting-history.md#2026-11-12--batch-31-windows-test-identity-overflow-and-reported-rerun).

**Limits and next steps:** the reported duration measures the test selection,
not firmware execution. Guest execution, frozen/installed acceptance, consumer
usability and production runtime qualification remain separate outstanding
requirements. No runtime pins, admission, research or production functionality
changed; QEMU 11.1.3 remains production-unqualified. This update records evidence
without dispatching CI or accessing private Windows evidence.

## 2026-11-12 — User-reported Windows GUI launch and runtime blockers

**Evidence/date basis:** native Windows observations reported by the user on
November 12, 2026 (Asia/Karachi); not independently executed by Codex. Original
tool output/events, exact observation times, source revision and executable/DLL
hashes were not supplied for these checks. They are separate from the earlier
171-pass regression report at `f8efe1e…`.

**Reported observations:** the source GUI launched with
`.venv\Scripts\python.exe -m firmavex.desktop.app`, while the generated
`firmavex-desktop.exe` launcher was blocked by Windows Application Control and
the first-launch wizard's runtime check failed. Installed QEMU ARM was the
11.1.0 development build `v11.1.0-12130-ge470268ff4`; ARM GDB was
`16.3.90.20250906-git`. GDB version/configuration commands succeeded, but its
configuration reported `--without-python` and the embedded Python capability
test exited **1**. MSYS2 installed successfully, but launching mintty was blocked
on `msys-2.0.dll`. The user reports Code Integrity Event **3077**, policy
`0283ac0f-fff1-49ae-ada1-8a933130cad6`, and an enforced
`VerifiedAndReputableDesktop` Smart App Control policy in `CiTool --list-policies`.

**Interpretation and next steps:** preserve three separate boundaries: missing
GDB Python capability, versions outside the exact QEMU 11.1.2/GDB 18.1 production
profile, and host application-control blocks. The exact wizard failure stage
and original policy-event/file correlation remain unreviewed. Retain private
diagnostics and seek trusted compatible packages accepted by both host policy
and existing admission; keep firmware execution blocked if unavailable. Do not
disable controls, substitute DLLs or approve a different runtime. The source
module launch does not qualify the generated launcher, frozen/installed product
or guest execution. See the [full observations and safe next steps](batch31-windows-validation.md#user-reported-gui-launch-and-runtime-compatibility-findings)
and [troubleshooting entry](../development/troubleshooting-history.md#2026-11-12--windows-source-gui-launch-with-runtime-and-policy-blockers).
No production, research, admission or workflow change accompanies this record.

## 2026-11-12 — User-provided manual Windows GUI checks

**Evidence/date basis:** manual native Windows GUI observations supplied by the
user on November 12, 2026, Asia/Karachi; not independently reproduced by Codex.
Exact source revision, observation timestamps and original project/output files
were not supplied for independent review.

**Observed workflow:** FIRMAVEX launched through Python while the generated
`.exe` launcher remained blocked by Windows Application Control. The built-in
compiler-free Cortex-M3 project was created/opened and statically inspected
without QEMU/GDB execution. The UI identified ELF32, ARMv7-M, little-endian,
`mps2-an385`, and required input/failure/ready/completion symbols. The reported
firmware SHA-256 is
`bdb370112a4fe834dae7127b75c3d38f7ffaf125af6dc4e02a6f24c4cae940ff`;
it was not independently rehashed here. Consistency was `stable_observed` with
`atomic=false`, not an atomic snapshot. Configuration save and subsequent reopen
preserved the visible bindings; no byte-for-byte preservation claim follows.

**Observed failure/empty states:** Validate firmware & tools returned
`dependency_probe_failed` with GDB stderr indicating unsupported embedded Python.
Testing & progress showed no selected run, 0% progress, no observations and
disabled cancellation. Results & reproduction showed no result, triggering input
or execution evidence, with reproduction/recovery disabled. These are UI states,
not independent measurements of guest activity or execution accounting.

**Limits and next steps:** keep scoped manual host/UI acceptance separate from
static validation, runtime qualification, firmware execution and frozen/installed
acceptance. The Smart App Control/MSYS2 blocks and missing compatible admitted
runtime remain separate unresolved blockers. Preserve security controls and pins;
see the [manual GUI record](batch31-windows-validation.md#user-provided-manual-windows-gui-checks)
and [troubleshooting follow-up](../development/troubleshooting-history.md#2026-11-12--manual-static-project-workflow-with-runtime-failure).
This update records observations only; it changes no production behavior or
research and dispatches no CI.

## 2026-11-13 — Batch 32 Windows runtime and packaging qualification plan

**Date basis:** documentation review/report date, Asia/Karachi (November 12 UTC),
not a Windows execution date or work-duration claim.

**Objective and changes:** prepare an implementation-ready response to the
admitted-runtime recovery, candidate qualification and host application-control
blockers. The [Batch 32 plan](batch32-windows-runtime-packaging-plan.md) compares
the exact 11.1.2/18.1 recovery route with separately authorized candidate work,
defines immutable package/installed/DLL/license evidence, and evaluates existing
Inno/Authenticode, Artifact Signing and Store MSIX distribution. Index and Windows
validation cross-references point to the plan; no product behavior changed.

**Decisions and reasoning:** recommend a bounded approved original-generation
recovery check, then a fully captured candidate path if recovery fails. Prefer
qualifying trusted RSA signing with the existing installer before assuming MSIX
will preserve workers, runtime provisioning and user data. Signing changes full
executable hashes; transformed runtime bytes require a separate reviewed decision,
not an admission bypass. Provider eligibility, live cost and final host acceptance
remain unresolved. These are recommendations, not recorded purchase/promotion
approvals or retrospective design decisions.

**Commit references:** inspected baseline
[`2feb722349cbc3534c1ac614031f0404d477ac30`](https://github.com/mtalhak003/FIRMAVEX/commit/2feb722349cbc3534c1ac614031f0404d477ac30).
The documentation delivery commit is discoverable in this entry's Git history;
no self-referential future commit SHA is invented. Historical candidate run
[42618949135](https://github.com/mtalhak003/FIRMAVEX/actions/runs/42618949135) remains
evidence only for its old revision and recorded scope.

**Validation/evidence:** current source/configuration inspected; 16 official
Microsoft, Inno and MSYS2 documentation source URLs returned HTTP 200. Direct
documentation/pricing sites were proxy-blocked; the requested escalated retry did
not execute. The plan marks source conflicts, indicative costs and unknown legal
eligibility explicitly. Local document links/anchors, commit references, content
consistency and whitespace were checked for this documentation delivery. No
pytest/native tests, firmware, installers, CI dispatch, artifact/package acquisition
or signing were run; no test-pass count is claimed for this batch.

**Failures and limitations:** preserve the prior host-policy/GDB capability
failures, candidate rejection and user-reported original-ZIP verification without
relabeling them independently verified. Neither complete authentic old/candidate
runtime closure nor positive candidate source/frozen/installed execution is
established. A signed outer installer is insufficient evidence for every loose
runtime DLL; Store approval and SAC acceptance remain unproven.

**Next steps and approval:** after explicit scope approval, implement the small
read-only provenance/signing-coverage preflight defined in the plan. Acquisition,
candidate lab policy, paid signing, native execution, profile promotion and release
require their separately stated approvals. The user authorized documentation-only
delivery to the development branch; main, production pins/admission, research,
workflows and protected evidence remain untouched.

## 2026-11-13 — Batch 33 read-only runtime provenance preflight

**Date basis:** implementation/review report date, Asia/Karachi; not a native
Windows execution date or a claim of development hours.

**Objective and changes:** implement the first independently testable diagnostic
from the [Batch 32 plan](batch32-windows-runtime-packaging-plan.md). The new
administrative `tools.windows_runtime_preflight` module reads only explicit local
files and emits sanitized JSON plus a summary. It compares QEMU/GDB bytes to
unchanged production pins, checks declared companions and limited PE/certificate
structure, and checks supplied observation/receipt integrity and consistency.
The [operator contract](batch33-runtime-preflight.md) defines all five evidence
states, limits and fail-closed exit statuses. Tests use invented PE/receipt bytes;
no real firmware, Windows runtime or signing evidence is fabricated.

**Decisions and reasoning:** reuse the existing bounded, consistency-checking
reader, file-state helpers and static import parser. Do not run discovery,
signature tools, package verifiers or native executables. A matching hash,
caller-supplied capability flag or certificate-table container cannot establish
publisher trust, working embedded Python, full DLL/license closure or qualification.
Keep those checks explicitly unassessed. The administrative tool stays outside
the shipped desktop entry points and preserves production rejection of 11.1.3.

**Commit references:** development baseline
[`19f9eb0254fd0162db601e5ed82055baa92e7a5d`](https://github.com/mtalhak003/FIRMAVEX/commit/19f9eb0254fd0162db601e5ed82055baa92e7a5d).
This entry's Git history identifies its implementation delivery; no future
self-referential SHA is invented.

**Validation — actual Linux unit/regression runs:** focused new module tests:
**116 passed**, zero failures/errors/skips/deselections, **0.36 seconds**.
Related file-state, admission, static-import and selected reader/security cases:
**205 passed, 1 skipped**, zero failures/errors/deselections, **0.56 seconds**.
The overlapping selections are not additive and are not a full repository suite.
The skip is `test_native_windows_change_time_detects_same_size_write_with_restored_mtime`:
actual NTFS semantics require native Windows. Reparse-point attributes and PE32
installer layouts in the new tests are simulations, not native qualification.

```sh
PYTHONDONTWRITEBYTECODE=1 /workspace/firmavex-batch7-venv/bin/python -B -m pytest -q -ra -p no:cacheprovider tests/product/test_windows_runtime_preflight.py

PYTHONDONTWRITEBYTECODE=1 /workspace/firmavex-batch7-venv/bin/python -B -m pytest -q -ra -p no:cacheprovider \
  tests/product/test_windows_runtime_preflight.py tests/product/test_platform_support.py \
  tests/product/test_file_state.py tests/product/test_windows_candidate_closure.py \
  tests/backends/test_records_security.py::test_unsafe_path_spellings_rejected \
  tests/backends/test_records_security.py::test_source_and_parent_symlinks_are_rejected \
  tests/backends/test_records_security.py::test_special_file_rejected_without_blocking \
  tests/backends/test_records_security.py::test_mid_read_changes_fail_closed \
  tests/backends/test_records_security.py::test_same_size_rewrite_with_deferred_metadata_fails_closed
```

**Failures and repairs:** an initial smaller synthetic selection reported
83 passed/1 failed at the exact aggregate-byte boundary; reserving one EOF-probe
byte fixed the inclusive cap without increasing admitted logical input bytes.
Review also identified ambiguous Windows path aliases, disappearance wrongly
classified as initial absence, CLI argument echo and invalid-PE companion
overstatement. Regression coverage now verifies lexical refusal before access,
global rejection of inconsistent captures, safe CLI diagnostics and propagation
of structural failures. Original KeyboardInterrupt/SystemExit objects propagate.
Independent source review found no remaining blocking issue in the revised scope.

**Limits and next steps:** no native Windows tests, firmware, runtime probes,
installation, signing, acquisition or CI dispatch occurred. No real package set
was authenticated. Authentic immutable publisher inputs, complete installed/native
DLL provenance, licensing, final signing and consumer acceptance remain separate
requirements. Start with user-supplied administrative inputs and retain every
missing/mismatch/blocked/unassessed result; do not treat this report as approval.

**Approval/traceability:** the user authorized this read-only diagnostic
implementation, synthetic tests, documentation and fast-forward delivery to the
development branch. No production pin, admission rule, candidate gate, packaged
desktop behavior, frozen research or main change is included. No release or
runtime promotion was authorized.

## 2026-11-13 — Batch 34 preflight security review

**Date basis:** review/implementation report date, Asia/Karachi; not native
Windows validation or an external security certification.

**Objective and changes:** independently audit the Batch 33 administrative
preflight's path access, receipts, PE/certificate parsing, evidence states and
read-only behavior. The [security review](batch34-preflight-security-review.md)
records ranked findings, fixes, remaining risks and a bounded native Windows
procedure. The component now validates both raw and joined absolute spellings,
rejects mixed-separator UNC and additional reserved-device variants, validates
receipt schemas before subject binding and distinguishes explicit null from
missing entries. Tests add 42 cases and strengthen existing write/enumeration
guards; no previous assertion is disabled.

**Decisions and reasoning:** two independent source-review passes separated
path access from PE/receipt semantics. Fix demonstrable lexical/classification
defects without altering production admission. A temporary benign parent-swap
experiment also showed that final rejection does not prevent an outside-selected
fixture being opened first. This remains an unresolved access-isolation limit;
reports now expose `concurrent_path_isolation=false` and unassessed access
containment rather than implying a sandbox. Native validation is recommended only
for stable controlled staging, not hostile concurrent writers.

**Commit references:** baseline
[`1d419eba447a62cabd298ccf58bcf60c68f395f6`](https://github.com/mtalhak003/FIRMAVEX/commit/1d419eba447a62cabd298ccf58bcf60c68f395f6).
This entry's delivery commit is discoverable in Git history; no future SHA or
native evidence is invented.

**Validation — actual local Linux results:** baseline preflight suite
**116 passed**, zero skips/failures/errors, 0.37 seconds. Final focused suite:
**158 passed**, zero skips/failures/errors/deselections, **0.49 seconds**. Related
admission, file-state, static-import and selected reader/security regressions:
**247 passed, 1 skipped**, zero failures/errors/deselections, **0.66 seconds**.
The skip requires actual native NTFS change-time semantics. These overlapping
selections are not additive or a complete repository suite. A deterministic
2,622-input synthetic PE mutation loop is one test, not guest execution.

```sh
PYTHONDONTWRITEBYTECODE=1 /workspace/firmavex-batch7-venv/bin/python -B -m pytest -q -ra -p no:cacheprovider tests/product/test_windows_runtime_preflight.py

PYTHONDONTWRITEBYTECODE=1 /workspace/firmavex-batch7-venv/bin/python -B -m pytest -q -ra -p no:cacheprovider \
  tests/product/test_windows_runtime_preflight.py tests/product/test_platform_support.py \
  tests/product/test_file_state.py tests/product/test_windows_candidate_closure.py \
  tests/backends/test_records_security.py::test_unsafe_path_spellings_rejected \
  tests/backends/test_records_security.py::test_source_and_parent_symlinks_are_rejected \
  tests/backends/test_records_security.py::test_special_file_rejected_without_blocking \
  tests/backends/test_records_security.py::test_mid_read_changes_fail_closed \
  tests/backends/test_records_security.py::test_same_size_rewrite_with_deferred_metadata_fails_closed
```

**Demonstrated failures and repairs:** targeted baseline regressions reported
16 failed/4 passed/116 deselected, plus a separate inherited-base selection of
5 failed/1 passed/136 deselected. After the component fixes, a lexical Windows
control exposed a Linux-modeling error (142 passed/1 failed); simulating only the
preflight module's Windows OS reference corrected that test without permitting
foreign drive paths on Linux or changing process-wide path behavior. All final
cases pass. Malformed/oversized/racing receipt and certificate cases retain
blocked/mismatch/unassessed states and cannot authenticate themselves.

**Limitations and next steps:** the active-parent race is documented and tested
for truthful rejection, not fixed or accepted as safe isolation. Stronger
containment requires separate handle-relative/native design and qualification.
Proceed only with controlled native Windows functional preflight tests; preserve
actual skips, failures and unknowns. Publisher trust, GDB capabilities, DLL/legal
closure, signing/SAC acceptance and runtime/product qualification remain unproven.

**Approval/traceability:** the user authorized this review, targeted fixes,
synthetic tests, documentation and fast-forward development delivery. No supplied
runtime, firmware, installer, signer, package acquisition or CI dispatch occurred.
No shared production security implementation, production pin/admission rule,
frozen research, protected evidence, main or release status was changed.

## 2026-11-14 — Batch 35 controlled preflight validation harness

**Date basis:** delivery/review report date, Asia/Karachi. Actual test execution
was Linux; no native Windows or PowerShell execution date is claimed.

**Objective and recovery:** complete the developer-supervised
[Batch 35 operator workflow](batch35-native-preflight-validation.md), preserving
the three recovered drafts after the execution environment disconnected and a
subsequent startup was canceled. Inspection confirmed detached HEAD at
[`90af3e836c81bd0dc9a27dcea076f19ce7ee15e6`](https://github.com/mtalhak003/FIRMAVEX/commit/90af3e836c81bd0dc9a27dcea076f19ce7ee15e6),
empty index, no scoped tracked changes and all three drafts present. They were
extended without resetting, reconstructing or changing branches. Earlier
43-pass/1-failure and interrupted test runs remain historical, not current passes.

**Changes:** a native PowerShell 7 entry, portable Python assessment/archive
helpers and synthetic harness regressions. The operator checks exact delivery
revision, named branch, reviewed Batch 34 ancestry/source bytes, clean checkout,
existing venv, controlled local inputs and fresh separated output. It runs the
fixed preflight/file-state suites, repeats four generated assessments plus optional
supplied manifests, records unchanged observed inputs and preserves private
logs/results/checksums and failures. No supplied runtime or application executes.

**Repairs and reasoning:** consistently propagate the wrapper-validated absolute
Git executable, with no unsafe fallback; preserve original or newly raised
control-flow exceptions through cleanup and failure-record persistence; retain
the initial supplied-input inventory across the synthetic-test phase. Additional
review closed Git environment/helper/replacement and redirected-root gaps, hidden
index/source drift, Python bootstrap environment influence and encoded-XML DTD
guard bypass. Actual pinned text bytes permit only LF/CRLF normalization and
retain raw hashes. Existing source assertions remain; no test is disabled.

**Actual final Linux validation:** new-harness suite **108 passed**, zero
failures/errors/skips/deselections, **0.68 seconds**. Broader preflight, admission,
file-state, import and selected reader/security regressions **355 passed,
1 skipped**, zero failures/errors/deselections, **1.34 seconds**. The skip requires
native NTFS change-time semantics. The selections overlap and are not additive
or a complete repository suite.

```sh
PYTHONDONTWRITEBYTECODE=1 /workspace/firmavex-batch7-venv/bin/python -B -m pytest -q -ra -p no:cacheprovider tests/product/test_windows_preflight_validation.py

PYTHONDONTWRITEBYTECODE=1 /workspace/firmavex-batch7-venv/bin/python -B -m pytest -q -ra -p no:cacheprovider \
  tests/product/test_windows_preflight_validation.py tests/product/test_windows_runtime_preflight.py \
  tests/product/test_platform_support.py tests/product/test_file_state.py \
  tests/product/test_windows_candidate_closure.py \
  tests/backends/test_records_security.py::test_unsafe_path_spellings_rejected \
  tests/backends/test_records_security.py::test_source_and_parent_symlinks_are_rejected \
  tests/backends/test_records_security.py::test_special_file_rejected_without_blocking \
  tests/backends/test_records_security.py::test_mid_read_changes_fail_closed \
  tests/backends/test_records_security.py::test_same_size_rewrite_with_deferred_metadata_fails_closed
```

**Portable integration:** actual supervised Python-only execution of the fixed
162-case selection reported **161 passed, 1 native-NTFS skip**, zero failures/errors.
All four repeated assessments matched expected diagnostic states; input snapshots
and listed checksums agreed. The private temporary archive is explicitly
`portable_synthetic_validation`, `native_windows_verified=false`,
`checkout_verified=false`, `working_tree_dirty=true`: the uncommitted portable
helpers were exercised, not the native operator gate. The guide records the
ephemeral location/source hash; no generated archive is committed. This is not
firmware or native Windows evidence.

An actual read-only Linux Git smoke additionally passed revision/root binding,
configuration/index guards and baseline-blob versus working-byte comparisons for
15 pinned source files using the explicit existing `/usr/bin/git`. This exercised
the harness's real Git arguments/environment, not mocked dispatch, without Git
mutation or native Windows claims.

**Failures and review:** recovered 66-case tests passed before the added repair
coverage. Intermediate fixture-layout and nonexistent-basetemp assertion failures
were corrected without relaxing production or source checks. The dedicated
admission-time input mutation regression and original-exception identity/priority
regressions now pass. Static PowerShell source contracts were checked; actual
PowerShell parsing/PSScriptAnalyzer and native execution were **NOT RUN** because
`pwsh`/Windows were unavailable. Python syntax, local documentation links/anchors,
commit references and whitespace were validated for delivery.

**Limitations and next steps:** preserve the MEDIUM hostile-parent-replacement
finding. Controlled input/staging is a precondition, not access isolation.
FAILED overrides a complete-looking marker, checksums cover listed members only,
raw logs are private and not hard-capped live, and native ACL/privacy behavior
remains unverified. Run the exact reviewed operator revision on controlled Windows
and retain original actual results/skips; do not infer runtime, signature, SAC,
firmware, installer or production qualification from this harness.

**Approval/traceability:** the user authorized recovery, scoped implementation,
tests/documentation and normal fast-forward development publication. No production
pin/admission/signing/release rule, shared engine behavior, frozen research,
protected/original evidence or main change is included. No QEMU/GDB, firmware,
installer or signer ran, and no workflow was manually dispatched.

## 2026-11-15 — Batch 36 offline preflight archive verifier

**Date basis:** implementation/review and actual Linux validation, UTC. Native
Windows Batch 35 validation remains PENDING; no Windows execution date is claimed.

**Objective and starting evidence:** add an offline, read-only consistency check
for the [Batch 35 archive writer](../../tools/windows_preflight_validation.py),
starting at [`c5f3b879fa2043fd2aedd6ccaf61fb3f87e088a8`](https://github.com/mtalhak003/FIRMAVEX/commit/c5f3b879fa2043fd2aedd6ccaf61fb3f87e088a8).
The approved worktree was clean outside excluded evidence paths, at detached HEAD;
no branch switch, reset, replacement checkout or original evidence inspection was
performed. The remote development branch matched that baseline before work.

**Implementation and reasoning:** the new
[administrative verifier](../../tools/windows_preflight_archive.py) accepts an
explicit local directory and derives its supported members from the implemented
writer contract. It bounds enumeration/reads/parsing, refuses static links and
ambiguous paths, verifies listed hashes and completion references, cross-checks
JUnit accounting, repeated assessments, fixed inert fixtures and recorded input
identities, and preserves failed/incomplete/skipped states. FAILED overrides
completion when safely assessable. Temporary pytest trees remain explicitly
uncovered and are never enumerated. Supplied originals are not consulted.
Machine-readable JSON and the human summary expose fixed classifications and
counts, not private log contents or selected host paths.

**Failures, repairs and review:** synthetic regressions initially exposed changed
fixture semantics, bool/integer aliases, unknown assessment states and missing or
contradictory supplied inventory rows. They passed after targeted checks were
added. Independent review also identified the shared Windows file-handle reader's
lack of directory-open flags; verifier-only directory metadata now uses `lstat`,
with a modeled regression keeping the file reader away from directories. No
shared production implementation was changed, and this modeled test establishes
no actual Windows filesystem result.

**Actual Linux validation:** new archive tests **118 passed**, zero failures,
errors, skips or deselections, **5.06 seconds**. The overlapping broader preflight,
Batch 35, admission, file-state and selected reader/security suite reported
**473 passed, 1 skipped**, zero failures/errors/deselections, **6.06 seconds**.
The skip requires native NTFS change-time semantics. Exact reproducible commands,
accepted layout, state meanings, limits and security findings are retained in the
[Batch 36 operator/security report](batch36-offline-archive-verifier.md). These are
invented synthetic evidence tests, not verification of an original Windows archive
or the full repository suite. Syntax, documentation links/commit references and
whitespace are validated before publication.

**Limits and next step:** archive consistency does not authenticate its creator,
recorded native host, source revision, historical input immutability, signatures
or firmware execution. Preserve the unresolved MEDIUM concurrent parent-replacement
limitation; stable controlled inputs are a precondition, not an atomic snapshot or
hostile-filesystem sandbox. Obtain actual controlled native Windows Batch 35
evidence, then verify an explicitly authorized stable archive and review remaining
native filesystem/PowerShell limitations. No runtime qualification follows.

**Approval/traceability:** the user authorized this administrative implementation,
synthetic tests, documentation and normal fast-forward development publication.
Production admission/pins, signing/release rules, frozen research, original
archives, protected evidence and main remain unchanged. No QEMU/GDB, firmware,
installer, signer, package acquisition or CI dispatch occurred. The scoped delivery
commit is identifiable in Git by the Batch 36 archive-verifier message; no future
SHA or independently verified Windows result is invented here.

## 2026-11-23 — Batch 37 read-only daily development reporting

**Date basis:** actual implementation/review and Linux validation on November 23,
2026, Asia/Karachi. Committer timestamps are reporting metadata, not development
hours or independently proven activity dates.

**Prior attempt and starting evidence:** [Issue #6](https://github.com/mtalhak003/FIRMAVEX/issues/6)
records an external 149-line reporter/89-line test draft and seven reported passes
in 0.19 seconds under Python 3.13.5 Linux, before a DNS/checkout-access blocker.
That is a historical issue claim, not this worktree's result. Neither draft was
present here; equivalent functionality was implemented from the task and existing
conventions. GitHub API requests returned Forbidden, but the public issue body
was retrieved and reviewed. The approved worktree was clean outside excluded
evidence paths, at detached HEAD
[`6efbd010fb31333dba26cbc8d0b13ac80ae0f13c`](https://github.com/mtalhak003/FIRMAVEX/commit/6efbd010fb31333dba26cbc8d0b13ac80ae0f13c),
matching the remote development branch. No unfinished work was discarded or
silently represented as recovered, and no branch switch was made.

**Changes and reasoning:** add an [offline reporter](../../tools/daily_development_report.py),
[isolated regression tests](../../tests/product/test_daily_development_report.py)
and [operator/security guide](batch37-daily-development-report.md), plus a route
from the documentation index. It records actual reachable commit metadata and
scoped file/line statistics for an Asia/Karachi day, using committer timestamps;
root commits and first-parent merge statistics are explicit. The current checkout's
staged, unstaged, untracked and conflicted states remain separate from historical
commit facts. Binary/conflicted line counts remain unknown rather than invented
zeros. Optional successful/failed/pending/untested declarations are explicitly
supplied and unverified; Git never becomes proof of passing tests, completed
milestones, Windows qualification or contribution eligibility.

**Security and repairs:** require an absolute operator-trusted Git executable;
reuse existing lexical/path/environment policy; disable helpers, external diffs,
text conversion, transports and optional locks; refuse filters/includes and hidden
index flags. Fixed argument arrays, NUL records, bounded captures/deadlines and
control-flow-preserving cleanup support read-only operation. Initial tests exposed
two ordering assumptions and a legacy admission-error inconsistency; sorted
expectations and the reporter's fixed error type resolved them. Independent review
reproduced unmerged duplicate-numstat rejection and identified missing aggregate
bounds and reader-control priority. Targeted repairs preserve conflicts with
unassessed counts, cap cumulative work and retain original cancellation semantics.
All have regression coverage; no production boundary was relaxed.

**Actual validation:** the new focused selection reported **92 passed**, zero
failures/errors/skips/deselections, **4.28 seconds**. The overlapping related
reporter, Batch 35/36, preflight, admission, file-state and selected reader/security
selection reported **565 passed, 1 skipped**, zero failures/errors/deselections,
**10.56 seconds**. The skip requires actual native NTFS change-time semantics.
Exact commands and limitations are in the linked Batch 37 guide. Test Git commits,
authors and timestamps belong only to invented temporary repositories, not this
project's contribution record. A repeated actual CLI check reproduced Batch 36's
five changed files/1,740 additions/zero deletions with deterministic output, while
leaving test/CI/contribution evidence unassessed. The prepublication current-day
report honestly showed zero daily commits at the baseline and a modified worktree.
Syntax, documentation links/commit references and whitespace are checked for
publication; this is not a complete repository or firmware-execution suite.

**Remaining blockers and next steps:** native Windows/PowerShell validation
remains PENDING; IANA timezone data and trusted existing Git/Python are prerequisites.
GitHub API access remains unavailable, though public issue content and Git transport
were accessible. The reporter operates offline and cannot verify CI, supplied
claims or profile-contribution eligibility. Stable controlled metadata is a
precondition; preserve the MEDIUM parent-replacement limitation and no atomic or
hostile-filesystem isolation claim. Use real daily facts and reviewed evidence for
future entries rather than empty commits, backdating or promised contribution
squares. No scheduler or automatic publication is added.

**Approval/traceability:** the user authorized this implementation, tests,
documentation and normal fast-forward delivery to `product/desktop-batch11` after
remote verification. The delivery commit is identified in Git by its daily-reporter
message; no future SHA is fabricated. Main, production admission/pins, frozen
research and protected/original evidence remain untouched. No firmware, QEMU/GDB,
installer, signer, release operation or manual CI dispatch occurred.

## 2026-11-23 — Batch 38 RV32 primary failure diagnostics

**Date basis:** actual implementation/review and Linux validation on November 23,
2026, Asia/Karachi. Native Windows, actual ARM/RV32 execution and installer
qualification are not established by this entry.

**Objective and starting evidence:** improve one practical firmware diagnosis
without duplicating the existing Batch 18 Summary. The approved detached worktree
was clean outside excluded evidence paths at
[`d97cfed271142cf06a8a879f8906b2220b820290`](https://github.com/mtalhak003/FIRMAVEX/commit/d97cfed271142cf06a8a879f8906b2220b820290),
matching remote `product/desktop-batch11`. Architecture, README/capability and
release-readiness guidance, adapters, diagnosis helpers, GUI and tests were
reviewed first. The pre-change focused suite passed 118 tests in 4.89 seconds.
No work was discarded or branch switched; no other checkout was modified.

**Changes and reasoning:** RV32 primary failures previously persisted a broad
infrastructure outcome and error string, insufficient to identify a timeout
without guessing from prose. The adapter now retains optional versioned phase,
category, tool context and exit-code metadata from actual typed exceptions,
explicit return-code checks and identity comparisons. It does not change terminal
outcomes, commands, limits, inputs, admission or cleanup. The existing shared
read-only diagnosis helper validates those fields and uses the existing desktop
Summary for fresh/reopened runs; no second UI is added. Legacy or contradictory
metadata remains unavailable. Build results are unassessed on this ELF-import
path, and a configured failure flag is not promoted to a C assertion or guest
crash. Full JSON/export retention remains compatible; the readable exported
report format is unchanged. See the [Batch 38 guide](batch38-riscv-failure-diagnostics.md).

**Unsuccessful attempt and repair:** the first combined run reported 202 passed
and one failure in 5.39 seconds. Inserting the new section before retained errors
pushed an existing WinError 267 diagnostic outside the first 1,024-character
preview. The section was moved after retained diagnostics, preserving the original
assertion and cause-first behavior. Typed-cause/context, unknown/malformed data,
empty version output, cancellation, cleanup, read-only UI, stale-state clearing
and export consistency regressions were added. No failing test or admission
control was weakened.

**Actual final local validation:** focused adapter/diagnosis/compiler/Qt tests
**208 passed**, zero failures/errors/skips/deselections, **6.26 seconds**. The wider
backend, product review/security, desktop, packaging-input selection reported
**479 passed, 21 skipped**, zero failures/errors/deselections, **11.15 seconds**.
All 21 skips are existing missing ARM/RV32/Icarus tool prerequisites; exact groups
and commands are in the guide. Separate wheel/source-distribution/installed-Python
entry-point regressions reported **4 passed**, zero failures/errors/skips/
deselections, **5.06 seconds**. These overlapping selections are not a full
repository or native qualification suite. Synthetic adapter processes/inputs and
Qt records are test doubles, never actual firmware evidence. Python syntax,
documentation links/references and whitespace are validated before publication.

**Limitations and next steps:** required compiler, QEMU, GDB and Icarus tools are
absent here; no real firmware was executed. The new metadata covers the primary
failure inside the existing RV32 recording boundary, not earlier import/tool
selection or cleanup-only failures. Cleanup remains separately recorded. Recorded
metadata is not authenticated by rendering it. Recheck the unchanged real RV32
completion, triggering/non-triggering, cancellation and cleanup workflow in a
compatible trusted environment. Native Windows/PowerShell and current-commit CI
remain unverified; no workflow was manually dispatched or runtime promoted.

**Approval/traceability:** the user authorized this scoped implementation,
regressions, documentation and normal fast-forward development publication after
remote verification. The feature is one cohesive adapter/presentation change.
Its delivery commit is recorded by Git; no future SHA is fabricated here. Main,
ARM execution/accounting/signatures, production pins/admission/signing controls,
frozen research and protected/original evidence remain untouched. No hardware,
installer, release operation or security-policy bypass was used.

## 2026-11-24 — Batch 39 CI reliability and failure investigation

**Date basis:** actual investigation/review and Linux validation, using the client
date in Asia/Karachi. Normal Git timestamps are retained; this is not a claim of
development hours or native Windows execution.

**Objective and starting evidence:** investigate the four failed Batch 38 runs
without concealing qualification failures. The approved detached worktree was
clean outside excluded evidence paths at
[`7c9d5bdb29a59ce5283ec08cf577860eecb17b13`](https://github.com/mtalhak003/FIRMAVEX/commit/7c9d5bdb29a59ce5283ec08cf577860eecb17b13),
matching the remote development branch. Public run/job annotations exposed the
procfs traceback, nested namespace diagnostic and Windows qualification rejection.
GitHub CLI/API requests returned Forbidden and full logs required sign-in; no
original uploaded artifact was independently downloaded or verified. Exact run
links, observations and missing evidence are in the
[Batch 39 investigation](batch39-ci-reliability.md).

**Repairs and reasoning:**
[`207a9bced85738d65ec4f523e6c25e1fb2db37b9`](https://github.com/mtalhak003/FIRMAVEX/commit/207a9bced85738d65ec4f523e6c25e1fb2db37b9)
removes the descendant test's existence/read race. A missing/reaped procfs entry
or validated zombie remains acceptable; live, malformed, unreadable and ambiguous
records still fail. Timeout, cleanup and parent-reaping assertions remain intact.
A forced synthetic race reproduced the old exception; five fresh actual
owned-Python cleanup invocations each passed. No production process change was
needed. Separately,
[`79c6be8a899dcce548effb4631e1be334decb53a`](https://github.com/mtalhak003/FIRMAVEX/commit/79c6be8a899dcce548effb4631e1be334decb53a)
adds failure-only Windows identity comparison retention to the versioned installer
tool. Expected values and comparisons are rebuilt from unchanged policy; only
allowlisted observations are copied. Missing identities remain unknown, the
original gate still fails, cancellation propagates and ordinary projection errors
retain the original failure. Existing private diagnostic text still requires
review before publication; the whole receipt is not claimed sanitized.

**Actual validation:** focused cleanup tests **29 passed, 70 deselected**, zero
failures/errors/skips, **0.77 seconds**. Installer-receipt regressions **44 passed**,
zero failures/errors/skips/deselections, **0.14 seconds**. The overlapping wider
backend, process/security, isolation, runtime-policy/setup/pack, diagnostics,
supervisor and build-input selection reported **405 passed, 23 skipped**, zero
failures/errors/deselections, **30.30 seconds**. Of those skips, 21 lacked existing
ARM/RV32/Icarus prerequisites; one requires native Windows and one local fixed
unprivileged namespace probe was blocked at UID-map setup. Exact commands and
groups are in the report. Synthetic parser/lifecycle fixtures are not actual
firmware, installer or Windows evidence. These selections are not a full
repository test run. Syntax, documentation references and whitespace are checked
before publication; actionlint is unavailable and no workflow was changed.

**Failures and unresolved blockers:** hosted isolation reported
`bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted`, after fixed quota
checks passed. Namespace boundaries were not established, and the aggregate gate
correctly failed. The current kernel/LSM cause is not proven by similar historical
AppArmor denials. The local read-only UID-map denial is a different observation.
Windows provider and lifecycle runs stopped at the required QEMU 11.1.2 / GDB 18.1
identity gate; exact current observed identities require the original diagnostic
artifacts. Historical QEMU 11.1.3 evidence is not substituted. No unsafe downgrade,
runtime approval, capability grant or skipped security assertion was introduced.

**Next steps and publication limits:** obtain authorized original artifact/audit
access, inspect the exact hosted denial and failed Windows identity comparisons,
then pursue immutable admitted-runtime recovery or separately authorized candidate
qualification. Check automatic CI against the actual published revision; local
passes and queued jobs do not establish green CI. Main, frozen research, protected
evidence, runtime pins/admission/signing and security policy remain unchanged.
The user authorized scoped commits and a normal fast-forward development push
after remote verification. No manual CI dispatch, firmware execution, installer,
runtime substitution or release promotion occurred in this batch.

## 2026-11-24 — Batch 40 strict Windows-console CI diagnostics

**Date basis:** actual implementation/review and Linux validation, November 24,
2026, Asia/Karachi. Native Windows validation is not inferred from a codec test.

**Starting evidence and objective:** continue from the clean approved detached
worktree at
[`4d6aef91b1ad28a848d70a3c928d27d932e0d5c6`](https://github.com/mtalhak003/FIRMAVEX/commit/4d6aef91b1ad28a848d70a3c928d27d932e0d5c6),
matching the remote development branch. [Issue #7](https://github.com/mtalhak003/FIRMAVEX/issues/7)
records the strict CP1252 console failure while relaying a UTF-8-decoded tail.
Public CI pages independently show the Windows Python 3.12 synthetic desktop
step failing, a retained `completed: pytest status=1`, and success for the other
six jobs. Full logs require sign-in; the precise traceback and prior four-pass
selection remain attributed to the issue's historical investigation, not a newly
verified original archive. The nonzero underlying desktop selection is unresolved
and must remain visible after the relay repair.

**Changes and reasoning:** one launcher-only console helper converts unsupported
characters to visible backslash escapes using the current stream's declared
encoding before writing. Supported Unicode is retained; no partial-write retry,
global reconfiguration or silent output dropping is used. All six launcher output
sites use it, including process/JUnit and timeout/state annotations. Original
transcript bytes, JUnit, UTF-8 summaries, real pytest statuses, ownership, cleanup,
timeouts and annotation escaping are unchanged. Unknown codecs, stream failures
and cancellation propagate. See the [Batch 40 technical record](batch40-ci-console-encoding.md)
and [CI diagnostics contract](ci-diagnostics.md).
The implementation and its regressions are in
[`205404bebd1ce5e23cf715a613b46d1443b3970e`](https://github.com/mtalhak003/FIRMAVEX/commit/205404bebd1ce5e23cf715a613b46d1443b3970e).

**Failed and successful attempts:** a local strict CP1252 `TextIOWrapper` reproduced
the original `UnicodeEncodeError`; the repaired console preserved supported text
and escaped U+FFFD. This expected-negative reproducer is not Windows evidence.
Three existing smoke tests passed in **0.68 seconds**. The first new focused run
reported **31 passed, 20 deselected** in **0.96 seconds**; adding three codec/metadata
guards produced **34 passed, 20 deselected**, zero failures/errors/skips, in
**0.97 seconds**. The 33 new cases include real trusted pytest child processes
forced to strict CP1252, preserving both expected passing and failing outcomes,
original logs and JUnit. No firmware or original evidence is used as a fixture.

**Wider actual validation:** **628 passed, 25 skipped, 4 deselected**, zero
failures/errors, **44.81 seconds**, on Linux/Python 3.12.14 with offscreen Qt.
All 54 launcher tests are included. Skips comprise 13 Windows-only prerequisites,
one macOS-specific path check and 11 unavailable ARM/RV32/Icarus runtime cases.
The existing `not real_desktop` CI selector accounts for four deselections.
Exact commands and skip groups are in the technical record. These overlapping
selections are not a full repository or native qualification suite. Syntax,
documentation references and whitespace are checked for publication.

**Remaining blockers and next steps:** native Windows Python 3.12 validation
remains pending until an actual matching run completes. The newly visible desktop
failure, Windows runtime admission and Linux namespace blockers must not be
relabeled as passes. Inspect automatic CI against its published SHA and retain
unknown original transcript/JUnit details as unknown. The user authorized normal
fast-forward publication and an issue update with genuine findings; no manual CI
dispatch, runtime qualification or release promotion is authorized by this repair.
Production pins/admission/signing, security controls, main, frozen research and
protected evidence remain untouched. No other checkout was accessed or modified.

**Native CI follow-up and repair:** initial normal fast-forward publication at
[`0a6894027f1b99ee38eac6ed915b0d4eac203a37`](https://github.com/mtalhak003/FIRMAVEX/commit/0a6894027f1b99ee38eac6ed915b0d4eac203a37)
triggered [run 45388541130](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45388541130).
Windows Python 3.11 and 3.12 failed during the platform-neutral selection: the new
byte-exact stream fixtures inherited Windows LF-to-CRLF translation. The public
annotations establish those mismatches, not exact native pytest totals. The
original later desktop failure was not reached. The three fixtures now explicitly
disable translation; an additional cross-platform test requires exact CRLF bytes
when the stream explicitly requests translation. Production behavior and all
existing assertions remain unchanged. The final focused result is **35 passed,
20 deselected**, zero failures/errors/skips, **1.11 seconds**. The same wider
command reported **629 passed, 25 skipped, 4 deselected**, zero failures/errors,
**43.92 seconds**, including all 55 launcher cases. Native validation of this
test repair remains pending; the failed first attempt is not erased. The
authorized Issue #7 comment failed with `Forbidden` through GraphQL and REST;
its factual draft remains outside the repository and is not represented as posted.

**Native Windows regression result:** the repaired source
[`2ab543003681f06f666c19792402a4e378f9591a`](https://github.com/mtalhak003/FIRMAVEX/commit/2ab543003681f06f666c19792402a4e378f9591a)
subsequently **PASSED** the native Windows Python 3.12 job in
[automatic run 45389653686, job 138429664158](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45389653686/job/138429664158),
**2 minutes 50 seconds**. Public CI independently shows status `0` for the
platform-neutral and synthetic-desktop selections and all four completed-selection
phases. Original artifact/JUnit totals were not recovered, so native per-test
counts remain unverified. The earlier desktop failure did not recur; this does
not prove its original cause. This follow-up records actual native host
pytest/offscreen-Qt regression evidence only, not consumer acceptance, Batch 35
preflight completion, firmware execution or production-runtime qualification.
All six Python matrix jobs displayed success at that code revision; the separate
Ubuntu real-product job was still running, so whole-workflow success was not
claimed. The subsequent publication records this evidence with documentation-only
changes; it does not change the tested launcher or regression code.

## 2026-11-24 — Batch 41 qualification evidence and diagnostic reliability

**Date basis:** actual investigation, implementation/review and Linux validation,
November 24, 2026, Asia/Karachi. Normal Git dates and configured identity are kept;
no native qualification, development-hours or release claim follows.

**Starting evidence:** the approved detached worktree was clean outside excluded
evidence paths at
[`7b8dfd61a9fd64c550a74f9b9b29124d7e6e3995`](https://github.com/mtalhak003/FIRMAVEX/commit/7b8dfd61a9fd64c550a74f9b9b29124d7e6e3995),
matching remote `product/desktop-batch11`. README, current runtime/readiness plan,
threat model, CI and diagnostic contracts were reviewed. Public run/job pages for
aggregate run `45390608611` and Windows lifecycle run `45390608438` identify that
revision. Their original-artifact metadata API requests returned `Forbidden`;
failed Windows raw-log access was also forbidden. No original ZIP was retrieved,
hashed, reconstructed or substituted. Full evidence references and classifications
are in the [Batch 41 investigation](batch41-qualification-evidence.md).

**Confirmed observations and limits:** namespace preparation failed with bubblewrap
`RTM_NEWADDR: Operation not permitted`, after fixed quota checks passed. The nested
assessment was blocked, cleanup was recorded verified, and the outer gate
correctly failed. The current kernel/LSM cause remains unknown; historical AppArmor
denials are not this VM's audit evidence. Windows rejected the unchanged exact
QEMU 11.1.2 / GDB 18.1 profile before the first installer transition. Actual
versions, digests and packages in that historical run remain NOT PROVEN. Rolling
signed acquisition versus a frozen profile is a known structural conflict, not
evidence of a particular mismatch or permission to approve another runtime.

**Reproducible bug and repair:** trusted Python supervisor stubs demonstrated
that an aggregate cleanup interruption could be swallowed when an ordinary error
was pending; the persistence handler had the same pattern. The small repair
re-raises the new control exception, retaining prior diagnostic information.
An original pending control exception keeps priority; failed cleanup remains
unverified and no later probe is admitted. Added synthetic cases preserve both
ordinary-error and multi-fault behavior. No command, deadline, quota, guest code,
admission or isolation verdict was changed. This fixes cancellation integrity,
not the loopback denial.

**Future evidence visibility:** the Windows lifecycle CLI retained only a generic
public rejection although its private receipt already held the sanitized identity
comparison. A failure-only notice now reuses that projection, rebuilds expectations
from unchanged policy and explicitly says admission is rejected. Missing values
stay unknown; unsupported contracts and private extras are not copied. Projection
errors remain unavailable and new reporting controls propagate. Return code `1`,
success behavior, original receipts, acquisition and qualification policy are
unchanged. The Batch 40 console helper is reused. Only the new comparison is
sanitized; inherited raw diagnostics and lifecycle cleanup/persistence semantics
remain unchanged. Synthetic CLI tests dispatch no installer or runtime.

**Actual validation:** before edits, the existing installer/aggregate/namespace
selection passed **57 tests**, zero failures/errors/skips/deselections, **0.21
seconds**. Final combined focused validation passed **120 tests**, zero failures/
errors/skips/deselections, **0.33 seconds**, including 63 added cases. Individual
overlapping selections reported 42 aggregate passes and 71 installer passes;
these counts must not be summed. Wider relevant regressions reported **421 passed,
6 skipped**, zero failures/errors/deselections, **30.23 seconds**. Five skips
require native Windows; one local namespace-timeout case was blocked at UID-map
setup with `Read-only file system`. That is not the hosted loopback error.
Exact commands and groups are in the technical report. No local project regression
failure is invented from the intentionally reproduced cancellation defect.
The aggregate repair is
[`21bc0e83ff7f8f443cacd04a3cfde49bff2a1561`](https://github.com/mtalhak003/FIRMAVEX/commit/21bc0e83ff7f8f443cacd04a3cfde49bff2a1561);
the failure-only Windows notice is
[`2bfd66dfdb7fc455d3871280586f9fcef17bd632`](https://github.com/mtalhak003/FIRMAVEX/commit/2bfd66dfdb7fc455d3871280586f9fcef17bd632).

**Environment and next gates:** local Linux/Python 3.12.14 has bubblewrap but no
running systemd, administrator authority or writable unprivileged cgroup. The
privileged hosted contract cannot be established here. Obtain authorized exact-run
original archives and current audit evidence; inspect any future public Windows
identity notice as new CI observations, not recovery of missing historical facts.
No qualification issue is closed. Main, frozen research, protected evidence,
production admission/pins/signatures and host security remain unchanged. No other
checkout, runtime substitution, privileged probe or manual CI dispatch was used.

**Publication and fresh CI:** both code commits were pushed normally at
`2bfd66dfdb7fc455d3871280586f9fcef17bd632`. Fresh aggregate
[run 45418176318, job 138530038693](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45418176318/job/138530038693)
failed in **1 minute 1 second**, retaining the same loopback denial, passed fixed
quotas and verified cleanup. The fail-closed gate remains intact; the current
kernel/LSM cause and original artifact remain unverified. Final syntax, whitespace,
documentation links/references and static invariants were checked before the
documentation publication. No workflow success is inferred from a queued job.

**Related current audit evidence:** existing sibling namespace-diagnostic jobs
at both the original and new source revisions completed successfully and exposed
AppArmor `unprivileged_userns` denials for bubblewrap `setpcap` and `net_admin`.
Their containing release workflows were cancelled; successful diagnostic recording
does not establish working isolation. These are current observations on separate
VMs, not proof of the exact aggregate runner's cause. Public 3,500-character tails
do not recover full host/sysctl/case records. Exact job links and sanitized denial
fields are in the report. No policy change or new workflow dispatch occurred.
Native Windows Python 3.11/3.12 product regression jobs at `2bfd66df` also displayed
success and pytest status `0`; native JUnit counts remain unverified. The entire
seven-job product workflow subsequently displayed success. These CI observations
do not qualify Windows runtime identities, installer behavior or sandbox isolation.

**Fresh runtime identity result:** Windows lifecycle
[job 138530036955 in run 45418175773](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45418175773/job/138530036955)
failed admission at `2bfd66df` while successfully exposing the new notice. It
reported QEMU **11.1.3**, digest
`15368eeab939a3ffb29ffdf73572faa0ab180d76997d00d68ea077c938552c4c`
(version/hash both mismatch), and GDB **18.1**, digest
`4f9000b35fcd3f41e1fa6b6e530bb05e16e0c817b1b6ff19ad2a3647fbfb2efe`
(version matches, hash mismatches). The public JSON source binding, expected pins
and per-field comparisons were independently checked. Matching GDB version is
not matching identity. These fresh CI observations do not recover the historical
run's missing identities, original package inventory, signed closure or ZIP.
Production rejection and exit `1` remain intact; no runtime was promoted.

## 2026-11-25 — Batch 42 runtime evidence consistency and verification

**Date basis and recovery:** investigation/drafts began November 24; the existing
worktree was recovered and final validation performed November 25, 2026,
Asia/Karachi. The approved detached checkout and remote remained at
[`408ea67a901c4053d2a7c4ac4c3053c05ba0d4a6`](https://github.com/mtalhak003/FIRMAVEX/commit/408ea67a901c4053d2a7c4ac4c3053c05ba0d4a6).
All intended drafts survived; no reset, reconstruction, branch switch or discarded
work occurred. Existing configured identity and normal commit dates are retained.

**Evidence-access update:** the latest
[Issue #8 comment](https://github.com/mtalhak003/FIRMAVEX/issues/8#issuecomment-7137019684)
reports original Windows artifact `14933359923` from run `45420108864` and Linux
artifact `14933782277` from run `45420108955` retrieved and checked in another
environment. Reported ZIP digests/CRC checks, receipt source/phase consistency,
package inventory and aggregate cleanup are recorded in the
[Batch 42 technical report](batch42-runtime-evidence.md). These are attributed
original-artifact checks, not independently repeated here. This checkout's metadata
and direct ZIP requests still returned `Forbidden`, including both exact ZIP IDs
after recovery. No original bytes were reconstructed or evidence installer run.

**What changed in the evidence:** reported QEMU/QEMU-common packages are
`11.1.3-2`, and GDB/GDB-multiarch `18.1-4`. The failed Windows receipt records no
installer transitions; that does not imply no discovery subprocess executed.
QEMU version/hash mismatch and GDB hash mismatch remain enforced. Package revision
context and ZIP integrity do not authenticate vendor binaries, explain every
changed byte, establish ownership/DLL closure or approve a profile. The Linux
archive reportedly lacks same-host kernel audit data; separate-VM AppArmor records
are still not proof of its precise cause. Historical access failures are preserved.

**Minimal read-only implementation:** separate strict package-inventory syntax
parsing from the exact existing candidate pins. The candidate wrapper still rejects
the newly observed generation. Add a bounded receipt/inventory consistency assessor
that checks supplied digests/revision, known failed/empty-phase receipt fields and
policy-derived comparisons. It reuses existing lexical/path, stable-file, JSON and
console helpers, emits sanitized fixed-role metadata and preserves cancellation.
Unknown observed identities remain null. Source authenticity, publisher trust,
original ZIP provenance, binary ownership, closure, licensing and native capability
remain explicitly unassessed. Exit `0` means consistent records, never admission.
No ZIP extraction, network access, execution or evidence writing is performed.

**Independent verifier defect:** the outer aggregate check could accept an empty
check dictionary or truthy non-Boolean values. A strict completeness/type guard
now requires the existing twelve checks and supported schema/status/security
fields. It does not authenticate guest JSON or fix the recorded namespace denial.
Fixed guests, commands, quotas, deadlines, host controls and production pins are
unchanged. The product workflow adds only the new synthetic assessor test module;
it removes no assertion or limit.

**Actual tests and unsuccessful attempts:** initial existing-suite validation
reported **234 passed, 2 skipped**, zero failures/errors, **1.93 seconds**.
Recovered focused validation first reported **272 passed, 2 skipped**, **1.67
seconds**; initial wider validation reported **768 passed, 5 skipped**, **21.68
seconds**. Three missing-identity cases and an explicit source-authenticity label
were added after review. Final focused validation reported **275 passed, 2 skipped**,
zero failures/errors/deselections, **1.84 seconds**. Final wider validation reported
**771 passed, 5 skipped**, zero failures/errors/deselections, **21.23 seconds**.
Skipped prerequisites are the explicit native candidate workflow (two), NTFS
semantics, ARM tools and locally blocked UID-map setup. Counts overlap and are not
additive or a full repository suite. API denials are preserved as failed evidence
access; intentionally malformed fixtures are not fabricated original records.

**Review and limits:** independent review found no blocking findings. Existing
MEDIUM concurrent-parent-replacement limitations remain; stable capture is not an
atomic snapshot or hostile-filesystem isolation. Build-input verification passed.
Python syntax, bounded path/data-hygiene contracts, documentation references and
whitespace are validated for publication. Actionlint/standalone YAML parsing were
unavailable locally; automatic CI must validate actual platform behavior. Native
Windows qualification and original-artifact assessment were not performed here.

**Next gates:** obtain reviewed member files and digests through authorized
read-only intake, authentic package/signature sets with independent trust inputs
and actual runtime bytes, and separately scoped same-host audit correlation.
No runtime admission/pin/signing change, main or frozen-research modification,
protected-evidence access, manual CI dispatch, qualification closure or release
promotion is part of this work. Publication and issue updates must report actual
results and access limitations rather than imply that pending CI passed.

**Implementation references:** the strict aggregate verification is
[`9d5c4c57f2b7a08c79887573627214cac28e1597`](https://github.com/mtalhak003/FIRMAVEX/commit/9d5c4c57f2b7a08c79887573627214cac28e1597);
the read-only assessor, preserved candidate wrapper and CI selection are
[`69cbf9281ef17093b295ff138fe1bcde4d940aa1`](https://github.com/mtalhak003/FIRMAVEX/commit/69cbf9281ef17093b295ff138fe1bcde4d940aa1).
Both are meaningful scoped changes; no date, author or contribution activity was
fabricated. Two actual module-CLI smoke invocations against invented temporary
records returned the expected `0`/`2` statuses without changing input files.
Final static validation passed six Python AST parses, ten-file whitespace checks,
176 local links/23 anchors and 114 commit references. Nine fixed guest/candidate
contracts match the baseline; the workflow diff is exactly one added test-module
argument. Production admission/acquisition/signature pins and qualification
workflows remain unchanged. No original record assessor run is claimed.

**Native CI failure and test-only repair:** source `69cbf928` triggered
[product run 45564176037](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45564176037).
Windows Python 3.12 passed, and Windows 3.11 passed the platform-neutral selection
including the new assessor. Its later existing desktop writer-lock test failed
before application assertions: the parent observed an empty readiness file while
the child was still writing `locked`. Public annotations establish that fixture
race, not a production lock defect or exact native JUnit totals.
The repair
[`3d40ca1b7a2362a7b52d97fb3f9a589bc77b89c3`](https://github.com/mtalhak003/FIRMAVEX/commit/3d40ca1b7a2362a7b52d97fb3f9a589bc77b89c3)
publishes a closed complete marker by rename, rejects stale markers and preserves
the real Windows lock operations, exact parent assertion, deadlines and cleanup.
Five portable regressions reuse the same producer script; they do not establish
native locking. Final focused validation reported **285 passed, 8 skipped**,
zero failures/errors/deselections, **2.25 seconds**. Final wider validation reported
**781 passed, 11 skipped**, zero failures/errors/deselections, **21.61 seconds**.
The additional six skips require actual Windows. The failed CI attempt is
preserved; the repaired revision requires its own native evidence. No production
code or security control was changed to obtain a pass.
The repaired source was pushed normally at `3d40ca1b`; seven Python ASTs,
eleven-file whitespace, 176 links/23 anchors, 115 commit references and
`git diff --check` passed. The authorized Issue #8 update was attempted through
GraphQL and REST; both returned `Forbidden`. Its factual draft remains outside
the repository and is not represented as posted. Native repair results remain
separate from portable tests and the first failed run.

**Native repair result:** at exact source
`3d40ca1b7a2362a7b52d97fb3f9a589bc77b89c3`, the repaired automatic
[product run 45565508260](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45565508260)
passed native Windows
[Python 3.11 job 139039185813](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45565508260/job/139039185813)
and [Python 3.12 job 139039186007](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45565508260/job/139039186007).
Public job headers show successful completion and retained/session pytest statuses
`0` for the new platform-neutral module and later synthetic-desktop checks.
Original native JUnit counts remain unverified. All six matrix jobs displayed
success; the separate Linux real-product job and overall workflow completion were
still pending at inspection. This scoped native host evidence does not assess the
original ZIPs, qualify vendor binaries or establish consumer/firmware/sandbox
acceptance. The documentation publication preserves the tested code and the
failed first attempt; no passing result is fabricated for a later revision.

## 2026-11-26 — Batch 43 bounded original-artifact integrity intake

**Date and starting state:** November 26, 2026, Asia/Karachi. The approved
detached worktree and remote development branch both matched
[`258ae57d7ecbd4f66c63ea1363bb3d80ed3cea70`](https://github.com/mtalhak003/FIRMAVEX/commit/258ae57d7ecbd4f66c63ea1363bb3d80ed3cea70).
There were no changes in the inspected scope. Existing work, ordinary Git dates
and configured identity were preserved; no other checkout or protected evidence
was inspected. [Issue #9](https://github.com/mtalhak003/FIRMAVEX/issues/9) tracks
the scoped work. The [Batch 43 report](batch43-artifact-integrity.md) records exact
commands, identities, source links and limitations.

**Recovered evidence versus missing inputs:** Issue #9's November 25 comments
report ten standalone prototype tests, twelve Windows and fourteen Linux member
identities, and original ZIP/member checks in another environment. The supplied
prototype package, full manifests and original ZIPs were absent from the available
intake. Both exact original-artifact ZIP requests returned `Forbidden` here;
no original was reconstructed or its checks represented as independently repeated.
Only reported selected member digests are documented, with attribution and no
invented sizes. Current public CI status is separate from archive authenticity.

**Implementation and reasoning:** the successful Windows-candidate verifier
has deliberately specific schema and root contracts. A separate read-only
manifest-pinned ZIP/member integrity component fills the failed-artifact intake
gap without relaxing those contracts or duplicating receipt/package/PE semantics.
It requires an independently reviewed manifest digest, bounds compressed and
expanded data, validates all local/central entry structures, names, CRCs and
complete raw-DEFLATE consumption, and compares selected expected size/digests.
Complete versus partial inventory is explicit. No member is extracted or executed.
Reports contain fixed classifications, bounded declared source IDs, hashes,
counts and selected indices; private paths/names and raw diagnostics are omitted.
Existing stable-file helpers provide observable before/after checks, not an atomic
snapshot or hostile-parent-replacement containment. Source/run declarations,
ZIP integrity and vendor authenticity remain distinct.

**Failures found before publication:** a crafted draft probe showed Python's
`ZipExtFile` could accept a forged smaller advertised size and matching prefix CRC.
The new checker now validates actual bounded DEFLATE EOF, consumption, size and
CRC directly. A second independent review found a LOW unsupported-ZIP64 policy
gap via a forged low version and central extra-field override. Extra-field
validation and five regressions close it. A stale test hook was corrected to
guard the actual decoder. Neither draft defect is portrayed as original-artifact
evidence or a modified production qualification policy.

**Actual portable validation:** Linux/Python 3.12.14, existing environment.
Initial existing regressions: **377 passed, 1 skipped**, **7.08 seconds**.
Final new module: **173 passed**, zero skips/failures/errors, **0.42 seconds**.
Final focused selection: **550 passed, 1 skipped**, **7.63 seconds**.
Final wider relevant selection: **1,367 passed, 11 skipped**, **29.86 seconds**.
Both selections had zero failures, errors and deselections. The independent
review selection reported **23 passed, 149 deselected**, **0.29 seconds**.
These overlapping counts are not additive and are not the full repository suite.
Earlier draft counts and repairs remain in the technical report. Skips require
explicit native candidate dispatch, Windows sharing/locking/NTFS, ARM tools or
unavailable namespace admission (`bwrap` UID-map read-only-filesystem failure).
No Windows success is inferred from Linux tests. Two real module-CLI smoke calls
against invented fixtures returned `0`/`2` and left inputs unchanged.

**Publisher-source investigation:** independently retrieved immutable MSYS2
documentation and official source recipes support full upgrades, recursively
compatible older dependencies, and declared QEMU `11.1.3-2` / GDB `18.1-4`
generations. Pinned URLs and text digests are in the report. Text/recipe agreement
does not authenticate binary archives, establish installed-file ownership, prove
DLL closure or fulfill license/source delivery. No vendor binary was downloaded
or executed, no rolling downgrade was recommended and no trust material invented.

**Publication and next gates:** implementation commit
[`3c4ba13c784fb5f64e674d8ec9023fa57d199173`](https://github.com/mtalhak003/FIRMAVEX/commit/3c4ba13c784fb5f64e674d8ec9023fa57d199173)
was normally fast-forward pushed and remote SHA verified. The existing seven-job
product workflow adds only the new synthetic test selection; it removes no checks.
Build-input verification and PyYAML 6.0.3 parsing passed; actionlint and PowerShell
were unavailable. Final documentation checks and resulting automatic CI are
recorded separately when actually observed. No manual dispatch, main/frozen
research change, runtime/admission/signing change or qualification occurred.
Original intake, authentic package/signature/ownership and license closure,
same-host correlated audit evidence and consumer/native qualification remain
blocked or unassessed. Issue updates must retain access failures and these scopes.

**Fresh observation and access failure:** the starting revision's
[product run 45566579906](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45566579906)
now shows all seven jobs successful, distinct from new-checker validation.
New-source automatic [product run 45691432972](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45691432972)
and [lifecycle run 45691432964](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45691432964)
must retain their actual completion status. New-source
[aggregate job 139477611997](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45691433080/job/139477611997)
failed in 27 seconds with the unchanged loopback denial, blocked namespace and
recorded descendant cleanup. No host-policy cause is inferred. GraphQL and REST
attempts to post the authorized Issue #9 update both returned `Forbidden`; no
comment was posted. Final documentation validation checked 175 local links,
23 anchors and 115 local commit references; whitespace and Python syntax passed.
No unavailable original or pending CI result is presented as a pass.

**Native fixture failure and repair:** first-source Windows Python 3.11 and 3.12
jobs in run `45691432972` failed the crafted-backslash refusal test. Native
`ZipInfo` normalized the fixture's backslash before writing the ZIP, so the
refusal guard received safe archive bytes. The test-only repair
[`7007cb9a2de2e13b29973630b3bdbb411e9d600d`](https://github.com/mtalhak003/FIRMAVEX/commit/7007cb9a2de2e13b29973630b3bdbb411e9d600d)
preserves the crafted raw ZIP name and compression method and adds a portable
Windows-constructor/raw-header regression. All rejection assertions and production
code are preserved. Pre-repair Linux counts were 172 new, 549 focused/1 skipped
and 1,366 wider/11 skipped; they were not native Windows qualification. Final
counts above include the repair. The next automatic
[product run 45692212087](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45692212087)
requires its own results; no manual dispatch occurred. Fresh first-source Windows
lifecycle failure-only diagnostics still show QEMU version/hash and GDB hash
mismatch before installer transitions. Linux lifecycle success is separate.
Independent fixture-repair review reported **15 passed, 158 deselected**, **0.18
seconds**, with no weakened checks. A supplementary stdlib source-shape probe
failed twice because normalization was factored into `_sanitize_filename`;
inspection located the helper and the behavioral regression remains passing.
These failed inspection assumptions are separate from project-test results.

**Repaired native host results:** at source `7007cb9a`, all six matrix jobs in
run `45692212087` passed. Windows
[Python 3.11 job 139480319549](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45692212087/job/139480319549)
and [Python 3.12 job 139480318460](https://github.com/mtalhak003/FIRMAVEX/actions/runs/45692212087/job/139480318460)
passed the new selection, debugger, package build/installed-package checks,
synthetic desktop, smoke and retention steps. Both Ubuntu jobs and both macOS
preview jobs passed. Original JUnit counts remain unverified; native Windows
firmware/runtime and consumer acceptance do not follow. The separate repaired
Linux real-product/research job was still running at this observation; the
first-source Linux real-product/research/installed-CLI job had fully passed.
No pending result is substituted for a completed run or qualification.

## 2026-11-28 — Batch 44 runtime provenance and complete-set verification

**Starting state and objective:** November 28, 2026, Asia/Karachi. The approved
detached worktree and remote development branch both matched
[`611dcf71e1858f3efc96b945c388510e3de90a35`](https://github.com/mtalhak003/FIRMAVEX/commit/611dcf71e1858f3efc96b945c388510e3de90a35),
with no changes in the inspected scope. Existing work, configured identity and
ordinary commit dates were preserved. [Issue #10](https://github.com/mtalhak003/FIRMAVEX/issues/10)
tracks authenticated Windows provenance and separately correlated Linux audit
evidence. The [Batch 44 technical report](batch44-runtime-provenance.md) records
exact sources, commands, test outcomes and limits. No other checkout or protected
evidence was inspected.

**Original-input access and evidence:** exact required QEMU `11.1.2` and GDB
`18.1` executable hashes remain unchanged. Neither matching authenticated payload
nor complete compatible archive/signature/dependency set was recovered. MSYS2
index/package/documentation requests failed at the CONNECT proxy with HTTP 403;
an escalated official-index retry returned the same result. GitHub artifact and
issue APIs returned `Forbidden`, while public issue/job HTML and official Git
sources were readable. These failures do not prove that old packages do not
exist. The previously guessed QEMU `11.1.2-1` filename remains a probe, not an
authenticated package identity. No archive or original was fabricated.

**Independently inspected published material:** pinned MSYS2 recipes still declare
QEMU `11.1.3-2` and GDB `18.1-4`. The official keyring repository's published
public `.gpg`, trusted and revoked data were retrieved outside the repository and
hashed. They were not imported, activated or independently designated trusted;
the advertised signed tag was not cryptographically authenticated. Source recipe
`validpgpkeys` are not binary-package signer approval. Recipe declarations,
published keys, version strings and `pacman -Qo` path metadata do not establish
archive-to-installed ownership, DLL closure or license/source-delivery clearance.

**Demonstrated engineering defect and repair:** five synthetic regressions failed
against the existing package verifier when a later package processing step changed
the manifest, an earlier archive/signature, original trust database, or a missing
public-keyring file. The verifier could still return its old lock. The repair
rechecks the entire selected set's hashes, sizes and file identity metadata before
success, including fixed keyring files observed absent. It adds optional event
cancellation to hashing and existing supervised verifier commands, enforces the
existing deadline through final capture, and preserves control-flow exceptions
during process and temporary cleanup. Existing lexical/path restrictions are
reused before input access. The lock schema, signature algorithms/allowlist,
candidate roots, runtime admission/pins and resource controls remain unchanged.
This is a consistency repair, not a demonstrated signature/admission bypass or
new publisher authentication. Originals remain read-only; existing independently
pinned verification tools and private temporary keyring copies retain their scope.

**Actual tests, including unsuccessful attempts:** Linux x86-64/Python 3.12.14.
Initial existing selection: **162 passed**, zero skips/failures, **0.66 seconds**.
Intentional RED selection: **5 failed, 41 deselected**, **0.14 seconds**, proving
the input-set gap before implementation. An early expanded run reported **84
passed, 12 failed**, **0.89 seconds**: the synthetic temporary-directory proxy
still modeled its old context-manager interface and lacked `.name`/`.cleanup()`.
The proxy was aligned with the actual public protocol; all cleanup assertions
were retained. An intermediate run reported **96 passed**, **0.59 seconds**.
Final package module: **123 passed**, no failures/errors/skips/deselections,
**0.67 seconds**. Final focused selection: **420 passed, 1 skipped**, **1.74
seconds**. Final wider selection: **1,449 passed, 11 skipped**, **29.97 seconds**.
Focused/wider selections had zero failures/errors/deselections. Independent
review reported **61 passed, 62 deselected**, **0.32 seconds**, with no blocking
finding. Counts overlap and are not a complete repository suite or native Windows
package verification. The existing real GnuPG test uses a synthetic local key,
never MSYS2 trust. Skips require native candidate dispatch, Windows/NTFS, ARM tools
or locally blocked UID-map namespace admission. No firmware or installer was run
by local validation. Missing tools and historical failures are retained.

**Separate Linux finding:** exact public starting-revision annotations confirm
CPU/process/OOM checks passed and namespace boundaries failed at the bubblewrap
loopback `RTM_NEWADDR` message, with recorded child/unit cleanup. The aggregate
job contains no same-host boot/time/PID/unit-correlated kernel decision. Existing
namespace diagnostics are collected on another VM. Pinned upstream source
clarifies the reported operation but is not bound to the actual CI binary or
kernel/LSM cause. No same-host cause is invented from sibling AppArmor records;
no privilege expansion, new probe, sysctl/policy change or isolation weakening
was performed. Additional collection needs separately reviewed authorization.

**Publication and remaining gates:** substantive implementation
[`d7b9420a2d66cb57e48e75c762cdd249947701c1`](https://github.com/mtalhak003/FIRMAVEX/commit/d7b9420a2d66cb57e48e75c762cdd249947701c1)
was normally fast-forward pushed and remote SHA verified. Build-input checks,
Python syntax and whitespace passed; metadata/signature/dependency algorithms
and the successful record AST match the baseline. No workflow was changed or
manually dispatched; actionlint and PowerShell are unavailable. Existing Linux
CI selects the updated package tests; unchanged Windows matrix selection does
not establish native execution of this verifier. Automatic CI and issue-update
outcomes must retain their actual scopes. Obtain authenticated archives/signatures,
independently approved trust inputs, exact binary ownership/DLL/license closure
and same-host audit evidence before any qualification decision. The inherited
MEDIUM hostile-parent-replacement/non-atomic limitation remains. Main, research,
protected originals, signing, production pins/admission and release status are
unchanged.

**Access and first automatic-CI outcome:** fresh
[aggregate job 140945346107](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46134066330/job/140945346107)
failed with unchanged loopback rejection, passed fixed quota checks and recorded
cleanup. No kernel cause is inferred. The existing Linux all-product CI step
passed, including the updated package module; research regressions were still
running at that observation. Windows host matrix results are distinct from
package-verifier execution because its module is not in that selection.
GraphQL and REST attempts to post Issue #10 both returned `Forbidden`; no comment
was posted. Documentation validation checked 174 local links, 23 anchors and
117 local commit references; final Python syntax and whitespace checks passed.
All six host matrix jobs in
[new product run 46134066323](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46134066323)
subsequently displayed success, including Windows Python 3.11/3.12 and Ubuntu;
macOS remains preview. The separate Linux research job was still pending at
inspection, after its all-product tests passed. These observed statuses do not
authenticate vendor archives or establish native Windows package verification.
The Linux job subsequently completed all research and installed-CLI steps, and
the overall product workflow displayed **SUCCESS**, **7/7 jobs**, **5m58s**.
This completed source-CI observation does not approve the runtime or replace
missing authenticated package and same-host audit inputs.
Fresh [Windows lifecycle job 140945345880](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46134066333/job/140945345880)
then confirmed the unchanged QEMU version/hash and GDB hash mismatch before
installer transitions; the Linux lifecycle job passed. Passing product host
regressions and failing qualification gates are both retained.

## 2026-11-30 — Batch 45: chosen-input ARM execution and RV32 load-map validation

**Date/evidence basis:** current implementation and Linux developer validation,
reported in Asia/Karachi. Starting revision
[`68e7810337a96ed092858f6a53779ea61245c80b`](https://github.com/mtalhak003/FIRMAVEX/commit/68e7810337a96ed092858f6a53779ea61245c80b).
On resumption the approved worktree was clean; interrupted planning had not
created implementation drafts. Existing work was preserved. See the
[operator and validation guide](batch45-47-product-workflows.md).

**Implemented and reasoning:** an additive supervised `observe` command requests
one exact ARM vector without pretending it is a search or a saved-trigger replay.
It reuses the firmware lifecycle and evaluator-owned budget/accounting, records
the requested vector, supports cancellation and retains restart/reproduction and
read-only inspection/export semantics. A negative result explicitly applies only
to this vector. RV32 validation now checks actual physical loading, segment
overlap/file bounds and an executable file-backed entry, preventing unsupported
maps from reaching QEMU. Original board/firmware, research and runtime admission
remain unchanged.

**Actual validation and failed attempts:** Debian Linux x86-64/Python 3.12.14.
The focused real/synthetic selection passed **161 tests**, zero failures/errors/
skips/deselections, **14.17 seconds**. It includes real positive/negative ARM
sessions, supervised CLI, reproduction/export/cleanup and existing real RV32/HDL
regressions. An initial command referenced a nonexistent node and exited 4 with
no tests run; the corrected module selection passed. The broader
`tests/product tests/backends` selection passed **2,950 tests, 13 skipped**,
zero failures/errors/deselections, **100.54 seconds**. Selections overlap and
are not a complete repository suite. Skips require native Windows/NTFS, explicit
candidate dispatch or unavailable UID-map namespace admission. Tool-cache checks
used authenticated Debian metadata and fresh authenticated GDB data, excluding
unbound old bytecode; they do not establish full host-library closure or runtime
qualification. Independent review also identified an interrupted-observation
metadata consistency gap; its repair and regression coverage are recorded in the
guide before publication.

The final repaired focused selection passed **178 tests**, zero failures/errors/
skips/deselections, **14.47 seconds**; the owned services/worker/protocol/CLI/store
selection passed **281 tests**, **1.54 seconds**, with no failures/errors/skips/
deselections. Observation declarations are checked before recovery/inspection
even when accounting is unknown, so inconsistent metadata cannot silently
broaden restart to search. The 2,950-test run predates this final repair and is
retained with that scope. Syntax/build-input/whitespace and local documentation
checks passed; PowerShell and actionlint were unavailable.

**Remaining boundaries:** native Windows/macOS/WSL testing is not established by
this Linux evidence. Windows QEMU/GDB pins, strict admission, signatures, resource
controls, fail-closed isolation and the inherited MEDIUM concurrent-path-
replacement limitation remain. No research campaign, protected archive or main
was touched; no workflow was manually dispatched. Subsequent CI observations
must retain their exact commit and test scopes.

## 2026-11-30 — Batch 46: retain diagnostics for invalid completed HDL verdicts

**Objective and implementation:** following Batch 45
[`16dd7d7db9b33dc7765ec5b5aec4cf6f5ab6c4ca`](https://github.com/mtalhak003/FIRMAVEX/commit/16dd7d7db9b33dc7765ec5b5aec4cf6f5ab6c4ca),
remove one early return that discarded generated waveforms and skipped final
artifact/tool checks when a completed Icarus simulation lacked a valid verdict.
Completed invalid verdicts now traverse existing bounded validation and waveform
retention/export while remaining `invalid_output`. No result-marker, artifact,
process, runtime admission or trust policy is relaxed. See the
[workflow guide](batch45-47-product-workflows.md#batch-46-keep-waveforms-from-completed-invalid-hdl-verdicts).

**Actual development evidence:** Linux/Python 3.12.14 and actual Icarus/vvp 12.0.
The eight new regressions failed before the fix (**8 failed, 1.00 second**), then
passed (**8 passed, 0.96 seconds**). Three real simulations verify malformed
verdicts, VCD export/checksums, unchanged source and child reaping; five synthetic
cases exercise unsafe artifacts and tool changes. The related security/backend
selection passed **190 tests, 9 deselected**, **8.83 seconds**, zero skips/failures/
errors. Counts overlap. Native Windows/macOS and timeout-partial-waveform
retention remain unproven; no hardware validation or research campaign was run.
The inherited concurrent-path-replacement limitation and qualification blockers
are unchanged.

The final unfiltered HDL/backend/process/artifact security selection passed
**199 tests**, zero failures/errors/skips/deselections, **15.25 seconds**, including
real processor tests. Python syntax, scoped links/references and whitespace
passed. Automatic CI observations remain separate from this local validation;
no workflow was changed or manually dispatched.

## 2026-11-30 — Batch 47: complete desktop chosen-input and saved-result workflow

**Objective and implementation:** build on published Batch 45
[`16dd7d7db9b33dc7765ec5b5aec4cf6f5ab6c4ca`](https://github.com/mtalhak003/FIRMAVEX/commit/16dd7d7db9b33dc7765ec5b5aec4cf6f5ab6c4ca)
and Batch 46
[`4e7cf484ad1aaaa3fbcd84383d7ec71809656904`](https://github.com/mtalhak003/FIRMAVEX/commit/4e7cf484ad1aaaa3fbcd84383d7ec71809656904).
The ARM desktop now exposes the supervised single-vector operation with bounded
parsing, explicit one-attempt progress, requested-input display, cancellation and
existing inspection/reproduction/export. Search settings remain saved separately.
Both workspaces retain the current validated result and its export source when
opening another saved run fails, cancels or is refused. Only a successful
inspection changes the displayed result/path association. See the
[operator workflow](batch45-47-product-workflows.md#batch-47-choose-observe-inspect-and-export-in-the-desktop).

**Repairs and unsuccessful attempts:** an initial new real-GUI test asserted
readback at the wrong existing receipt nesting and failed; its assertion was
corrected without changing runtime evidence. Independent review found stale
trigger/evidence labels on a subsequent failed observation; production reset and
a regression fixed this. A second review found no blocking defects and identified
imprecise restart wording, corrected to distinguish repeating one vector from
restarting search. The review selection passed **76 tests**, **5.71 seconds**,
zero failures/errors/skips/deselections. Two broader validation processes lost
their final output during an environment disconnect; no completion result is
claimed for them. Drafts survived and were preserved, and fresh logged runs were
started after recovery. Dates are current Asia/Karachi reporting dates, not
backdated commit metadata.

**Evidence boundaries:** Linux offscreen Qt and actual trusted ARM guest execution
are distinct from synthetic GUI state tests, native Windows, consumer usability,
frozen/installed acceptance and production runtime qualification. Existing
Windows pins/admission, namespace restrictions, signing, research, main and the
inherited MEDIUM concurrent-path-replacement limitation remain unchanged. No
manual CI dispatch or research campaign was performed.

**Published earlier-batch CI observation:** Batch 45 product
[run 46301581667](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46301581667)
and Batch 46 product
[run 46301702713](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46301702713)
each completed **7/7 jobs successfully**, confirmed from the exact-revision public
run and job pages. They include host Windows/Ubuntu/macOS regressions and Ubuntu
real-firmware/research tests, not Windows/macOS runtime qualification. Separate
Batch 46 aggregate and Windows lifecycle gates retained namespace denial and
runtime identity rejection; release workflows displayed cancelled. Batch 47
results must be inspected separately after its publication.

**Final actual local validation:** `QT_QPA_PLATFORM=offscreen`, Python 3.12.14,
the checked offline developer tools and disabled bytecode/pytest caches. The
product/backend/desktop selection with required real-runtime flags passed
**3,431 tests, 22 skipped**, zero failures/errors/deselections, **174.31 seconds**.
The complementary research selection passed **1,365 tests**, zero failures/errors/
skips/deselections, **169.15 seconds**. Together they cover all `tests` directories
in two commands: **4,796 passed, 22 skipped**. A final post-warning-change synthetic
GUI rerun passed **30 tests**, **2.27 seconds**; overlapping counts are not added.
The new GUI cases include actual ARM positive/negative execution, single-attempt
receipts, reproduction, cancelled admitted accounting, cleanup and report
checksums. Skips require actual Windows/NTFS/macOS behavior, explicit candidate
dispatch or unavailable UID-map namespace admission. Existing packaging and
security checks remained enabled. Syntax/build-input/links/anchors/references/
whitespace passed; actionlint, PowerShell and native Windows/macOS were not run.
No generated image, simulator output or test evidence is intended for Git.

## 2026-11-30 — Batch 48: demonstrated cross-backend execution and report context

**Objective and date basis:** current development and Linux validation, reported
in Asia/Karachi, from
[`fb0a27b16a0eb10848c53da8a7165c76e62de694`](https://github.com/mtalhak003/FIRMAVEX/commit/fb0a27b16a0eb10848c53da8a7165c76e62de694).
Local and remote checkpoints matched; the approved detached worktree was clean
outside deliberately excluded protected paths. See
[Batch 48 report and reproducible procedures](batch48-end-to-end-validation.md)
and [Issue #12](https://github.com/mtalhak003/FIRMAVEX/issues/12).

**Reproduced repair:** starting a processor/HDL execution or reproduction retained
the previous run's successful export path after changing the selected run.
Three synthetic cases failed against the baseline (**3 failed, 0.49 seconds**).
The GUI now clears that confirmation with the new result context and restores it
only if dispatch is refused and the prior selection remains active. Twenty-eight
synthetic cases and two actual RV32/HDL GUI cases cover outcome/failure/cancellation,
refusal rollback, explicit trust, reproduction, reinspection and changed-waveform
export rejection. No backend verdict, accounting, runtime pin or admission rule
was changed. Independent review found no blocking regression.

**CI gap and repair:** the current product Ubuntu job previously installed only
ARM tools, allowing real RV32/HDL checks to skip. It now installs signed Ubuntu
distribution dependencies for all three backends and requires both real-runtime
flags throughout its selections. The six-host matrix, action pins, timeout and
all qualification gates are unchanged. Workflow contract regressions initially
reported **2 failed, 7 passed, 0.10 seconds**; after repair the related build-input/
packaging selection passed **31 tests, 0.15 seconds**. Native execution of the
changed workflow must be assessed from its subsequent exact-revision CI run.

**Actual functional evidence:** trusted original ARM `(2, 1)` / `(2, 0)` returned
configured failure / no configured failure with one charged evaluator attempt
each. Real RV32 returned triggered / passed for those vectors. Real Icarus
returned passed for the bundled counter and invalid output with a retained VCD
for a missing verdict. Three explicit fresh replays matched; six exported report
inventories matched their files. An unsupported RV32 physical load address was
rejected statically, never executed, and retained the existing infrastructure-
failure classification with an explicit ELF error. The separate developer-only
plan/results/commands and tool provenance remain private under `/tmp`; baseline
HEAD plus uncommitted source changes were honestly recorded. These observations
are not frozen-campaign results or a global physical-execution count.

**Validation:** Debian x86-64/Python 3.12.14, PySide6 6.11.1, offscreen Qt and
authenticated cached tools. The prior temporary provenance folder was missing
after environment refresh, so signed-index/package/payload checks were repeated
before execution; old unbound GDB caches were preserved and excluded. Real-tool
focused selection: **182 passed, 57.17 seconds**. New real GUI cases: **2 passed,
6.90 seconds**. Synthetic plus related GUI selection: **172 passed, 12.37 seconds**.
Independent review selection: **67 passed, 4.48 seconds**. All had zero failures/
errors/skips/deselections after repairs. Final product/backend/desktop:
**3,464 passed, 22 skipped, 186.68 seconds**. Complementary research selection:
**1,365 passed, 167.56 seconds**. Together they cover all test directories in two
commands: **4,829 passed, 22 skipped**, zero failures/errors/deselections;
overlapping focused counts are not added. Skips require native Windows/macOS,
explicit candidate workflows or unavailable UID-map namespace admission. Syntax,
build-input, YAML, documentation and whitespace checks passed; actionlint and
PowerShell are unavailable and were not run.

**Remaining limits/publication:** the public Issue #12 body and baseline CI were
read, but GitHub GraphQL/REST reads returned `Forbidden`; any later issue-comment
attempt must retain its actual outcome. Native Windows/macOS execution, consumer
and installed acceptance, publisher/DLL/license closure and hostile containment
remain separate unproven gates. The inherited MEDIUM concurrent-parent-replacement
limitation and fail-closed namespace/runtime behavior remain. Main, frozen
research, protected archives, signing and production pins/admission are untouched.
No manual workflow dispatch or release promotion is authorized by this work.

## 2026-11-30 — Batch 49: packaged offline-first Linux demonstration

**Objective and evidence basis:** current implementation and trusted Linux
validation, reported in Asia/Karachi, from
[`019a7f014e4cc0dd158cca9f729334efca8b5a01`](https://github.com/mtalhak003/FIRMAVEX/commit/019a7f014e4cc0dd158cca9f729334efca8b5a01).
Local/remote HEAD matched and the inspected worktree was clean. An environment
disconnect later interrupted work; all nine then-existing draft/modified paths
survived and were preserved, with no reset or reconstruction. The already
authenticated cached tool identities were rechecked before real execution.
See [Batch 49 guide](batch49-offline-linux-demo.md).

**Implemented:** `firmavex-demo preflight`, `run --output NEWDIR` and `verify DIR`
reuse existing supervised services, runtime admission, receipts and export.
The fixed compiler-free plan covers ARM/RV32 positive and negative observations,
HDL pass and missing-verdict invalid output, with six inspected/exported results.
An MIT testbench adds the invalid verdict sample. The runner retains bounded
relative hash inventories and exact input/readback, tool identity, accounting and
result/report consistency; cancellation and failures remain unsealed with markers.
Portable verification requires no tools and writes nothing. CLI and samples are
packaged in the Python wheel/source distribution; trusted host runtimes, Python
dependencies and optional GUI remain separate prerequisites.

**Packaging and rationale:** existing packaging fixtures built controlled source
copies outside the checkout and checked installed resources/entry points. The
Ubuntu CI delivery step likewise builds only explicit allowed source directories,
rejects links and emits a commit-named wheel/sdist/README artifact with SHA-256
checksums. It does not upload the workspace, runtimes or private demonstration
outputs. No signing, standalone-installer or bit-identical-build claim is made.
The GUI walkthrough uses existing project, observation, configuration, history,
cancellation, reproduction and export controls rather than adding unsupported UI.

**Failed attempts and repairs:** an initial actual integration run reported
**5 passed, 2 failed, 10.94 seconds**: test assertions expected a generic path
exception and a cancelled `summary.json`, while the implemented contract uses
`ProductError(output_exists)` and `FAILED.json`. Those assertions were aligned
while retaining no-probe/no-overwrite and preserved-accounting checks. A later
selection reported **67 passed, 1 failed, 16.41 seconds** because rejection of a
partial archive with no inventory raised `FileNotFoundError`; the test now accepts
the documented filesystem/validation failure classes and explicitly requires
failure/incomplete markers and no inventory. No failing safety assertion was
removed. Review found a genuine draft protected-path spelling defect: duplicate
slashes, dot components and HOME expansion could evade the raw spelling guard.
The normalized lexical guard now rejects those paths before filesystem checks;
tests use synthetic strings/sentinels, never protected evidence. Additional draft
hardening detects inventory changes during verification and retained-input
contradictions even after an outer inventory is rewritten, bounds listing before
allocation, and preserves control-flow exceptions and an incomplete marker when
failure-evidence persistence fails. The inherited hostile-parent-replacement
limitation remains explicit. One optional CI inspection script assumed every step
had a name; its lookup was corrected without weakening workflow checks.

**Focused actual validation:** Linux x86-64/Python 3.12.14 and checked QEMU 10.0.13,
GDB 16.3 with Python 3.13.5/hashlib, and Icarus/vvp 12.0. Core units passed
**42 tests, 0.14 seconds**; independent core/CI review selection passed **52 tests,
0.22 seconds**, with no blocking finding. Final focused selection passed
**69 tests, 24.64 seconds**, zero failures/errors/skips/deselections. It includes
two complete actual six-case demos (source and installed wheel outside checkout),
copied read-only archives with tools disabled, real between-case cancellation,
tampered/extra/missing files, rewritten inventories and installed static resources
without subprocess/network/Qt imports. Earlier package/CI selection passed
**15 tests, 5.76 seconds**; final staging/CI contract checks passed **10 tests,
0.11 seconds**. These selections overlap and are not additive.

**Unchanged boundaries:** no production pins/admission, signing, isolation,
firmware, frozen research, main or protected/original evidence changed. Hashes
are consistency checks, not publisher/guest authenticity or atomic filesystem
snapshots. Windows/macOS runtime and consumer/frozen/installed qualification,
hostile containment and the MEDIUM concurrent-parent-replacement limitation
remain separate. No workflow was manually dispatched; subsequent artifact and CI
results require the exact published revision.

**Final wider validation:** `QT_QPA_PLATFORM=offscreen` and both required-runtime
flags retained all applicable checks. Product/backend/desktop:
**3,520 passed, 22 skipped, 207.30 seconds**. Complementary research:
**1,365 passed, 170.89 seconds**. Across all test directories in two commands:
**4,885 passed, 22 skipped**, zero failures/errors/deselections. Skips require
actual Windows/macOS or explicit native candidate workflows, plus unavailable
UID-map namespace admission; none substitutes a mock for real demo execution.
Syntax/TOML/YAML/build-input/documentation/whitespace checks passed. The remaining
package staging contract rerun passed **10 tests, 0.11 seconds** after adding
explicit source allowlists and link refusal. No protected directory was scanned
to create the package. Local suite logs remain outside Git under
`/tmp/firmavex-batch49-final-validation/`. Native Windows/macOS, signing,
standalone installers and hostile-filesystem isolation are not validated here.

The new CI staged-copy/offline-build/checksum commands were executed locally in
a fresh private build directory and passed, producing a wheel, source archive,
standalone guide and `SHA256SUMS`. Evidence remains outside Git under
`/tmp/firmavex-batch49-package-j43rouvm/`. These are developer-built bytes, not a
substitute for the subsequent original GitHub artifact; no cross-build byte
identity or runtime redistribution is asserted.

**Delivery clarification:** the product retains development version `0.3.0.dev2`.
The offline install command explicitly replaces the application wheel with
`--force-reinstall --no-index --no-deps` so an existing same-version development
installation does not cause pip to skip the new console entry point. This is a
manual dedicated-environment instruction, not automatic installation by preflight
or relaxed runtime admission. Projects/results remain outside that environment.
A controlled private same-version installation with a missing demo launcher
reproduced the skip: ordinary offline pip installation left it absent, while the
explicit offline reinstall restored it. This was a separate installation check,
not an additional pytest pass count or a user-environment modification. Evidence
is under `/tmp/firmavex-batch49-reinstall-n0kwkyvp/`.

## 2026-11-30 — Batch 50: report reproducibility and focused main integration

**Objective and evidence:** inspect divergence and deliver a useful, independently
testable main-compatible fix without importing unfinished product infrastructure.
Verified main `0cd4fc8ada05a45d0b01146fc7eb36e5dff066c7` and development
`4488081e3c21e73b5772786bc263894bbb596c79` share ancestor `4cdedd2`; Git records
seven documentation/merge commits unique to main and 150 product-development
commits unique to development. A separate main-based branch preserves that
boundary. See [Batch 50 evidence and approval requirements](batch50-main-integration.md).

**Implemented and rationale:** legacy report generation previously minimized
after a completed replay even if the observations did not reproduce the configured
failure. One guard now requires both replay success and reproducibility, preserving
discovery/replay counts and leaving the minimum unset with zero minimization work
otherwise. Six synthetic cases cover negative/mixed replay, unchanged positive
output, infrastructure failure and original control-flow exceptions. The two
original real-report tests remain unchanged. Main candidate
[`383df2863b79c20fec83a97a2b37ff6cdf643dea`](https://github.com/mtalhak003/FIRMAVEX/commit/383df2863b79c20fec83a97a2b37ff6cdf643dea)
adds only that guard, tests and an independent Python 3.11/3.12 CI selection.
Development receives the same guard/tests, with no full-branch merge. Frozen
experiment/evaluator paths, predicates, corpus and protocols are unchanged.

**Failed attempts and actual validation:** the baseline RED selection reported
**2 failed, 4 passed, 2 deselected, 0.06 seconds**. The corrected isolated-main
suite passed **1,371 tests, 167.76 seconds**, with no failures/errors/skips/
deselections; final synthetic/integrity selection passed **30 tests, 0.16 seconds**.
The staged whitespace check later caught an extra EOF blank line; a shell
sequencing mistake still created an unpublished local commit. The blank line was
removed and focused/staged checks passed before replacing only that unpublished
commit and pushing. Published history was not rewritten. Development's two
complementary full selections passed **3,520 tests, 22 skipped, 204.51 seconds**
and **1,371 tests, 169.69 seconds**: **4,891 passed, 22 skipped**, zero failures/
errors/deselections. Focused counts overlap. Native-platform/candidate and UID-map
namespace skips remain explicit. Linux/offscreen Qt and checked trusted runtime
identities establish the tested scope; no native Windows/macOS claim follows.
Independent code review found no blocking issue. Actionlint/PowerShell are absent
and not run; exact commands and other checks are in the linked report.
The final reporting/runtime-integrity/build-input selection passed **40 tests,
0.37 seconds**, with zero failures/errors/skips/deselections. AST, owned-file
main/development byte equivalence, 175 local Markdown targets, four commit
references and whitespace checks passed.

**Publication and policy limits:** the isolated main-compatible branch was pushed
normally. GitHub GraphQL returned `Forbidden` for PR creation/listing and account/
protection API access remains unavailable. No PR URL or merge is invented.
Issue #11 requires a draft PR and explicit maintainer approval before merging;
main remains unchanged. Normal author email is `mtalhak003@gmail.com`, publicly
attributed to `mtalhak003`; private email verification cannot be inspected.
GitHub's default-branch/contribution rules govern eventual calendar eligibility,
not branch pushes or artificial activity. Automatic CI must be reported at the
exact published revision. No manual dispatch, promotion, main modification,
runtime pin/admission/signing/isolation change or protected-evidence access occurs.

## 2026-12-01 — Batch 51: bounded retries for Ubuntu real-tool dependencies

**Objective and evidence:** recover from a package-download failure without hiding
missing tools or weakening tests. Remote development matched
`2be61fc119780787adf9dafba91f4d32657f4003`; the inspected worktree was clean.
The previous [product run 46423394048](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46423394048)
failed apt installation before real-tool testing. The user supplied the exact
retained-log diagnosis: HTTP 503 from `security.ubuntu.com` for `gdb-multiarch`,
`binutils-arm-none-eabi` and `gcc-arm-none-eabi`, followed by apt exit 100.
See [Batch 51 contract, evidence and limitations](batch51-ci-apt-retries.md).

**Implemented and reasoning:** only the real-Ubuntu dependency step changes.
`apt_retry` permits three attempts for apt status 100, with 5/10-second backoff,
30-second HTTP(S) I/O timeouts, no nested apt retries and a six-minute step limit.
It preserves the last failure, immediately propagates other statuses and stops
when backoff fails. Exit 100 is not silently classified as transient; permanent
errors still fail after the bounded attempts. Existing packages, real-tool flags,
test selections, signatures and the job's 25-minute budget remain unchanged.

**Actual focused validation:** 25 new synthetic cases execute the committed Bash
block with apt/sleep stubs, covering bounds, recovery, exhaustion, failed update,
non-100 failures and cancellation-style statuses. No package/network operations
are performed by those tests. Existing package assertions remain. The combined
selection passed **35 tests, 0.22 seconds**, zero failures/errors/skips/deselections;
independent review passed **35 tests, 0.20 seconds**, with no blocking issue.
AST/YAML/Bash syntax and whitespace checks passed. Actionlint/PowerShell are
unavailable and not run. Wider and exact-revision CI results are recorded below
only when actually completed.

**Completed wider validation:** Linux offscreen Qt with both required-tool flags:
product/backend/desktop **3,545 passed, 22 skipped, 206.81 seconds**; complementary
research **1,371 passed, 171.44 seconds**. Across all test directories in two
commands: **4,916 passed, 22 skipped**, zero failures/errors/deselections. Focused
counts overlap. Native-platform/candidate and UID-map namespace skips remain
explicit; no mandatory real-tool dependency was skipped. Source syntax, workflow
YAML, Bash, documentation links and new/tracked whitespace checks passed. The
original job-log API returned `Forbidden`; an escalated attempt did not complete,
so the precise historical HTTP 503 diagnosis remains user-provided. No synthetic
test is presented as a reproduction of that network outage.

**Preserved boundaries:** main independently advanced through PR #13 to `0088cec`;
this batch does not change or merge it. This product-specific workflow repair has
no standalone counterpart in main's research architecture. Existing trusted tool
versions/capabilities were checked for local regressions; prior temporary publisher
provenance is unavailable, so no fresh authentication is claimed. No downloads or
installations were made for local validation. Native Windows qualification,
production pins/admission, signing, isolation, frozen research, protected evidence
and the original checkout are untouched. No manual CI dispatch is performed.

**Published implementation and observed CI:** normal fast-forward commit
[`10330ede2068a92250b160b65f554942566bad11`](https://github.com/mtalhak003/FIRMAVEX/commit/10330ede2068a92250b160b65f554942566bad11)
contains the workflow repair, 25 new cases, retained dependency checks and local
validation record. Exact-revision
[product run 46625148189](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46625148189)
completed **7/7 jobs passed**: six platform-regression jobs and the real-Ubuntu
job. Dependency installation passed in 45 seconds; actual product/desktop and
research tests, installed CLI demo, package build/checksum/upload all completed.
These are public CI-observed conclusions, separate from local test counts. Raw
CI pytest/JUnit totals and whether a retry was needed remain unavailable; neither
is inferred. This does not establish recurrence/recovery of the historical HTTP
503, Windows firmware qualification or sandbox/release approval. A documentation-
only follow-up records this actual result; it does not change the tested code or
assume that its own subsequent CI has already passed.

Separate exact-revision [aggregate isolation 46625148317](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46625148317)
and [installer qualification 46625148249](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46625148249)
remain failed at namespace admission and the strict Windows runtime gate;
release/distribution/beta/unified qualification runs were cancelled. Public
annotations retain unsupported macOS runner configuration and Windows profile
rejection. The successful product run does not erase those blockers.

## 2026-12-01 — Batch 52: method-aware desktop onboarding and execution context

**Baseline and objective:** local/remote development matched
`25ac669b9e0715caf743a5cb068cf38d82e36fb2`; the inspected worktree was clean.
Improve the actual first-user sample-to-report path without altering execution
contracts or qualification. See [Batch 52 walkthrough and full evidence](batch52-linux-onboarding.md).
Main independently remained `0088cec`; no reset, branch replacement or main merge
was performed.

**Demonstrated problems and fixes:** an ARM-only wizard blocked RV32/HDL users
without ARM tools. It now offers explicit method-aware review and opens the
selected workspace without probes or readiness approval; ARM defaults/checks
remain. Welcome shortcuts expose the other methods. A new ARM search/replay/
restart could display an old trigger, completed evidence and export; shared
pending context now replaces those only after accepted dispatch. Rejected jobs
and storage errors preserve the old selection and actionable diagnostics. A
backend window closed during work previously reopened disabled because of its
retained closing flag; reopening is now restored only once its worker is idle.
Existing safe-root checks protect setup-marker writes and pending cancellation
cannot complete onboarding. No execution or result is synthesized by navigation.

**Actual GUI and firmware evidence:** existing real tests now enter RV32/HDL
through first launch, verify no ARM command is dispatched by navigation, save/
reopen immutable configurations, recheck readiness/consent, execute, reproduce,
inspect and export. ARM tests verify pending replay/search state and charged
cancellation. Existing export checksums and missing-waveform-copy rejection remain,
with original evidence preserved. The application entry-point offscreen smoke
exited **0** in fresh private XDG directories under a 20-second bound. No DISPLAY/
Wayland session exists, so this is automated Linux/offscreen Qt, not interactive
usability, WSLg, Windows or installer acceptance.

**Failed attempts and validation:** an initial GUI selection reported **76 passed,
2 failed, 7.77 s** due to the wrong fixture import; corrected reuse passed **78,
7.28 s**. Expanded selection passed **178 tests, 9.08 s**. The first strengthened
real selection reported **2 passed, 2 failed, 15.53 s** because an explanatory note
changes on configuration reopening. The corrected check retains every other field,
the expected note and byte-for-byte snapshot preservation. Combined context units
and four real GUI cases passed **26 tests, 22.54 s**. Independent final review passed
**109 tests, 4.97 s**, with no blocking findings. Full product/backend/desktop:
**3,589 passed, 22 skipped, 207.94 s**; complementary research: **1,392 passed,
169.40 s**. Together: **4,981 passed, 22 skipped**, zero failures/errors/deselections;
focused counts overlap. Completed logs survived the reconnect; old session handles
did not. These are retained completed pytest results, not an invented rerun or
independently recovered shell exit code. Native/candidate and UID-map namespace
skips remain explicit. Retained tool identities matched; no fresh publisher
authentication or tools installation is claimed.

The existing real Icarus cancellation case was additionally strengthened to close
the actual window after simulator output, verify owned cleanup, reopen it and
retain identical saved bytes: **1 passed, 1.28 s**. The final affected full
product/backend/desktop rerun then completed **3,589 passed, 22 skipped, 196.97 s**
with a directly observed successful exit. Combined with the unchanged retained
research selection, total coverage remains **4,981 passed, 22 skipped**. No
overlapping rerun is added to that total. Python syntax, 194 local Markdown targets,
byte-identical shared main repair and whitespace checks passed; actionlint and
PowerShell are unavailable and not run.

**Independent main slice:** zero replay attempts previously produced vacuous
`reproducible=True` and could admit minimization. The standalone positive-count
repair was validated on main's architecture, independently reviewed and normally
pushed as
[`6460179f2368dd3ac8ca607bdd5564764a8f113f`](https://github.com/mtalhak003/FIRMAVEX/commit/6460179f2368dd3ac8ca607bdd5564764a8f113f).
Baseline new cases: **16 failed, 5 passed**; repaired focused **51 passed**;
complete main suite **1,392 passed, 173.94 s**. Its
[automatic reporting CI](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46645297997)
passed **2/2 jobs**. Identical guards/tests are backported to development. Draft
PR creation returned GraphQL `Forbidden`; no PR/merge is invented. Explicit
maintainer approval remains required before any main merge.

**Remaining boundaries:** offline-pack local-thread cancellation, the MEDIUM
concurrent-parent-replacement limitation, Windows runtime/consumer qualification,
macOS execution and hostile isolation remain unresolved. Frozen research,
original/protected evidence, admission, runtime pins, signing and main are
unchanged. No campaign or manual workflow dispatch is run. Exact-revision product
CI is a separate publication check, not inferred from these local results.

## 2026-12-02 — Batch 53: fixed trusted cross-backend benchmark protocol

**Baseline and objective:** local/remote development matched
`578f2f02507247f782ca1405a0c8e607b7b39d10`; inspected status was clean.
Define a small product benchmark independently of frozen research, then collect
actual ARM/RV32/HDL observations. The predeclared
[methodology](batch53-benchmarking.md) fixes three serial rounds of the existing
six cases, all inputs/statuses/settings, no discarded warmup or retries, and
retention of every sample. That means six charged ARM attempts, six RV32
observations and six HDL simulations, not 18 physical firmware executions.

**Implementation:** a separate `firmavex-benchmark` / Python-module runner reuses
the trusted demo. Optional command timing preserves its default result/progress
contract and all execution gates. Raw traces, sealed round archives, source/Git/
host context, version/identity comparisons, strict summaries and bounded inventories
support read-only verification. CPU counters are explicitly driver/reaped-child
OS deltas; peak memory and pure guest/per-tool timing remain unavailable. The
product CI gains a separate fixed run and exact-directory artifact upload;
partial outputs remain failures. No arbitrary input or runtime installation is
introduced.

**Failed attempts and repairs:** the first combined synthetic selection reported
**163 passed, 9 failed, 0.50 s** because basename-only artifact validation was
incorrectly used on relative inventory paths. Component-wise checks preserve
traversal/link restrictions; the repaired selection passed **181, 0.37 s**.
Independent review demonstrated boolean/integer schema alias acceptance and a
failure-note path that could mask cancellation; canonical JSON and guarded notes
fix both, with regressions. Initial real integration reported **1 failed, 8 errors,
0.31 s**, before firmware admission: the trusted host Git executable has hard-linked
aliases, incompatible with the single-link artifact validator. Its dedicated
regular/non-writable host-utility check now accepts that layout while shared
workload/artifact validation still rejects hard links. Git capture disables
textconv, external diff and optional index locks.

**Pre-measurement checks:** record-schema tests passed **76, 0.15 s**; timing-hook
plus original demo tests **73, 0.22 s**. These overlap later selections. Combined
units/build-input/packaging checks passed **203, 6.07 s**. Actual integration passed
**9, 30.07 s**: 18 genuine case observations/63 command timings, read-only relocated
verification, tampered and rehashed incorrect-version copies, and an explicit
one-round interruption with no automatic repeat. Those regression archives are
separate from the formal measurement sample. Full product/backend/desktop checks
then passed **3,744, 22 skipped, 227.00 s**; complementary research passed
**1,392, 164.95 s**. The disjoint total is **5,136 passed, 22 skipped**, zero
failures/errors/deselections. Native Windows/macOS/candidate checks and the
existing namespace UID-map admission restriction account for the skips. Qt was
offscreen on Linux; no native Windows result is inferred. The subsequent
clean-revision measured sample will be recorded after completion; no performance
number is invented at this methodology checkpoint. Python/TOML/YAML/Bash syntax,
181 local Markdown targets and whitespace checks passed. Actionlint is unavailable
and not run.

**Separately measured sample:** implementation checkpoint
[`ce78176b236a6cb68d2fa2992b4da86d7ada3dc6`](https://github.com/mtalhak003/FIRMAVEX/commit/ce78176b236a6cb68d2fa2992b4da86d7ada3dc6)
was committed before the formal run, with clean scoped Git state. The fixed
18-case/63-command sample ran on December 2 at 23:58:29–23:58:50 Asia/Karachi,
without concurrent regression suites. All 18 expected verdicts matched; no
benchmark timeout/infrastructure failure, automatic retry or slow-sample flag.
Round seconds were **7.179149099, 6.548815131, 6.445079084**; complete Python API
wall **21.225916475 s**, separately bounded from round time. Command/lifecycle
medians, actual environment/tool versions and CPU deltas are documented in the
[Batch 53 results](batch53-benchmarking.md#actual-developer-host-sample--2026-12-02).
No pure guest/per-tool timing, peak memory, statistical significance or speedup
is claimed. Start/end context remained stable/non-atomic. Independent read-only
review recomputed summaries, checked all six ARM charged receipts and all 60
recorded reaped PIDs; none of those PID directories remained.

The sealed archive passed verification. A separate 91-file partial tool catalog
also rehashed unchanged; it is not vendor authentication or dependency closure.
Transfer ZIP integrity and per-file checksums passed: **366 files, 331,820 bytes**,
SHA-256 `27f1edb21858ec284b4263a58438f906e47b57ac70999d85ebb1c92e3940d8a6`.
Full raw execution archives and sidecars remain outside Git. An initial sidecar packaging
check rejected two trusted compiler hard-linked aliases; its explicit host
metadata check was corrected, leaving shared workload admission unchanged and
never rerunning the measured cases. Publication CI is a separate automatic
exact-revision check and must not be inferred from this local result. Final
documentation checks compared every displayed case row and five artifact digests
with the retained bytes; 183 local Markdown targets and whitespace passed.

**Final portability repair:** review found that the host-Git hard-link test
requires POSIX `chmod` permission-bit distinctions unavailable on Windows. It is
now explicitly Linux-only, with all assertions retained. Portable benchmark
schema/timing/failure tests were added to the existing six-job platform matrix.
The affected final unit/build-input/packaging selection passed **203, 6.24 s**,
zero failures/errors/skips/deselections, on Linux. This overlaps earlier counts
and is not native Windows evidence. Execution source/settings and the original
reported sample remain unchanged; no repeat was performed to improve timings.
The original path-free protocol/context/timing trace/result excerpt is published
separately with checksums and source-distribution inclusion, explicitly without
claiming to be the complete sealed archive. Its additional schema/hash/arithmetic
test neither reruns firmware nor attests execution.
The final excerpt/portable-unit/build-input/packaging selection passed **204,
5.96 s**, zero failures/errors/skips/deselections. The new saved-data test is
additional focused coverage, not a new complete-suite count; other counts
overlap. Application execution source and the fixed measurement are unchanged.
Final source/data/link checks covered 185 local Markdown targets. The optional
YAML checker was absent from the product environment, so syntax validation used
the already installed host parser without installing dependencies. An extra
test-file end-of-file blank line caught by whitespace validation was removed.

**Preserved boundaries:** tools were retained administrator-trusted installations;
fresh wrapper/data identities and capabilities were recorded, not fresh publisher
authentication or complete binary/library closure. No protected/original evidence
or the other checkout was accessed. Main, frozen research, runtime pins, signing,
admission and isolation remain unchanged. Windows runtime/consumer qualification,
Linux namespace security, macOS restrictions and the MEDIUM parent-replacement
finding remain separate. No main merge or manual CI dispatch is performed.

## 2026-12-03 — Batch 53.1: repair native Windows benchmark CI regressions

**Evidence and objective:** clean local/remote development matched
`0181dbeba79f210b19c3d8fb6c04dbc9e4493751`. Its later registered
[original product run](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46950058111)
finished **5/7 successful jobs**: both Windows jobs failed, Ubuntu/macOS pairs and
real Ubuntu passed. Original annotations independently confirm the same six cases
on Python 3.11 job `143708457524` and 3.12 job `143708457000`. Supplied 3.11 totals
were **6 failed, 1,482 passed, 17 skipped**; full-log/archive retrieval initially
returned HTTP 403, so 3.12 totals are not inferred. Prior zero-run visibility was
temporary, not an established dispatch defect. [Issue #16](https://github.com/mtalhak003/FIRMAVEX/issues/16)
tracks the [repair and post-publication evidence](batch53-1-windows-regression.md).

**Repairs:** fresh `Path.lstat()` replaces cached Windows entry link metadata
while retaining real single-link rejection. A separate read-only native path
adapter preserves execution restrictions and cancellation identity. The exact
protocol checksum mismatch reproduced from LF-to-CRLF checkout. Narrow attributes
protect all four records and checksum file; none of their bytes/empirical values
changed. Source staging retains those attributes. New metadata, raw-byte,
protected-name, alias, limit and cancellation regressions join the six-job
platform selection. Review also closed an inherited nested protected-name gap
using pure lexical tests, without creating or reading protected paths.

**Actual local checks and failures:** first focused **263 passed, 5.99 s**. A
stale four-file staging assertion caused the initial complete result: **1 failed,
3,803 passed, 22 skipped, 234.59 s**. The exact expected five-file list retains all
safety assertions. Final focused **266 passed, 6.19 s**; complete
product/backend/desktop **3,807 passed, 22 skipped, 232.31 s**, zero
failures/errors/deselections. Counts overlap. Linux ARM/RV32/HDL regression
fixtures ran; frozen measurements/campaigns were not rerun. Native, candidate
and UID-map namespace skips remain explicit. New native Windows CI is a separate
publication check reported in Issue #16; Linux syntax fixtures do not attest it.

**Boundaries:** structural comparison confirms unchanged execution
run/preflight/settings/protocol; five frozen files match baseline blobs.
Admission, pins, signing, isolation, research, main and PR #15 are untouched.
Full cross-host archive qualification, Windows runtime/consumer acceptance and
the MEDIUM concurrent-parent-replacement limitation remain open.

After the environment reconnect, drafts remained intact; temporary logs did not.
The completed full-suite counts above remain directly observed tool results.
Recovered portable checks passed **266, 6.05 s**, zero failures/errors/skips;
source/protocol/byte invariants, syntax, 187 local Markdown targets and whitespace
passed. A proxy-blocked optional external documentation lookup was not retried
after its permission request was aborted; no external-content check is invented.

**Native publication feedback:** first repair
[`d8362f106a793578a8cb406836cb29aea9748ef5`](https://github.com/mtalhak003/FIRMAVEX/commit/d8362f106a793578a8cb406836cb29aea9748ef5)
normally pushed and triggered [47077513810](https://github.com/mtalhak003/FIRMAVEX/actions/runs/47077513810).
Both native Windows jobs and both Ubuntu matrix jobs completed successfully.
Both macOS jobs failed the new isolated Git fixture, which incorrectly applied
a single-link workload policy to the operating system's Git executable. The
trace records the policy rejection, not an exact native link count. The fixture
now reuses the existing POSIX host-Git policy and retains the strict Windows
Git.exe validator. No shared validator, execution function or skipped check
changed. The actual checkout, byte/control assertions and process controls remain.
Final local affected checks: **266 passed, 5.78 s**, zero failures/errors/skips.
The earlier full implementation run remains separately attributed; this
test-only follow-up requires its own seven-job CI evidence in Issue #16.

## 2026-12-03 — Batch 54: frozen-source replication readiness and evidence ledger

**Starting evidence:** clean local/remote development matched
`995fc8d7c3c03e1e58b8cf5b010ee92f77ba401b`; its
[product CI](https://github.com/mtalhak003/FIRMAVEX/actions/runs/47078723441)
actually passed all seven jobs. This is baseline software evidence, not this
batch's CI or a second-host experiment. Main and draft PR #15 remain separate.

**Host decision:** no authorized independently reviewed second Linux endpoint is
available. The existing Cloud identity, matching guest-reported host fields,
unverified CI runner and possible containers do not establish physical
independence. No SSH credentials were inspected or remote hosts probed. The
authorized fallback is a [validated readiness package](batch54-replication-readiness.md),
[machine-readable ledger](batch54-evidence-ledger.json) and
[preliminary Methods/Results draft](batch54-methods-results-draft.md).
**Independent replication NOT RUN; no cross-host comparison produced.**

**Implementation:** a separate administrative CLI prepares fresh checksummed
bundles, checks the exact frozen `ce78176…` checkout, captures bounded static
selected-file/native-ELF identities, records documentary review claims without
authenticating independence, and gates descriptive analysis on complete archives,
source identity, provenance and duplicate refusal. It never starts the engine or
executes supplied binaries. The future engine uses its own frozen environment;
new helpers are not injected into experimental source. Missing records do not
become zero measurements. All original engine, protocols, source bytes and raw
observations remain unchanged. New CI prepares a readiness-only artifact.

**Actual evidence:** original ZIP SHA-256 stayed
`27f1edb21858ec284b4263a58438f906e47b57ac70999d85ebb1c92e3940d8a6`.
A byte-identical 360-file read-only copy passed strict verification; copied hashes
remained unchanged, no new execution. An initial attempt used Python without
pyelftools; the existing product environment corrected it without installation.
Current native ELF identities were captured for six roles/five binaries, but
missing receipts keep provenance incomplete. Current development source correctly
fails the frozen-source gate. Readiness ZIP: 13,914 bytes, SHA-256
`cb79a8d5a253f5109809ca0067a85ad02ab883c9bbe472f00d397ee07caf313f`.
Its generic ledger contains only the public excerpt and still requires full
archives. No new formal benchmark or research campaign was run.

**Failures, repairs and tests:** independent review demonstrated a checksum/ZIP
copy race and a duplicate-record bypass via reformatted inventory JSON. Exact
payload/disk/ZIP checks plus canonical result identity now reject both; partial
markers remain. An initial mutation test hooked the nested checksum too early:
**1 failed, 127 passed, 0.68 s**; the top-level hook was corrected. Final focused
checks passed **399, 6.80 s**. Full `python -B -m pytest -q -ra -p no:cacheprovider`
with offscreen Qt and required real-tool flags passed **5,332, 22 skipped,
409.70 s**, zero failures/errors/deselections. Counts overlap. Real regression
guests are not independent replication; native/candidate and UID-map namespace
skips remain explicit. Current exact-revision publication CI will be reported in
[Issue #17](https://github.com/mtalhak003/FIRMAVEX/issues/17), never inferred from
the green baseline.

**Final packaging/static checks:** after the documentation and source-manifest
update, packaging/CI-contract tests passed **17, 6.34 s**, overlapping the wider
selection. AST/TOML/YAML, the new Bash block, 196 local documentation links/anchors
and whitespace checks passed. A first static-check command stopped because
PyYAML was absent from the product environment; the existing host PyYAML parsed
the workflow successfully without installation. Actionlint was unavailable and
not run. Independent read-only review found no remaining blocking defect and
checked all six paper table rows against the unchanged original record.

**Remaining limits:** n=3 serial observations per case on the original host,
orchestration-included durations, uncalibrated clock accuracy, unknown publisher
authentication/dependency closure and no machine-authenticated physical
independence. Review IDs/documents are supplied claims; wrappers are not their
underlying binaries. Frozen research, protected/original evidence, runtime pins,
admission, signing, namespace policy, main and PR #15 are unchanged. The MEDIUM
concurrent-parent-replacement limitation and native qualification gaps remain.

## 2026-12-04 — Batch 55: installed Linux desktop acceptance coverage

**Recovery and baseline:** `pwd` succeeded in the restored existing worktree.
Local detached HEAD and remote development matched
`b0822ee7f187bfa90547bfcd10516cf971fcd303`; the permitted initial scope was clean.
The original artifact folder preserved its zero-byte ZIP/Forbidden report. The
previous attempted test log was absent, no prior completion was inferred, and no
owned guest/test process was observed in the initial process-name snapshot. No
reset, recreation, cleanup or branch switch was performed. See the
[Batch 55 guide](batch55-linux-beta-acceptance.md),
[ledger](batch55-acceptance-ledger.json) and
[Issue #18](https://github.com/mtalhak003/FIRMAVEX/issues/18).

**Separate artifact evidence:** authenticated metadata identifies original demo
artifact 15708964969/run 47089937793 at the baseline, 1,536,068 bytes, SHA-256
`b5163d59306027959a5c2da518012816427c79230b910bdf63afe9bd0cc3abc3`.
The user reported exact ZIP/CRC/three-payload verification in another environment.
Both the recovered and fresh normal local downloads returned Forbidden/zero
bytes. Escalation was requested but has no completed result at this record.
No original artifact was locally installed, and no rebuilt wheel is substituted
as that artifact. Its local verification/installation gate remains blocked.

**Useful implementation and actual evidence:** added an installed-wheel GUI
regression outside the checkout, reusing seven maintained real-tool cases rather
than copying their assertions into a new implementation. Fresh source-built
package installation uses no-index/no-deps; 51 loaded application modules are
checked in the installed target, including the canonical research API. Explicit
offscreen Qt covers ARM positive/negative observations, RV32/HDL, saved results,
reproduction, exports, tamper refusal and cancellation. This is not interactive
acceptance or a clean consumer OS. Current documentation now routes installation
readers to the three-backend guide; the historical no-GUI Batch 1 page is preserved.

The installed source-built CLI ran all six expected cases. A strict verifier
accepted its 117 inventoried files and a read-only copy with subprocess creation
disabled; original/copied bytes were unchanged. Its original temporary wheel
was hashed/compared while present, but the path was later absent and was not
reconstructed; the raw demo copy and verification record remain outside Git.
Actual installed-CLI missing-tool preflight returned exit 1/all profiles blocked,
without guest execution. Required tool preflight passed; existing Python
dependency checking found no broken requirements. Native ELF/static wrapper
hashes were captured, but missing receipts keep provenance incomplete.

**Review repairs and unsuccessful attempts:** new test-draft cleanup initially
could signal an already reaped group, or replace `KeyboardInterrupt` with an
ordinary ownership-poll error. A synthetic reproducer demonstrated the latter;
both are now covered by test-only guards and negative tests. Missing required
GUI dependencies fail rather than skip. Independent review also demonstrated
that pip no-index can retain configured remote find-links; the guide resets that
configuration and a parse-only synthetic check confirmed the mitigation without
network access or installation. No existing application defect was established.

**Actual validation:** recovered focused selection **111 passed, 84.10 s**;
final new test module **11 passed, 29.10 s**; its nested GUI cases **7 passed**,
zero failures/errors/skips, 26.823 s summed case time. Counts overlap. Complete
`python -B -m pytest -q -ra -p no:cacheprovider` with offscreen Qt and both
required-tool flags: **5,343 passed, 22 skipped, zero failures/errors/deselections,
exit 0, 424.83 s**. Native/candidate and unavailable UID-map skips remain explicit.
Final packaging/static and new exact-revision CI are tracked separately in
Issue #18, not inferred from the green Batch 54 baseline.

After the documentation/source-manifest update, packaging and CI-input checks
passed **17, 5.78 s**, zero failures/errors/skips/deselections. AST, Bash procedure,
202 local documentation links/anchors, ledger classifications, preservation of
the historical installation page and whitespace checks passed. Actionlint was
unavailable and NOT RUN. Existing-environment dependency checking exited 0; an
initial cache warning was avoided with no-cache mode without changing permissions.

**Decision and limits:** **NO-GO for Linux desktop beta acceptance**. There is no
interactive display/WSLg session, no local original-artifact installation and no
clean-OS/standalone-installer acceptance. The dependency/source redistribution
audit is incomplete. After regressions no backend tool process was observed;
other container zombie processes were observed with unestablished attribution,
so no host-wide cleanup qualification is claimed. Independent Batch 53 replication
remains NOT RUN: a recreated Cloud container is not independently reviewed host
evidence. Main, PR #15, frozen research/original evidence, runtime pins, admission,
signing and namespace policy remain unchanged. The MEDIUM concurrent-parent-
replacement limitation remains unresolved; no CI dispatch or release occurs.

## 2026-12-24 — Batch 56.1: modal-window investigation (Issue #19)

The [WSLg retest record](desktop.md#batch-561-investigation-of-issue-19)
dates this entry. Building on Batch 56, opt-in diagnostics now capture close
decisions and Qt surface state. Offscreen tests exercise deferred closure,
modal reuse, navigation and supervised exports with simulated directory choices.
WindowModal, execution exclusion and cleanup remain unchanged.

Both WSLg export manifests verified. The operator reported responsive navigation
after export on Wayland and XCB. Rotation limits reconstruction of the original
incident. Its cause, verification cancellation and extended single-instance
Wayland behavior remain open. Linux beta acceptance remains **NO-GO**.

## 2026-12-25 — Linux trial work after Batch 56.1

The checkout and remote branch `fix/batch56-1-modal-window` matched
`a4f2fec37b874e30d02b5fe9e5dbd56363853bcb` before these working-tree changes.
These observations from the [Linux trial](linux-beta-acceptance.md) support
the [approved roadmap](../../ROADMAP.md). See [current status](../../STATUS.md)
for the release decision and pending acceptance steps.

- Tested Cancel, backend close and main close during supervised verification. A test-owned child delayed its second digest. The first hash matched, the second check was cancelled and the third remained unchecked. The worker exited and its pipes closed before reuse.
- Fixed a refused verification replacing a completed session. Both immediate refusal and synchronous protocol error now preserve the previous folder, progress and rows.
- Fixed the verification table losing its entire viewport at 760×580. Review controls scroll while Cancel and Close workspace stay in the footer. Ctrl+W closes an idle workspace.
- Added opt-in session IDs and distinct verification start, cancellation request and terminal records. Filtered propagated child-widget events after they rotated away most of a short XCB retest.
- Added a read-only demo ZIP checker in the reviewed checkout. It requires a separate outer digest and checks the exact member set, CRCs and checksum file.
- Added a five-package runtime lock checked against the existing build lock. A fresh CPython 3.12 environment installed these wheels offline after separate acquisition.
- Added a CI upload identity check, download by ID, payload comparison and installed smoke, preflight, run and verification steps. Local shell rehearsal passed. Remote Actions execution is pending.
- A fresh install of the local demo wheel matched all 143 application files. All six trusted CLI outcomes matched the Batch 55 case table.
- The installed application reopened the HDL pass, verified the VCD and exported both reports. All 15 listed hashes matched. Twelve XCB cycles exercised the button, shortcut and Qt close, then main navigation.
- Verification accepted 117 files in a read-only copy with process creation disabled. Changed waveform and ARM result, partial marker and unexpected file copies were rejected. Empty-PATH preflight blocked execution.
- Public release remains **NO-GO**. Preserve the exact CI artifact and its independent digest, complete physical desktop testing and resolve the remaining release approvals.

The local ZIP was built from the working tree before this log entry. Its SHA-256
was `6efd798cfe73a5fd00fbf9eef662844e076b3df8d82f681e98c0a551bc7b5f52`.
The local wheel was `d2d3432e8f89a10621afbe5402563606cd75097c80dc66689923a566c4a23e85`.
These hashes identify a local rehearsal only. The ZIP checker used a locally
computed digest. The installed Qt trial used Xvfb, scripted input and directory
choices, with no WSLg or operator acceptance. The original inaccessible modal
remains unexplained. Neither verification nor export dispatched firmware.

A first broad run exposed one unintended dependency on a Windows candidate
helper in the source manifest and four synthetic path tests that used the
forbidden checkout as their base. The checker stays in the reviewed checkout.
The tests now use private temporary paths. Production preflight restrictions
and Windows qualification pins are unchanged.

Final required-tool checks on Linux used `FIRMAVEX_REQUIRE_RUNTIME=1` and
`FIRMAVEX_REQUIRE_BACKENDS=1`. The offscreen product, backend and desktop suites
passed **3,991** tests with **21 skipped** for native Windows, explicit
Windows candidates and a macOS path alias. The separate research regressions
passed **1,392**. The two selections total **5,383 passed, 21 skipped,
zero failures or errors**. An overlapping XCB selection passed **148**.
The final CI-input check passed **14** tests after the identity check moved
ahead of download. No remote run or native Windows validation was performed.
