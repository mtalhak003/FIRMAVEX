# Batch 49 — Offline-first Linux demonstration

This compiler-free Python demonstration uses the existing supervised worker,
trusted ARM Cortex-M3 and RV32 images, and Icarus testbenches. It does not install
or download software, accept arbitrary workloads, alter research campaigns or
approve a runtime. Linux source execution is the supported demonstration path;
native Windows/macOS and consumer installer qualification remain separate.

## Prerequisites and package

Use Python 3.11+ with the installed `firmavex-desktop` Python dependencies,
including `pyelftools`. Optional PySide6 is required only for the GUI walkthrough.
Administrator-trusted QEMU ARM/RV32, ARM/RV32-capable GDB with embedded Python and
`hashlib`, and Icarus `iverilog`/`vvp` must already be available. No ARM or RISC-V
compiler is needed. Dependency discovery and existing admission are unchanged.
Execution uses the existing localhost debugger connection. Offline-first does
not imply host network isolation or safe execution of untrusted projects.

The automatic product workflow builds a Python wheel and source distribution,
this guide as `README.md`, and `SHA256SUMS` in the commit-named
`firmavex-offline-linux-demo-<commit>` artifact. It contains application code and
trusted sample resources, not QEMU/GDB/Icarus, private evidence or research
results. It is not a standalone desktop installer. Download an artifact from the
exact reviewed commit's successful product run; do not treat a different run's
artifact as equivalent.

From a separately reviewed checkout of the matching revision, check the ZIP
before extracting it. Use the SHA-256 reported for that artifact by Actions.
Keep the ZIP outside the checkout in a private folder. Stop on any failure.

```sh
python3 -B -m tools.verify_linux_demo --archive "$DEMO_ZIP" --archive-sha256 "$ACTIONS_SHA256"
```

For a fresh Ubuntu 24.04 environment, install the host packages listed
in the matching checkout's README.md first. From that checkout, use the
following as an ordinary user with a trusted local directory of the three
wheels pinned in `packaging/linux-essentials.lock`.

```sh
python3 -BS -m tools.install_linux_trial --archive "$DEMO_ZIP" \
  --archive-sha256 "$ACTIONS_SHA256" --wheelhouse "$WHEELHOUSE"
```

To download those dependencies instead, replace `--wheelhouse "$WHEELHOUSE"`
with `--download-dependencies`. Keep the trial folder and use the printed
launcher. See `docs/product/linux-beta-acceptance.md` in the checkout for
offline preparation, full Qt installation and removal.

If using a dedicated trusted
environment that already contains the dependencies and no FIRMAVEX installation,
run these commands in the newly extracted directory.

```sh
sha256sum --check --strict SHA256SUMS
PIP_CONFIG_FILE=/dev/null python -m pip --isolated install --no-index --no-deps ./firmavex_desktop-0.3.0.dev2-py3-none-any.whl
python -m pip check
firmavex-demo --help
```

Keep saved projects and results outside the environment and package directory.
Checksums detect byte changes. They do not establish publisher authenticity or
grant permission to redistribute dependencies.

## Preflight, run and verify

```sh
firmavex-demo preflight
```

Preflight executes bounded host version/capability probes of selected trusted
tools, including GDB scripting/architecture support. It starts no firmware or
HDL workload and performs no installation, acquisition or network request. Missing
or rejected tools produce a failure report. Fix their supported installation
separately; do not bypass runtime admission or host security controls.

Run in a new directory outside the source checkout, installed package and any
original evidence/archive:

```sh
(
set -e
demo_parent=$(mktemp -d "$HOME/firmavex-offline-demo.XXXXXX")
demo_output="$demo_parent/run"
firmavex-demo preflight
firmavex-demo run --output "$demo_output"
firmavex-demo verify "$demo_output"
printf 'Saved demonstration: %s\n' "$demo_output"
)
```

The runner creates its output itself; do not precreate the final `run` directory.
It refuses an existing output rather than overwriting, retrying or implicitly
resuming it. Each run has a fixed six-case plan:

| Case | Expected observation, not a general safety conclusion |
|---|---|
| ARM `(2, 1)` | Configured failure observed, one evaluator attempt |
| ARM `(2, 0)` | Configured failure not observed for this vector, one evaluator attempt |
| RV32 `(2, 1)` | `triggered` at the declared completion point |
| RV32 `(2, 0)` | `passed` for this configured observation |
| Trusted HDL counter | Exactly one valid `PASS` marker and a waveform |
| Trusted missing-verdict HDL | `invalid_output`, with a retained waveform; simulator exit zero is insufficient |

ARM uses the original QEMU `mps2-an385` image and its 4 MiB Flash / 4 MiB RAM
configuration. RV32 uses the existing bounded `virt` profile and symbol contract.
HDL remains a self-contained fixed-top `testbench`; no physical FPGA, VHDL,
arbitrary MCU/BIN or hardware support is added.

The runner retains samples, per-case run records, inspected evidence and exported
reports, plus `plan.json`, `preflight.json`, `summary.json` and a bounded file-hash
inventory. It requires the expected real measurement classifications, completion,
cleanup and existing receipt/accounting checks before reporting completion.
ARM charged attempts are evaluator accounting, not independently verified
physical hardware executions. No search-strategy comparison is performed.

`verify` is read-only: it checks the contained archive, record consistency and
hashes without launching tools or firmware, repairing files or resolving retained
administrative paths into new execution requests. Copying the complete archive to
another ordinary directory is supported; all required bytes must be retained.
Changed, missing, unexpected or unsafe files and incomplete/cancelled runs are
rejected. Checksums and internally consistent records do not independently prove
execution or authenticate a modified installation/archive. Observable consistency
is non-atomic; hostile concurrent parent replacement remains an inherited
MEDIUM limitation, not a sandbox guarantee.

An `INCOMPLETE.json` or `FAILED.json` marker overrides any completed-looking
summary; only a successful verification accepts the archive. Capture limits are
512 file/directory entries, 64 MiB of retained bytes and 2 MiB per demo metadata
record. Preflight has a separate 120-second admission deadline; execution phases
share a 300-second deadline. Worker commands admit at most 45 seconds or the
remaining budget, with the existing bounded cancellation/cleanup grace. These
are orchestration limits, not a hard host-wide wall-clock or sandbox guarantee.

Press Ctrl+C to request bounded worker cancellation and owned cleanup. Retain the
partial directory and diagnostics; it must not be presented as a completed demo.
There is no automatic recovery/retry. A separately requested fresh run may repeat
previous work and must use another output directory.

## GUI walkthrough

With an already installed optional desktop environment, run `firmavex-desktop`.
An interactive Linux desktop is required; WSL needs WSLg and is not natively
qualified by cloud offscreen Qt tests.

1. Choose **Try built-in example (no compiler)**, review bindings, and check tools.
   Under **Testing & progress**, observe `2, 1`, then `2, 0`. Inspect requested
   vectors, terminal outcomes and the one-attempt accounting. Only a retained
   real triggering vector enables bounded reproduction. Use a fresh export folder.
2. Open **Backends**, choose RV32, prepare the example, check readiness and
   explicitly acknowledge trust. Save a named configuration, reopen it, recheck
   readiness/consent and run. Change the vector to `2, 0` for the negative case;
   acknowledge the edited project again. Inspect history/evidence and export.
3. Choose Verilog/Icarus and prepare/run the trusted counter. For the invalid
   verdict case, select the demo's retained `runs/hdl-invalid/testbench.v` as a
   trusted developer-controlled source. Execute into the desktop's separate run
   history; never choose the original demo as an execution/export destination.
   Inspect `invalid_output`, the log and waveform, then export them.
4. During a sufficiently long trusted test, request cancellation and wait for
   persistence and cleanup. Open saved records without rerunning; do not infer
   success from a progress bar, missing outcome or a cancellation request alone.

Optional online references describe the existing
[Batches 45–47 GUI contracts](https://github.com/mtalhak003/FIRMAVEX/blob/019a7f014e4cc0dd158cca9f729334efca8b5a01/docs/product/batch45-47-product-workflows.md)
and [Batch 48 evidence](https://github.com/mtalhak003/FIRMAVEX/blob/019a7f014e4cc0dd158cca9f729334efca8b5a01/docs/product/batch48-end-to-end-validation.md).
They are also under `docs/product/` in the included source distribution; the
commands and walkthrough above do not require accessing those online references.
Review paths, diagnostics and supplied metadata before publishing administrative
archives. The original demonstration archive is not modified by these separate
GUI runs.

## Validation and remaining scope

Actual environment: Debian 13 Linux x86-64, Python 3.12.14 and PySide6 6.11.1
for existing offscreen desktop tests. Rechecked developer tools: QEMU ARM/RV32
10.0.13, GDB 16.3 with embedded Python 3.13.5/`hashlib`, Icarus/vvp 12.0. Compiler
tools exist for legacy regression tests but are unnecessary for this demo. Tool
and fresh GDB-data identities matched retained authenticated package provenance;
the old unbound GDB caches were preserved and excluded. This does not establish
complete host-library closure, latest-package freshness or redistribution rights.

All commands use `python -B -m pytest -q -ra -p no:cacheprovider` with
`PYTHONDONTWRITEBYTECODE=1`. Real-tool selections additionally use trusted tools
on PATH and `FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1`; desktop
selections set `QT_QPA_PLATFORM=offscreen`.

| Selection | Actual result |
|---|---|
| `tests/product/test_offline_demo.py tests/product/test_offline_demo_integration.py tests/product/test_packaging.py tests/product/test_build_inputs.py` | **69 passed**, zero failures/errors/skips/deselections, **24.64 seconds** |
| Independent core and CI contract review | **52 passed**, zero failures/errors/skips/deselections, **0.22 seconds** |
| `tests/product tests/backends tests/desktop` | **3,520 passed, 22 skipped**, zero failures/errors/deselections, **207.30 seconds** |
| `tests --ignore=tests/product --ignore=tests/desktop --ignore=tests/backends` | **1,365 passed**, zero failures/errors/skips/deselections, **170.89 seconds** |

The last two commands partition all test directories: **4,885 passed, 22 skipped**
across two invocations. Focused counts overlap and are not added. Skips require
actual Windows/NTFS behavior, a macOS alias, explicit native candidate workflows,
or unavailable UID-map namespace admission. No runtime dependency was silently
skipped in required real-tool checks. The installed-wheel test runs all six real
cases outside the checkout; another real test cancels after the first case and
verifies that the remaining cases never dispatch. Copied archives verify without
tools and with read-only files. Adversarial checks cover changed inputs even
with a rewritten outer inventory, manifest changes during review, missing/extra
files, links, bounded capture, incomplete output and control-flow preservation.

Initial integration attempts reported **5 passed, 2 failed** and then **67 passed,
1 failed** because assertions assumed different exception/partial-marker
contracts. Tests were corrected to require the actual explicit refusal category,
failure/incomplete markers, no completed inventory and rejection by verification;
no safety assertion was dropped. Review also repaired a draft lexical alias
guard before publication, using synthetic strings and a filesystem sentinel,
never protected evidence. There are no outstanding test failures. The development
history retains these failed attempts and scope.

Python syntax, TOML, YAML/staged-build syntax, build-input versions, scoped
documentation links/references and whitespace passed. Actionlint and PowerShell
are unavailable and were not run. Automatic package/artifact CI results require
checking the exact published revision and cannot be inferred from local builds.

The exact staged-copy/build/checksum commands from the new CI steps were also
executed locally with a fresh private staging root. Offline wheel and source
builds succeeded and `SHA256SUMS` verification passed. Local build evidence is
under `/tmp/firmavex-batch49-package-j43rouvm/`; it is explicitly a developer
build, not a retrieved original GitHub artifact. No byte-identical cross-build
claim or runtime binary redistribution follows.

Source/CLI and offscreen GUI tests establish only their actual Linux environment and inputs;
host-matrix tests do not establish native firmware qualification. Production
runtime pins, signing, admission, namespace restrictions, main and frozen
research remain unchanged. No workflow is manually dispatched.
