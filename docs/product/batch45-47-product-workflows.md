# Batches 45–47 — Practical processor, HDL and desktop workflows

This guide distinguishes implemented operations from validation and qualification.
These changes preserve the research protocols, runtime admission, resource limits
and trusted-workload restriction. They do not qualify a Windows runtime, a
hostile-input sandbox, physical hardware or arbitrary firmware.

## Batch 45: observe one chosen ARM input

The existing search and saved-trigger reproduction operations remain available.
The additive `observe` operation requests **one** configured input vector, using
the existing supervised worker, firmware lifecycle, evaluator and result store:

```sh
firmavex observe /path/to/project.json --values 2 1 --output-dir /fresh/positive
firmavex observe /path/to/project.json --values 2 0 --output-dir /fresh/negative
firmavex inspect /fresh/positive
firmavex export /fresh/positive --output-dir /fresh/positive-report
firmavex reproduce /fresh/positive --attempts 1 --output-dir /fresh/reproduction
```

Each destination must be new. Values are decimal uint32 integers in the saved
configuration's input-symbol order and must fit its width and inclusive range.
The example vectors apply to the trusted bundled Cortex-M3 example, not to an
arbitrary imported project. Prepare that compiler-free example through the
existing `firmavex prepare-example --output-dir /fresh/example` command and use
the returned configuration path. Tool discovery and native admission still run;
an available executable is not permission to bypass the qualified profile.

The original `mps2-an385` image and its 4 MiB Flash / 4 MiB RAM configuration
remain unchanged. Input-ready synchronization, injection/readback, completion and
failure observation use the existing ARM executor. A completed observation
charges exactly one evaluator attempt, with budget one. A positive result is
`configured_failure_observed`; a negative result is
`configured_failure_not_observed`. The latter describes only this vector and
does not establish safety or exhausted search. A recorded trigger can be replayed
through the existing bounded reproduction operation. A negative observation has
no saved trigger to reproduce.

The saved result and metadata retain `operation=observation` and
`observation_input`, even when cancellation or infrastructure failure interrupts
the operation. Receipt inspection cross-checks the requested vector, single-attempt
budget and final outcome. Explicit restart of an interrupted observation repeats
that single vector in a fresh directory; it does not start a full search.
Interrupted physical work may have occurred and is not erased. The ARM generic
backend still rejects `Request.values`; this operation does not change that API.

RV32 import validation also rejects mismatched physical/virtual load addresses,
overlapping mappings, unavailable load bytes and entries outside executable
file-backed segments. This matches the existing bare-metal `virt` RAM profile;
it adds no MMU, board or peripheral support. Valid real compiled examples remain
covered by runtime tests. Mutated invalid ELF test fixtures are only inspected,
never executed.

## Validation scope

Batch 45 was exercised on Debian Linux x86-64, Python 3.12.14, using actual
QEMU 10.0.13, GDB 16.3, ARM GCC 14.2.1, RV GCC 14.2.0 and Icarus/vvp 12.0.
The existing offline tool cache was checked against authenticated Debian package
metadata under the host-provided archive keyring. Unbound old GDB bytecode caches
were preserved and excluded by staging authenticated GDB data into a fresh
temporary directory. This developer-tool check is not complete host-library
closure, current-repository freshness or production-runtime qualification.

Focused selection (overlapping broader selections):

```sh
FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 python -B -m pytest -q -ra \
  -p no:cacheprovider tests/product/test_observe.py \
  tests/product/test_observe_integration.py tests/product/test_observe_presentation.py \
  tests/backends/test_riscv_inputs.py tests/backends/test_backends.py
```

**161 passed**, zero failures/errors/skips/deselections, 14.17 seconds. This includes
independent real ARM `(2, 1)` and `(2, 0)` sessions, actual supervised CLI execution,
retained evidence, read-only inspection/export, positive reproduction and cleanup,
plus existing real RV32 and HDL tests. Synthetic cases separately exercise
invalid inputs, strict admission, cancellation/accounting, tampered receipts and
restart. An initial command named a nonexistent RV32 node, collected no tests and
exited 4; it was corrected to the existing backend module before this passing run.

Independent review then found that contradictory observation metadata in an
unfinished/recovered archive could bypass terminal-product verification and
restart as search. Observation declarations are now checked before inspection or
recovery, regardless of terminal record kind. Fourteen malformed-declaration
regressions plus a valid unknown-accounting recovery case cover refusal before
dispatch/output and preservation of the legitimate single-vector restart. The
final focused command above passed **178 tests**, zero failures/errors/skips/
deselections, **14.47 seconds**. The owned services/worker/protocol/CLI/storage
selection passed **281 tests**, zero failures/errors/skips/deselections,
**1.54 seconds**. The earlier full `tests/product tests/backends` run passed
**2,950 tests, 13 skipped**, **100.54 seconds**, before this final metadata repair;
it is not presented as a post-repair complete-suite result. Skips require native
Windows/NTFS, explicit candidate dispatch or unavailable UID-map namespace
admission. Python syntax, build-input versions, scoped documentation links/commit
references and whitespace passed. No workflow was changed or manually dispatched;
PowerShell and actionlint were unavailable.

Linux simulator results do not establish Windows/macOS/WSL qualification or native
desktop acceptance. These are bounded regression tests, not a research campaign
or strategy comparison. The inherited non-atomic/hostile-parent-replacement
limitation and fail-closed namespace/runtime restrictions remain.

## Batch 46: keep waveforms from completed invalid HDL verdicts

The Icarus backend still requires one exact supported verdict marker. A missing,
duplicate or contradictory marker remains `invalid_output`; neither `$finish`
nor simulator exit zero establishes a passing test. The completed simulation now
passes the same bounded artifact and tool-identity checks as a valid verdict,
retains a safe generated VCD and includes its bytes in the existing report export.
This makes a broken testbench diagnosable without reclassifying it as success.

Use the existing processor/HDL workspace to open the saved result and export it,
or the existing backend CLI. Exported `REPORT.md` preserves `invalid_output`;
`checksums.json` covers the waveform and supported logs. A missing waveform is
not fabricated. Oversized, linked or changed-tool artifacts still fail closed.
This change applies to completed simulations, not guaranteed retention after a
timeout or interruption. The fixed `testbench` top, supported Verilog subset and
trusted-workload restriction remain; no FPGA hardware or VHDL support is added.

Three new real Icarus simulations cover missing, duplicate and contradictory
verdicts, waveform identity/export, unchanged input and child cleanup. Five
synthetic cases check oversized/symlinked/hardlinked artifacts and changed
compiler/simulator identities. The eight cases failed before the fix (**8 failed,
1.00 second**) and passed after it (**8 passed, 0.96 seconds**). An initial related
selection passed **190 tests, 9 deselected**, **8.83 seconds**, with no skips or
failures. The nine excluded nodes required the separate real processor paths,
which were then included in the final Batch 46 selection. These observations
are Linux execution evidence, not native Windows/macOS qualification.

Final command:

```sh
FIRMAVEX_REQUIRE_BACKENDS=1 python -B -m pytest -q -ra -p no:cacheprovider \
  tests/backends/test_hdl_waveform_failures.py tests/backends/test_backends.py \
  tests/backends/test_records_security.py tests/backends/test_process_security.py
```

**199 passed**, zero failures/errors/skips/deselections, **15.25 seconds**,
including the real processor regressions. Python syntax and whitespace checks
passed; existing export schemas, production profiles and shared security
validation are unchanged.

## Batch 47: choose, observe, inspect and export in the desktop

1. Open an ARM project or create the built-in compiler-free example. Select
   **Testing & progress**. **Run bounded search** remains a separate action using
   the saved strategy/budget; its settings are not replaced by observation mode.
2. Under **Observe one exact input vector**, enter comma-separated values in the
   configured symbol order. Decimal and `0x` hexadecimal are supported; for the
   built-in example use `2, 1` or `2, 0`. The bounded field rejects wrong widths,
   gaps, invalid integers and out-of-range values before saving or dispatch.
3. Choose **Observe this input once**. The existing worker creates a fresh run,
   shows a one-attempt progress range and disables conflicting controls. The
   requested vector remains visible on positive, negative and retained cancelled
   results. Pending/failed observations clear earlier trigger/evidence labels;
   absence of a completed receipt is not success. Cancellation uses the existing
   worker/resource cleanup and preserves charged evaluator accounting.
4. In **Results & reproduction**, inspect the exact requested vector, triggering
   vector if present, measurement mode, completion/evidence and accounting.
   Reproduction requires a retained real-firmware trigger; a negative or synthetic
   record cannot invent one. Explicit restart warns that an observation repeats
   its requested vector and that prior attempted work can repeat. Declining the
   default-No confirmation dispatches nothing.
5. Export to a fresh report folder using the existing confirmation and checksum
   workflow. The confirmed folder can be opened explicitly; this does not rerun
   firmware. Read the evidence limitations before sharing an administrative report.

Opening saved results is now transactional in both ARM and processor/HDL
workspaces: the current validated result, path, view and export association remain
selected until the worker successfully inspects the requested folder. Rejected,
failed or cancelled inspection cannot bind old displayed evidence to the new
folder. A successfully changed result selection invalidates old export feedback;
unchanged reinspection of the same ARM result retains it. Inspection is read-only
and does not establish independently verified guest execution.

Portable coverage includes synthetic success/error/cancellation/invalid-vector
transitions, inspection refusal, missing tools, changed/same saved results and
correct export source selection. A separate real Linux offscreen-Qt test prepares
the trusted compiler-free example, observes both vectors, checks receipts and
reaped children, exports the negative result without changing it, opens the saved
positive result, reproduces it once, then cancels an admitted observation with an
unreachable declared completion. No original firmware bytes are changed. This is
actual emulated ARM execution through the GUI/worker path, not human usability,
native Windows, frozen installer or hardware qualification.

An early real-GUI test failed because its assertion used the wrong existing
receipt nesting; the test was corrected to `evidence.observation.inputs_read_back`
without changing production evidence. Independent review then caught stale prior
trigger/evidence labels after a new observation failed; the labels were reset and
a regression added. A second review found no blocking implementation defects;
restart wording was clarified to distinguish observation from search.

Published earlier-batch product CI was independently inspected through public
GitHub job pages: Batch 45
[`46301581667`](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46301581667)
at `16dd7d7db9b33dc7765ec5b5aec4cf6f5ab6c4ca` and Batch 46
[`46301702713`](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46301702713)
at `4e7cf484ad1aaaa3fbcd84383d7ec71809656904` each completed **7/7 jobs successfully**.
These include six host-matrix jobs and the Ubuntu real-firmware/research job;
Windows/macOS host regressions do not qualify native firmware execution. Separate
Batch 46 [aggregate isolation](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46301702655/job/141467842395)
and [Windows lifecycle](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46301702710/job/141467843220)
gates failed: namespace `RTM_NEWADDR: Operation not permitted` with cleanup, and
QEMU version/hash plus GDB hash mismatch before installer transitions. Fixed
CPU/process/OOM checks passed. No kernel-policy cause, compatible vendor closure
or qualification is inferred. Distribution/native-release workflows displayed
cancelled, not validated releases. Batch 47 automatic outcomes require its own
published revision and are not inferred from these earlier passes.

### Final Batch 47 local validation

Debian Linux x86-64/Python 3.12.14, PySide6 6.11.1, the authenticated developer
tools described above and `PYTHONDONTWRITEBYTECODE=1`. All commands use
`python -B -m pytest -q -ra -p no:cacheprovider`:

| Selection | Environment flags in addition to those above | Actual result |
|---|---|---|
| `tests/product tests/backends tests/desktop` | `QT_QPA_PLATFORM=offscreen FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1` | **3,431 passed, 22 skipped**, zero failures/errors/deselections, **174.31 seconds** |
| `tests --ignore=tests/product --ignore=tests/desktop --ignore=tests/backends` | `QT_QPA_PLATFORM=offscreen` | **1,365 passed**, zero failures/errors/skips/deselections, **169.15 seconds** |
| `tests/desktop/test_batch47_workflow.py`, after the final restart-warning clarification | `QT_QPA_PLATFORM=offscreen` | **30 passed**, zero failures/errors/skips/deselections, **2.27 seconds** |

The first two selections partition the repository's `tests` tree: **4,796 passed,
22 skipped**, zero failures/errors/deselections, across two commands rather than
one invocation. The additional focused result overlaps and must not be added.
The 31 new Batch 47 cases comprise 30 synthetic state tests and one actual Linux
ARM GUI/worker end-to-end test. The broader selection also exercised existing
packaging, process/security, ARM/RV32/HDL and desktop tests; no installed/frozen
native Windows test is inferred. Skips require Windows/NTFS process/path/locking
behavior, a macOS path alias, explicit Windows candidate workflows or locally
unavailable UID-map namespace admission. No checks were disabled.

Python syntax, build-input versions, new/modified-file whitespace, documentation
links/anchors and commit references passed. PowerShell, actionlint and native
Windows/macOS validation were unavailable and not run. No workflow was changed.
Retained local test logs are outside the repository; original research/campaign
archives and protected evidence were neither inspected nor modified.
