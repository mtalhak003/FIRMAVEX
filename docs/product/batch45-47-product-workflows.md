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
