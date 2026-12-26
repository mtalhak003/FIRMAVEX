# FIRMAVEX documentation

This index separates current product boundaries, chronological engineering
history, historical evidence and frozen research methodology. A document or
passing test is evidence only for its stated revision and scope.

## Start here

| Reader goal | Route |
|---|---|
| Understand the project and supported methods | [Project overview](../README.md), [unified desktop guide](product/unified-desktop.md), [backend contracts](product/universal-backends.md) |
| Review how the project developed | [Primary chronological history](product/development-progress.md) |
| Follow the complete evidence trail through Batch 29 | [Coverage/source register](development/history-sources.md), [all 162 cutoff commits](development/history-commits.csv) |
| Understand research contracts and experimental limits | [Research history](development/research-history.md) |
| Review failures, repairs and validation methods | [Troubleshooting and lessons](development/troubleshooting-history.md), [testing/CI evolution](development/validation-history.md) |
| Understand supported architectural decisions | [Retrospective engineering decision records](decisions/README.md) |
| Evaluate evidence quality and historical coverage | [History audit and evidence gaps](development/history-audit.md) |
| Assess release readiness | [Batch 28 readiness snapshot](product/batch28-release-readiness.md), [release policy](product/release-policy.md), [latest history follow-up](product/development-progress.md#november-9-2026--windows-candidate-evidence-and-release-preparation) |
| Add the next milestone | [Entry template](development/milestone-template.md), [maintenance and verification procedure](development/history-maintenance.md) |
| Use the latest desktop workflow improvements | [Batch 29 operator and validation guide](product/batch29-desktop-workflows.md), [dated implementation entry](product/development-progress.md#2026-11-10--batch-29-desktop-project-readiness-and-export-workflows) |
| Validate the desktop on native Windows | [Batch 31 procedure and evidence](product/batch31-windows-validation.md): user-reported host/UI regressions and scoped manual static-project checks; launcher/runtime blockers and firmware/frozen/installed validation remain outstanding. |
| Plan Windows runtime and signed distribution work | [Batch 32 qualification plan](product/batch32-windows-runtime-packaging-plan.md): admitted-runtime recovery versus separate candidate qualification, Authenticode/Store options, eligibility, evidence gates and future approvals; no runtime promotion or signing authorization. |
| Inspect explicitly supplied runtime/signing evidence without executing tools | [Batch 33 read-only preflight](product/batch33-runtime-preflight.md): bounded file identities, declared DLLs and receipt consistency; publisher trust, native capabilities and qualification remain unassessed. |
| Review preflight security and native validation limits | [Batch 34 security review](product/batch34-preflight-security-review.md): repaired lexical/schema defects, stronger synthetic guards and an unresolved concurrent path-isolation limitation; controlled native functional validation only. |
| Run the controlled developer preflight validation workflow | [Batch 35 operator guide and actual evidence](product/batch35-native-preflight-validation.md): recovered/repaired harness, exclusive archives, repeat comparisons and fixed synthetic suites; portable Linux validation completed, native Windows/PowerShell execution pending. |
| Check an existing preflight archive without executing its contents | [Batch 36 offline verifier](product/batch36-offline-archive-verifier.md): bounded listed-file checksums, marker/accounting consistency and explicit unassessed evidence; no authenticity, native execution or runtime qualification claim. |
| Collect truthful daily Git progress without creating activity | [Batch 37 daily reporter](product/batch37-daily-development-report.md): Asia/Karachi commit/statistics reporting and current scoped worktree state; supplied successful/failed/pending/untested declarations remain attributed, with no inferred tests or contribution credit. |
| Inspect recorded RV32 execution failures | [Batch 38 RV32 diagnostics](product/batch38-riscv-failure-diagnostics.md): typed primary phase/cause details in the existing result Summary; no log-based cause inference, assertion verdict or runtime qualification. |
| Understand the Batch 38 CI failures and bounded repairs | [Batch 39 CI reliability investigation](product/batch39-ci-reliability.md): race-safe descendant observation and failure-only Windows identity retention; hosted isolation and Windows runtime qualification remain blocked. |
| Understand strict Windows-console CI output handling | [Batch 40 console encoding repair](product/batch40-ci-console-encoding.md): visible escapes, unchanged retained bytes/statuses, preserved failed fixture attempt and native Windows Python 3.12 regression pass at the recorded revision; runtime qualification remains separate. |
| Review current qualification evidence gaps and diagnostic repairs | [Batch 41 evidence investigation](product/batch41-qualification-evidence.md): exact-run namespace/runtime rejection observations, inaccessible original artifacts, aggregate cancellation integrity and failure-only public identity comparisons; no runtime or isolation promotion. |
| Check declared runtime evidence without executing binaries | [Batch 42 runtime evidence](product/batch42-runtime-evidence.md): attributed original-artifact findings, read-only receipt/inventory consistency, preserved candidate pins and stricter namespace-result completeness; authenticity and closure remain separate. |
| Check an explicitly supplied ZIP and reviewed member manifest | [Batch 43 artifact integrity](product/batch43-artifact-integrity.md): mandatory manifest/ZIP pins, bounded full-stream CRC and selected-member identities, sanitized reports and observable input-change detection; original-artifact and vendor qualification evidence remain separate. |
| Review runtime trust inputs and package-set capture integrity | [Batch 44 provenance investigation](product/batch44-runtime-provenance.md): unchanged executable pins, blocked authenticated package recovery, unapproved published keyring data and whole-set verification consistency repairs; Windows runtime and Linux isolation qualification remain unproven. |
| Observe a chosen firmware input and inspect practical execution workflows | [Batches 45–47 product guide](product/batch45-47-product-workflows.md): supervised ARM CLI/desktop observation, bounded RV32 load-map validation, retained invalid-HDL waveforms and transactional saved-result navigation; admission and qualification remain separate. |
| Reproduce trusted end-to-end processor/HDL validation | [Batch 48 demonstration and evidence](product/batch48-end-to-end-validation.md): real ARM/RV32/HDL observations, desktop export-context repair, waveform integrity and required cross-backend Linux CI; native qualification remains separate. |
| Run and verify the packaged offline Linux demonstration | [Batch 49 setup, commands and GUI walkthrough](product/batch49-offline-linux-demo.md): compiler-free six-case runner, bounded preflight, portable read-only archive verification and checksummed Python distributions; tools remain separate trusted prerequisites. |
| Review a safe main-compatible reporting contribution | [Batch 50 repair and integration evidence](product/batch50-main-integration.md): nonreproducing replay stops minimization, independently tested research-only slice and development backport; draft-PR API access and explicit merge approval remain required. |
| Review bounded retries for real-tool CI dependency downloads | [Batch 51 Ubuntu dependency repair](product/batch51-ci-apt-retries.md): three-attempt exit-100 retries with backoff, preserved failures and mandatory ARM/RV32/HDL checks; qualification remains separate. |
| Start a Linux ARM, RV32 or HDL desktop workflow | [Batch 52 onboarding and real GUI validation](product/batch52-linux-onboarding.md): method-aware review, visible workspace navigation, accurate pending results and reopen after cancellation; offscreen automation is separate from interactive/native acceptance. |
| Reproduce a fixed trusted ARM/RV32/HDL timing sample | [Batch 53 protocol, evidence and results](product/batch53-benchmarking.md): three six-case rounds, raw receipts and monotonic command/lifecycle timings, strict version attribution and partial-run rejection; no hardware, runtime or sandbox qualification. |
| Review the Windows benchmark CI repair | [Batch 53.1 failure chain and portability checks](product/batch53-1-windows-regression.md): fresh link metadata, read-only native paths and preserved LF evidence; original native failures and new exact-revision CI remain distinct. |
| Prepare a frozen-source independent replication | [Batch 54 readiness guide](product/batch54-replication-readiness.md), [evidence ledger](product/batch54-evidence-ledger.json), and [preliminary research draft](product/batch54-methods-results-draft.md): no second host established; strict source/provenance/comparison gates and a readiness-only package. |
| Check a Linux demo ZIP and try a fresh offline installation | [Beta 0.1 acceptance guide](product/linux-beta-acceptance.md) with package identity, desktop retest and release decision. |
| Review the historical Batch 55 Linux trial | [Batch 55 installation and acceptance guide](product/batch55-linux-beta-acceptance.md): existing external dependencies, separate package/CLI/offscreen/interactive gates and a conservative NO-GO until required acceptance evidence is complete. |

The latest original Batch 27 ZIP pass is **user-reported**, not independently
verified in this environment: 19 receipts, 97 JUnit passed, 10 skipped and zero
failures/errors. That update does not approve the candidate runtime or erase
earlier artifact-access limitations. The primary history retains both scopes.

## Product operation and architecture

| Area | Implemented boundary and references |
|---|---|
| Installation and first launch | [Current trusted Linux installation](product/batch55-linux-beta-acceptance.md#current-offline-installation-route), [desktop usage](product/desktop.md), [beta setup](product/beta-setup.md). The [Batch 1 installation page](product/install.md) is a historical no-GUI record. Unsigned/unnotarized development candidates are not public-release approval. |
| Desktop and supervised services | `firmavex/desktop/` and `firmavex/product/`; [Batch 1 contract](product/batch1.md), [local worker interface](product/local-worker-interface.md), [ADR 0001](decisions/0001-supervised-local-execution.md) |
| Desktop project and export usability | [Batch 29 workflows and actual validation](product/batch29-desktop-workflows.md): fresh forms, selected-ELF checks, shortcut recovery, persistent states and confirmed exports; native Windows validation remains outstanding. |
| ARM, RV32 and HDL execution | `firmavex/backends/`; [bounded profiles](product/universal-backends.md), [unified GUI](product/unified-desktop.md), [custom projects](product/batch17-custom-workflow.md), [ADR 0002](decisions/0002-capability-aware-backends.md) |
| Evidence, saved results and reports | [History/review](product/batch14-history.md), [scoped verification](product/batch15-verification.md), [verification reports](product/batch16-verification-reporting.md), [regression dashboards](product/batch20-regression-review.md), [retained-input consistency](product/batch22-verification-consistency.md) |
| Execution trust and isolation limits | [Threat model](security/execution-threat-model.md), [Linux isolation assessment](security/linux-isolation-review/README.md). Trusted workloads only; no independently qualified hostile-input sandbox. |
| macOS support restriction | [Measured memory-admission investigation](product/macos-memory-admission.md), [ADR 0003](decisions/0003-macos-memory-admission.md). Current unified native execution is unsupported; historical ARM-only passes are narrower evidence. |
| Windows runtime admission | [Failure diagnostics](product/batch23-runtime-diagnostics.md), [candidate harness](product/batch23-runtime-candidate.md), [candidate separation decision](decisions/0004-windows-candidate-separation.md). QEMU 11.1.3 remains production-rejected. |

Early `docs/architecture/` pages are empty research scaffolding, not completed
design records. The implemented boundaries above and evidence-backed decisions
are the supported architecture references; missing historical rationale remains
explicit rather than reconstructed as a fictional design discussion.

## Testing and qualification evidence

- [Research testing setup](development/testing.md), [product validation](product/validation.md)
  and [CI failure diagnostics](product/ci-diagnostics.md) describe different test
  scopes. Test presence does not establish that a run passed.
- [Batch 3 native record](product/batch3-validation.md),
  [Batch 11 evidence](product/batch11-release-evidence.md) and
  [Batch 21 acceptance](product/batch21-acceptance.md) retain historical passes,
  failures and their platform limits. Newer candidate results do not replace
  the exact runtime identities tested there.
- [Artifact acquisition and original-ZIP verification](product/batch28-artifact-verification.md),
  [runtime provenance workflow](product/batch28-runtime-provenance.md), and
  [positive-execution proposal](product/batch28-positive-qualification-proposal.md)
  separate record consistency from publisher trust, complete dependency closure
  and explicit production promotion.
- [Consumer acceptance](product/consumer-acceptance.md) and the
  [clean Windows checklist](product/batch28-consumer-windows-checklist.md)
  require native/human evidence that hosted CI and GUI smoke tests cannot supply.

## Preserved research

The canonical research engine remains under `src/firmavex/`. These documents
describe frozen research contracts, not product defaults or completed campaigns:

- [Opaque evaluation](development/evaluation.md), [strategy interface/baselines](development/strategies.md),
  [runtime signatures](development/runtime-signature.md) and [feedback-guided search](development/guided-search.md).
- [Experiment records](development/experiments.md), [standard baseline protocol](development/evaluation-protocol.md)
  and [controlled protocol](experiments/controlled-evaluation-v1.md).
- [Runtime feasibility](experiments/runtime-feasibility.md) and
  [durable campaign recovery](experiments/campaign-recovery.md).

Research Step 19 and desktop Batch 19 are different milestones. Step 19 analysis
remains preliminary and journal-derived, with user-reported failed execution
verification and missing supplementary evidence at zero-based position 7.
It is unrelated to the later user-reported passed Batch 27 Windows ZIP.
No held-out, hardware, AI-guidance or general-superiority claim follows.

Historical reports retain their original dates, partial scopes and statuses.
Follow the chronological history for later evidence instead of silently treating
an old preparation document as current approval.

The Batch 30 [coverage register](development/history-sources.md) extends the
preserved November 9 audit through Batch 29. It records source completeness and
fresh public CI-page observations separately from historical reports and
user-reported artifact verification. The companion histories explain contracts,
testing and repairs without reconstructing missing experiments or approval.
