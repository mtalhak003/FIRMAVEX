# Batch 52 — Linux desktop onboarding and result context

Date: **2026-12-01, Asia/Karachi**. Development baseline:
`25ac669b9e0715caf743a5cb068cf38d82e36fb2`.

## Prepare the environment

Use an existing reviewed development checkout and an ordinary Linux graphical
session. WSL needs WSLg; offscreen automated tests are not interactive WSL
qualification. Only trusted projects/examples and administrator-trusted tools
are supported. No hostile-input sandbox or arbitrary MCU/BIN/hardware support
is added.

The [README source-install commands](../../README.md#install-and-launch) now list
the Qt host libraries and all three backends' dependencies. Ubuntu's
`qemu-system-arm`, `qemu-system-misc`, `gdb-multiarch` and `iverilog` supply the
selected execution tools. GDB needs embedded Python, `hashlib`, and the selected
target architecture. The Debian development package already declares these
dependencies; this batch does not change or qualify an installer.

Install dependencies separately using your trusted system/software manager.
Source setup also needs Python 3.11+ and the desktop Python dependencies. Initial
installation can require downloads; local execution requires no account, external
network connection or telemetry once dependencies are available. QEMU/GDB use
local loopback communication. Nothing is installed by merely
opening the GUI or choosing a testing method. ARM/RV32 built-in images are
prebuilt, so no cross-compiler is needed for them. Icarus remains required to
compile/simulate Verilog. Cross-compilers are optional for building your own
firmware and necessary for the corresponding developer regression fixtures.

## First-user walkthrough

Launch `firmavex-desktop` from the installed environment, or use
`python -m firmavex.desktop.app` for source operation. The desktop entry point
reports missing Qt or a missing graphical session without assuming success.

1. Choose **ARM Cortex-M3**, **RISC-V RV32** or **Verilog / Icarus** in first-launch
   setup. ARM retains its existing runtime check and compiler-free project path.
   RV32/Verilog can finish the review and open their own workspace without ARM
   tools. This records **onboarding review only**: runtime checks and qualification
   remain `not_assessed`; no sample, probe or target starts automatically.
2. In the selected workspace, check runtime readiness. Missing or rejected tools
   remain blocking diagnostics. Repair the trusted dependency installation;
   do not disable admission or platform controls. Prepare the independent example,
   inspect its input/configuration and explicitly acknowledge trust before Run.
3. ARM uses the project editor and can search or observe an explicit vector.
   Its bundled `mps2-an385` example observes a configured failure for `(2, 1)`
   and no configured failure for `(2, 0)`. The original 4 MiB Flash/RAM layout
   is unchanged. RV32 observes the declared two-input vector; Verilog runs a
   self-contained testbench and retains its verdict/log/waveform. These are
   different testing methods, not interchangeable firmware searches.
4. Save a named RV32/HDL configuration, reopen it, then recheck readiness and
   acknowledge trust. Reopening verifies the imported snapshot, not a changed
   original build. It performs no target execution. ARM projects likewise keep
   their immutable image and saved configuration history.
5. During a newly admitted ARM search, observation, replay or restart, the view
   selects the new run and displays pending evidence. Old triggers, completed
   reports and export destinations are cleared from the view. Previous files
   remain on disk. A rejected dispatch or failed output allocation preserves the
   previous selection and displays the failure instead.
6. Request cancellation and wait for worker persistence/cleanup. A pending or
   failed operation is not a passing result. Reopen a workspace after cancelled
   closure only after its worker is idle; it is usable again without dispatching
   another test. No automatic retry or restart is introduced.
7. Inspect the saved result and its completion/evidence/accounting. Reproduce
   supported findings only with explicit intent. Export into a fresh folder and
   review its report/checksums. HDL exports retain supported waveforms. Reopening
   a result or exporting never reruns firmware. Review paths and diagnostics
   before sharing administrative exports.

Welcome now provides visible RV32 and Verilog workspace shortcuts. Switching
methods is blocked during active work/cleanup. Profile changes still clear
trust; compatibility checks, timeouts, signatures and worker admission are not
bypassed by any onboarding control.

## Demonstrated defects and repairs

- The ARM-only wizard previously prevented finishing setup when ARM tools were
  absent, even for HDL/RV32 users; cancelling merely deferred the same wizard to
  the next launch. Explicit review-only method routing fixes that navigation
  problem without claiming tool readiness.
- A new ARM search could display the prior run's trigger, completed evidence,
  report and export. Replay/restart had the same pending-context gap. A shared
  GUI helper now selects pending context only after dispatch is accepted.
  Rejection preserves specific synchronous errors and prior saved evidence.
- Closing a backend workspace during work left its retained `_closing` flag set
  after cancellation, so reopening produced disabled controls. The flag is reset
  only after the existing busy guard confirms the previous worker is idle.
- Setup preference writes now use the existing safe-root guard; invalid roots
  remain visible failures without marker writes. Pending cancellation cannot
  finish a review during the busy-to-idle transition. These checks do not supply
  atomic filesystem snapshots or hostile-parent isolation.

## Actual validation and failed attempts

Host: Debian Linux x86-64, Python 3.12.14, PySide6 6.11.1 and offscreen Qt.
There is no DISPLAY/Wayland session: no human/interactive desktop, WSLg or native
Windows acceptance was performed. Retained tool versions were QEMU ARM/RV32
10.0.13, GDB 16.3 with Python 3.13.5/`hashlib`, ARM/RV GCC 14.2.1/14.2.0 and
Icarus/vvp 12.0. All 78 retained executable/GDB-data identities and sizes matched;
this is continuity, not fresh publisher authentication or complete DLL/library
closure. No tools were downloaded or installed for the local checks.

| Actual selection | Result |
|---|---|
| First GUI draft selection | **76 passed, 2 failed**, 7.77 s; wrong synthetic fixture import |
| Corrected fixture selection | **78 passed**, 7.28 s |
| Expanded GUI/setup/reporting/integrity selection | **178 passed**, 9.08 s |
| First strengthened real GUI selection | **2 passed, 2 failed**, 15.53 s; overly strict comparison of an explanatory note |
| Corrected context units plus four real GUI cases | **26 passed**, 22.54 s |
| Independent final GUI/setup/legacy review selection | **109 passed**, 4.97 s |
| Initial product/backend/desktop, retained after reconnect | **3,589 passed, 22 skipped**, 207.94 s |
| Complementary research suite | **1,392 passed**, 169.40 s |
| Strengthened real Icarus close/cleanup/reopen check | **1 passed**, 1.28 s |
| Final product/backend/desktop with that check | **3,589 passed, 22 skipped**, 196.97 s |

All successful selections had zero failures/errors/deselections; focused ones
had no skips. The final product selection plus complementary research partition
all test directories: **4,981 passed, 22 skipped**. Earlier/focused/reviewer
counts overlap and are not added. Native
Windows/NTFS, a macOS alias, explicit candidate workflows and unavailable UID-map
namespace admission explain the skips; no required real-tool dependency was
silently skipped. The initial completed full-suite logs survived a reconnect;
their exec-session handles did not. The research result is retained completed
pytest evidence, not a newly claimed rerun or recovered shell exit code. The final
product selection was rerun after strengthening real cancellation/reopening and
its successful shell exit was observed directly.

The test import was corrected to reuse the existing `Controller`. The save/open
comparison now verifies every identity/configuration field, the exact expected
operation-specific note, and all persisted bytes. No safety assertion was
removed to hide a failure. Existing real tests were strengthened rather than
duplicating their firmware runs: ARM pending search/replay and cancellation,
RV32/HDL first-launch routing, immutable configuration save/open, reproduction,
inspection, export hashes and a missing-waveform rejection on a separate copy.
The strengthened real Icarus case closes the actual window after simulator
output, verifies cancellation/owned cleanup, reopens the same workspace and
checks its retained bytes. Original saved evidence stays unchanged. The app's offscreen entry-point smoke
also exited **0** using fresh private XDG directories and a 20-second bound.
Python AST, 194 local Markdown targets, shared main/development file identities
and whitespace checks passed. Actionlint and PowerShell are unavailable and were
not run; no development workflow or PowerShell file changed in this batch.

Use the existing trusted Python/tool environment, `PYTHONDONTWRITEBYTECODE=1`,
and `python -B -m pytest -q -ra -p no:cacheprovider`:

```sh
QT_QPA_PLATFORM=offscreen FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 \
  python -B -m pytest -q -ra -p no:cacheprovider tests/product tests/backends tests/desktop
FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 \
  python -B -m pytest -q -ra -p no:cacheprovider tests \
  --ignore=tests/product --ignore=tests/backends --ignore=tests/desktop
```

## Separate main-compatible reporting repair

Legacy replay with zero attempts returned `reproducible=True` without any
observations and could make report generation minimize and report success.
Both legacy entry points now require an exact positive integer before observation,
candidate consumption or search. Valid/default-three records stay unchanged.
The same repair/test file is backported to development; frozen experiment paths
do not call these legacy helpers.

The isolated, independently reviewed main-based
[candidate `6460179f2368dd3ac8ca607bdd5564764a8f113f`](https://github.com/mtalhak003/FIRMAVEX/commit/6460179f2368dd3ac8ca607bdd5564764a8f113f)
has 21 synthetic cases: baseline **16 failed, 5 passed**, then **51 passed** with
existing integrity cases. Its complete main research suite passed **1,392 tests,
173.94 s**, zero failures/errors/skips/deselections. Exact-revision
[reporting CI 46645297997](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46645297997)
passed **2/2 Python jobs**. Raw CI JUnit totals were not retrieved.

The draft-PR creation attempt returned GitHub GraphQL `Forbidden`; no PR creation
or merge is claimed. An authorized maintainer can open the
[focused draft comparison](https://github.com/mtalhak003/FIRMAVEX/compare/main...integration/batch52-replay-validation?expand=1).
Main remains `0088cecb6dffe819c0274d397fafd8a6cc2bdbdc`.
[Issue #11](https://github.com/mtalhak003/FIRMAVEX/issues/11#issuecomment-7262735941)
requires a draft and explicit approval before any merge. This candidate contains
no desktop dependencies, runtime promotion or full product-branch merge.

## Remaining limits

Actual interactive Linux/WSLg usability and clean-machine installation remain
unverified. Offline-pack installation's existing local filesystem thread cannot
be actively cancelled like a supervised worker; this batch does not change or
claim to fix that behavior. The MEDIUM hostile-parent-replacement limitation,
fail-closed Linux namespace blocker, Windows runtime provenance/admission and
consumer acceptance, and macOS execution restriction remain. No frozen protocol,
campaign, research evidence, runtime pin, signing or isolation policy changed.
Subsequent product CI must be checked at the exact published development commit;
local or candidate-main success is not its result. No manual CI dispatch or
automatic main merge is performed.
