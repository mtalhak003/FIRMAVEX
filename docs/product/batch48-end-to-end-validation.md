# Batch 48 — Trusted end-to-end processor and HDL validation

Report date: November 30, 2026, Asia/Karachi. Baseline:
[`fb0a27b16a0eb10848c53da8a7165c76e62de694`](https://github.com/mtalhak003/FIRMAVEX/commit/fb0a27b16a0eb10848c53da8a7165c76e62de694).
Tracking: [Issue #12](https://github.com/mtalhak003/FIRMAVEX/issues/12).
This is trusted Linux source/desktop functional evidence, not a release,
hostile-workload sandbox, native Windows/macOS qualification or research campaign.

## Reproduced defect and repair

The processor/HDL workspace changed its selected result when starting an
execution, named-configuration execution or reproduction, but continued displaying
the previous run's successful export destination. Three synthetic Qt cases failed
against the baseline (**3 failed, 0.49 seconds**). This could direct a user to an
old report while a new run was selected, including after failure or cancellation.

The workspace now clears that confirmation with the new selection. If dispatch
is refused, it restores the prior result and export feedback together. Read-only
inspection and administrative actions preserve their existing transactional
behavior. No runtime result, accounting, executable admission or export bytes are
changed. Twenty-eight synthetic cases cover pending/completed/error/cancelled
operations, refusal rollback, explicit reproduction trust and administrative
actions. Two real RV32/HDL GUI cases cover export followed by reproduction and
another observation, then reinspection/export; changed test-owned VCD bytes are
rejected without creating a misleading completed export.

## Real demonstration and evidence

Actual host: Debian Linux x86-64, Python 3.12.14, PySide6 6.11.1, offscreen Qt.
Actual tools: QEMU ARM/RV32 10.0.13; GDB 16.3 with embedded Python 3.13.5 and
`hashlib`; ARM GCC 14.2.1; RV GCC 14.2.0; Icarus/vvp 12.0.

The refreshed environment retained the developer tool cache but lost its previous
temporary provenance directory. It was reverified before execution: three Debian
signer certificates under the host archive keyring, signed index size/hash,
34 package archives and extracted payload contents/modes/links. Twenty-one old
unbound GDB cache entries were preserved and excluded using fresh authenticated
GDB data (71 files, 692,397 bytes). This does not establish current-repository
freshness, full host-library closure or permission to redistribute runtimes.

A fixed developer-only CLI demonstration recorded its plan before execution:

| Case | Actual retained outcome |
|---|---|
| Original ARM example, `(2, 1)` | `configured_failure_observed`; one charged evaluator attempt, one successful completion, zero infrastructure failures |
| Original ARM example, `(2, 0)` | `configured_failure_not_observed`; same single-attempt accounting |
| Bundled RV32, `(2, 1)` / `(2, 0)` | `triggered` / `passed`; completion and cleanup recorded |
| Trusted bundled HDL counter | `passed`, with verified VCD |
| Trusted HDL with no verdict marker | `invalid_output`, with verified VCD; not promoted by exit zero |
| Bundled RV32 with physical load address changed to `0x100` | Rejected before tool/guest dispatch by static load-map validation |
| ARM positive once, RV32 positive once, HDL pass once | Three explicit fresh replays matched their original outcomes |

Six completed observations, three explicit replays, one static ELF rejection and
six exported reports were recorded; all report checksums matched actual files.
ARM charged attempts are evaluator accounting, not a global verified-physical-
execution counter. The malformed ELF remains classified by the existing backend
record as `infrastructure_failure` with an explicit ELF load-map error and no
real-firmware measurement claim; it is not a guest assertion or observed trigger.
The malformed image was never executed. A future typed import-error distinction
is a usability gap, not silently redefined here.

Private local demonstration: `/tmp/firmavex-batch48-demo-00i8y8bk/` contains
`plan.json`, per-command JSON/stderr, run ledgers, reports and `summary.json`.
Tool provenance: `/tmp/firmavex-batch48-tools-nhaoklic/provenance.json`.
These ephemeral administrative paths are not downloadable release artifacts.
They record baseline HEAD plus uncommitted Batch 48 changes; they are not
misrepresented as observations from a later published commit. Review/redact
paths and diagnostics before sharing. No protected or original archive was used.

## Reproduce the supported workflows

Use the [installation guide](install.md) and an admitted runtime. Ubuntu's
additional RV32/HDL dependencies are `gcc-riscv64-unknown-elf`, `qemu-system-misc`
and `iverilog`; ARM requires `qemu-system-arm` and ARM-capable GDB with embedded
Python. The built-in images need no compiler. Do not disable admission or host
security controls if tool checks fail.

From an installed source environment, with a new output root outside the repository:

```sh
demo_root=$(mktemp -d "$HOME/firmavex-batch48-demo.XXXXXX")
firmavex prepare-example --output-dir "$demo_root/arm"
firmavex observe "$demo_root/arm/project.json" --values 2 1 --output-dir "$demo_root/arm-positive"
firmavex observe "$demo_root/arm/project.json" --values 2 0 --output-dir "$demo_root/arm-negative"
firmavex export "$demo_root/arm-positive" --output-dir "$demo_root/arm-report"
firmavex-backend prepare-example riscv32-virt --builtin --output "$demo_root/rv"
firmavex-backend execute riscv32-virt "$demo_root/rv/firmware.elf" --values 2 1 --trust trusted_example --output "$demo_root/rv-positive"
firmavex-backend execute riscv32-virt "$demo_root/rv/firmware.elf" --values 2 0 --trust trusted_example --output "$demo_root/rv-negative"
firmavex-backend reproduce "$demo_root/rv-positive" --trust trusted_project --output "$demo_root/rv-replay"
firmavex-backend export "$demo_root/rv-positive" --output "$demo_root/rv-report"
firmavex-backend prepare-example verilog-icarus --builtin --output "$demo_root/hdl"
firmavex-backend execute verilog-icarus "$demo_root/hdl/counter.v" --trust trusted_example --output "$demo_root/hdl-run"
firmavex-backend export "$demo_root/hdl-run" --output "$demo_root/hdl-report"
```

Use `--trust trusted_project` only after reviewing a developer-controlled custom
project. A trust label is not a sandbox or authenticity proof. Each destination
must be fresh; stop and inspect a nonzero exit. Invalid HDL verdicts intentionally
exit nonzero. The commands above demonstrate ordinary successful paths; the
tests below exercise invalid verdicts, malformed ELF, cancellation and tampering.

In Desktop, use the [Batch 47 ARM procedure](batch45-47-product-workflows.md#batch-47-choose-observe-inspect-and-export-in-the-desktop).
For RV32/HDL, open **Backends**, select the profile, prepare the trusted example,
check readiness and explicitly acknowledge trust. Save a named configuration,
reopen it, recheck readiness/consent, run and inspect progress/result/evidence.
Export, reproduce, and verify that the old export confirmation clears. Opening
history does not rerun the target. Cancellation waits for persistence/cleanup;
partial or missing outcomes do not imply success. Existing real GUI tests cover
named configuration persistence, history reopening, reproduction, cancellation,
waveforms and reports. These are programmatic offscreen Qt checks, not human
usability or frozen/installed consumer acceptance.

## CI coverage repair and validation

The existing product Linux job installed ARM tools only; real RV32/HDL tests
could skip. It now installs those signed-distribution dependencies and inherits
`FIRMAVEX_REQUIRE_RUNTIME=1` and `FIRMAVEX_REQUIRE_BACKENDS=1` throughout its real
test selections. The six-host matrix, action hashes, 25-minute timeout and all
qualification/release gates remain unchanged. Three workflow contract tests were
added. Before repair: **2 failed, 7 passed, 0.10 seconds**. After repair, build-input
and packaging-selection checks: **31 passed, 0.15 seconds**. Actual updated CI
must be checked after publication; local YAML parsing is not native execution.

All pytest commands use `python -B -m pytest -q -ra -p no:cacheprovider` with
`PYTHONDONTWRITEBYTECODE=1`, actual tools on PATH and
`QT_QPA_PLATFORM=offscreen FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1`:

| Selection | Actual result |
|---|---|
| `tests/product/test_observe_integration.py tests/product/test_runtime.py tests/backends/test_riscv_inputs.py tests/backends/test_hdl_waveform_failures.py tests/backends/test_backends.py tests/desktop/test_batch47_real_observation.py tests/desktop/test_real_universal.py` | **182 passed**, zero failures/errors/skips/deselections, **57.17 seconds** |
| `tests/desktop/test_batch48_real_export.py` | **2 passed**, zero failures/errors/skips/deselections, **6.90 seconds** |
| Synthetic export-context plus existing universal/Batch 29/31/47 tests | **172 passed**, zero failures/errors/skips/deselections, **12.37 seconds** |
| Independent review: export-context, Batch 47 state and build-input modules | **67 passed**, zero failures/errors/skips/deselections, **4.48 seconds** |
| `tests/product tests/backends tests/desktop` | **3,464 passed, 22 skipped**, zero failures/errors/deselections, **186.68 seconds** |
| `tests --ignore=tests/product --ignore=tests/desktop --ignore=tests/backends` | **1,365 passed**, zero failures/errors/skips/deselections, **167.56 seconds** |

The last two commands partition the entire repository `tests` tree: **4,829 passed,
22 skipped**, zero failures/errors/deselections, across two invocations. Other
selections overlap and are not additive. Skips require native Windows/NTFS process,
path and locking semantics, a macOS path alias, explicit native candidate
workflows or unavailable UID-map namespace admission. No missing runtime tool
was silently skipped in the required real-tool selections. Existing packaging,
worker, security and research checks remained enabled. Syntax, build-input
versions, YAML parsing, scoped documentation links/references and whitespace
passed. Retained local suite logs are under `/tmp/firmavex-batch48-validation/`.

Independent review found no blocking
defect. Windows/macOS native firmware, WSLg/human usability, installed-product
acceptance, publisher/dependency qualification and hostile workload containment
remain unproven. The MEDIUM concurrent-path-replacement limitation and known
fail-closed Linux namespace/Windows runtime blockers are preserved. PowerShell
and actionlint are unavailable and were not run; no workflow is manually dispatched.
