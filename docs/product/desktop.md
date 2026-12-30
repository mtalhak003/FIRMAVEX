> Current distribution and native runtime qualification: [Batch 3](batch3.md).
> This document describes the Batch 2 UI workflow; its earlier platform limitations
> are historical where superseded by the Batch 3 validation record.

# FIRMAVEX Desktop — Batch 2

Batch 2 is a functional PySide6 desktop workflow around the Batch 1 engine, not a
standalone native installer. No firmware runs on startup, project import, tool
checking, result inspection, or export. Every firmware execution uses the existing
supervised worker and evaluator accounting. Frozen research data remain separate.

## Install and launch on Ubuntu/WSL

Use Ubuntu 24.04+ or an existing Python 3.11/3.12 installation. WSL needs WSLg for
interactive windows; an SSH/headless terminal alone is insufficient. Keep projects,
virtual environments, and outputs on the Linux filesystem under your home folder.

The following creates a fresh checkout and environment; it does not modify an
existing FIRMAVEX repository, research archive, backup, or analysis directory:

```bash
bash <<'FIRMAVEX_DESKTOP'
set -euo pipefail
sudo apt update
sudo apt install --no-install-recommends -y git python3 python3-venv \
  gcc-arm-none-eabi qemu-system-arm gdb-multiarch \
  libegl1 libgl1 libopengl0 libxkbcommon-x11-0 libxcb-cursor0
FIRMAVEX_DESKTOP_ROOT=$(mktemp -d "$HOME/firmavex-desktop-batch2-XXXXXXXX")
git clone --branch product/desktop-batch2 --single-branch \
  https://github.com/mtalhak003/FIRMAVEX.git "$FIRMAVEX_DESKTOP_ROOT/source"
cd "$FIRMAVEX_DESKTOP_ROOT/source"
python3 -c 'import sys; assert sys.version_info >= (3,11), "Python 3.11 or newer is required"'
python3 -m venv "$FIRMAVEX_DESKTOP_ROOT/venv"
source "$FIRMAVEX_DESKTOP_ROOT/venv/bin/activate"
python -m pip install '.[dev,desktop,gui-test]'
QT_QPA_PLATFORM=offscreen python -m pytest -q tests/product tests/desktop
QT_QPA_PLATFORM=offscreen firmavex-desktop --smoke-test
printf '\nInstalled environment: %s\nLaunch later with:\nsource "%s/venv/bin/activate"\nfirmavex-desktop\n' \
  "$FIRMAVEX_DESKTOP_ROOT" "$FIRMAVEX_DESKTOP_ROOT"
firmavex-desktop
FIRMAVEX_DESKTOP
```

The validation command includes bounded independent firmware tests, not the
controlled research campaign. Only the final command opens an interactive window.
If WSLg is unavailable, validation can run offscreen but interactive use remains
blocked until a graphical session is available. ARM-capable GDB is discovered
as `arm-none-eabi-gdb` or `gdb-multiarch`; the product does not require a symlink.

For a GUI-only installation, use `python -m pip install '.[desktop]'`.
For a CLI-only installation, use `python -m pip install .`.
Both `firmavex-desktop` and `firmavex desktop` launch the same application.
`firmavex-desktop --project /path/to/project` opens a saved project without running
firmware. `--smoke-test` starts/closes the widgets without tool or guest dispatch.

## Guided first demonstration

1. On Welcome, select **Check runtime tools**. Review executable versions and
   limitations. Tool presence is not proof of firmware compatibility. ARM GCC is
   additionally required for the example build.
2. Select **Build independent example**. The compiler runs in the worker; the
   imported project opens only after cleanup. No guest firmware runs during build.
3. Review Project & configuration. The example uses two ordered uint32 inputs
   `product_inputs[0]`, `product_inputs[1]`, inclusive domain `0..3`, readiness
   `product_input_ready`, completion `product_complete`, and failure condition
   `product_failure == 1`. Its enumerative budget is 16, without a seed.
4. Select **Validate firmware & tools**, then **Run bounded test**. Progress shows
   charged attempts, exact vectors, observations, bounded signatures, and events.
   The ordinary public `safe` status is displayed as **Condition not observed**;
   it is not a safety judgment. Only one operation can run at a time.
5. The defined example trigger is `[2, 1]`, reached at charged attempt 10. In
   Results, inspect the readable report and retained evidence.
6. Select three repetitions and **Reproduce exact triggering vector**. Reproduction
   owns a separate budget/result directory and uses the original image/tool
   identities. Infrastructure failure makes reproduction indeterminate.
7. **Export report & evidence** creates a new export directory. The original run
   remains unchanged. Exports are private administrative data until reviewed.

Linux offscreen screenshots, captured from real widgets:

![Desktop welcome](screenshots/welcome.png)

![Actual independent example result](screenshots/actual-example-result.png)

The result screenshot displays a copied, verified archive from an actual desktop
integration test. Screenshot capture performed archive inspection only, without
rerunning firmware or changing that archive. It is not synthetic GUI evidence.

## Import your compatible firmware

Choose a regular ELF file and a fresh project folder. Set the ordered input
bindings, input-ready/completion function symbols, uint32 domain, failure symbol
and equality value. Choose enumerative, random, or feedback-guided search. Seeded
strategies require an explicit integer seed. Configure budget, timeouts, signature
collection, and optional absolute tool overrides. Guided search requires signatures.

Supported firmware is ELF32 little-endian ARMv7-M/Cortex-M3, with reset vectors,
DWARF uint32 bindings, and QEMU `mps2-an385`-compatible memory/peripherals. The
profile uses flash `0x00000000..0x003fffff` and RAM `0x20000000..0x203fffff`.
Typed scalar/one-dimensional array-element inputs share inclusive uint32 bounds.
The ready function must occur after initialization and before input consumption;
the completion function must precede failure observation. These functions must
be distinct. Numeric fields support decimal and `0x` hexadecimal, including the
entire uint32 range.

Static validation cannot establish peripheral compatibility. BIN, stripped ELF,
other CPU/board profiles, arbitrary debugger expressions, hardware probes,
interactive peripheral input, and automatic vulnerability judgments are unsupported.

Project import copies firmware unchanged. Projects have an identity marker,
immutable firmware, append-only configuration versions, atomic active-config
replacement, and native writer ownership. Changed imported images are rejected.
Each command dispatches an immutable saved configuration snapshot, so another
window cannot change the admitted settings by editing the active project file.
Run results import their own image/configuration and remain independent of later
project edits. Observed consistency checks are not an atomic filesystem snapshot.

## Progress, cancellation, recovery, and evidence

The GUI uses queued signals from a QThread around the existing supervised worker.
Import, project verification, and configuration saves also run off the GUI thread.
Fields/actions that could start a conflicting operation are disabled while busy.
Navigation, rendering, and cancellation remain responsive. No QThread is forcibly
terminated. Closing an active window requests cancellation and waits asynchronously
for worker cleanup; a project filesystem operation is allowed to finish first.

The table retains the latest 500 observations and the log 1,000 blocks. Full
registered evidence remains in the archive. Diagnostic transport previews are
explicitly bounded/labeled; scientific counts and vectors are never truncated.
Infrastructure/observation failure stops dispatch and cannot become a safe result.

### Saved runs in the processor and HDL workspace

Verifying, comparing or exporting a saved run keeps the current list and
selection. Use **Refresh** to pick up folders added or removed outside
the workspace. This clears the displayed summaries. Use **Inspect summaries**
to update outcomes and reapply the current filter. Neither action executes
firmware or HDL.

The list reloads after a run attempt or a change of configuration folder.
If you close the workspace during a run, it waits for worker cleanup and
releases the main window first. The next visit reloads the list, including
any partial run the worker saved.

### Opt-in Qt diagnostics for WSLg

For a local investigation of focus, modality, input delivery, or apparent GUI
stalls, launch the desktop from an Ubuntu/WSLg terminal with an explicit log
destination:

```bash
FIRMAVEX_QT_DIAGNOSTICS_FILE="$HOME/firmavex-qt-diagnostics.jsonl" firmavex-desktop
```

For the current close and verification controls, see the
[Linux desktop retest](linux-beta-acceptance.md#desktop-retest). The opt-in log
includes a random session ID on each record, shared across rotations for one
launch. A `backend_verification` record distinguishes dispatch, the first
cancellation request and the terminal result or error. Only recognized outcomes
are recorded. A cancellation request can race with completion. Check the result
before treating the operation as cancelled. Visibility, activation, blocking and
enabled changes propagated to child widgets are suppressed to retain more history.

The variable is unset by default, so ordinary launches do not collect Qt
diagnostics. The JSONL log records UTC/monotonic timestamps, a one-second GUI
event-loop heartbeat, selected window/focus/modal/visibility/enabled events,
and mouse press/release delivery. Heartbeat records include worker progress
event counts, queued-event delay, and synchronous GUI-handler durations. It
does not record widget text, window titles, mouse coordinates, firmware data,
or user paths. Keep the log local and review it before sharing.

The active log is limited to 1 MiB with one 1 MiB rotated backup at the same
destination (the backup suffix is `.1`). This instrumentation is for diagnosis,
not a behavior fix or acceptance test; automated/offscreen checks do not replace
interactive WSLg reproduction and retesting.

Use **Open run folder** to inspect results without executing firmware. Unfinished
archives have no assumed completion. **Mark interrupted run recovered** requires
explicit confirmation and preserves unknown accounting. **Restart as a new run**
requires explicit authorization and repeats a fresh search in a new directory;
partial strategy-state continuation is not implemented. Completed jobs are not
rerun automatically. Missing receipts remain explicit, with execution verification
failed. A pre-terminal result artifact is not promoted to a completed database run.

Counts are charged evaluator attempts and completed observations, not independently
verified physical executions. Emulator receipts do not establish hardware behavior,
security guarantees, coverage, or complete-path identity. Review absolute paths,
input values, firmware ownership, supplied settings, and diagnostics before sharing
reports. No finding repairs or changes the Step 19 research evidence gap.

## Platform readiness and CI

| Area | Linux | Windows | macOS |
| --- | --- | --- | --- |
| Desktop | Offscreen widgets and real workflow tested locally | Native offscreen Qt/installation CI passed (3.11/3.12) | Native offscreen Qt/installation CI passed (3.11/3.12) |
| Firmware execution | Bounded actual ARM/QEMU/GDB checks pass locally | Explicitly blocked pending native ARM qualification | Native ARM execution unverified |
| Process ownership | POSIX worker group/direct-child cleanup tested | Job Object native host-process tests passed in CI | POSIX abstraction; native host tests passed in CI |
| Installer/runtime pack | Python wheel/source installation | No signed installer/runtime pack | No notarized installer/runtime pack |

The existing Windows firmware gate is deliberately retained. Passing a host Python
Job Object test or opening a Qt window does not prove ARM firmware execution.
Selected executable/wrapper identities do not inventory every shared library.
Power-loss durability and network-filesystem behavior are not qualified.

Batch 1 Actions run **38166140242** was observed as failed on the public GitHub
page. Detailed logs required sign-in and REST API access returned Forbidden.
The old Ubuntu Python 3.11 unit selection passed when reproduced in a fresh local
3.11 environment; that does not identify or erase its historical CI failure.
Batch 2 adds explicit build-backend development dependencies, desktop/package
checks, Windows host ownership tests, and public JUnit-derived job summaries.
Batch 2 run [38255127322](https://github.com/mtalhak003/FIRMAVEX/actions/runs/38255127322)
passed all six native OS/Python matrix jobs and the Ubuntu real-firmware job
for code commit `84c0561f7798ffc45096a9df6da40cd6129dd3e8`. These native host/Qt
checks do not qualify Windows/macOS ARM execution, interactive usability, or installers.

## Next batch

Prioritize native Windows/macOS ARM runtime qualification, any remaining CI
failures, application usability testing on WSLg/native displays, and signed
installers with license-compliant runtime dependency management. Retain unsupported
platform gates until qualified. Add project/result history navigation, improved
report presentation, and crash/cancellation soak tests before a v1.0 claim.

### Batch 56.1 investigation of Issue #19

Linux beta acceptance remains **NO-GO**. On Ubuntu
24.04 WSL2/WSLg with PySide6 6.11.1, the operator reported reopening a Verilog
run, verifying the waveform and exporting both reports before a close attempt
left the backend inaccessible, absent from Alt+Tab, and the main window blocked.
The reported process state was Sl+. The earlier XCB suspension is separate.

The initial and recovery manifests verified (10/10 and 2/2). The initial
Wayland log ends at 10:11:06.901 UTC. Only the recovery bundle covers recovery.
Reading the rotated file before the active file gives the following timeline
for 2026-12-24 UTC across 2,353 rotated and 1,321 current records.

- 10:22:55.226 opens mid-session with UniversalWindow already visible, enabled
  and WindowModal. Activation at .229 and button focus at .251 recur with
  repeated deactivation and focus loss. From 10:24:36.618 to 10:28:38.491
  focus stays absent. No recorded mouse press reaches the app before recovery.
- 10:30:03.234 backend activation and .246 button focus precede deactivation
  at 10:30:05.877 and focus loss at .885. At .894 QWindow and UniversalWindow
  hide and the modal snapshot clears. This fits the reported Alt+F4. The
  recorder did not identify keys, close delivery, acceptance or surface exposure.
- 10:30:05.953 MainWindow activates, then button focus returns at .958.
  At 10:30:07.412 mouse presses resume and QListWidget gains focus at .414.
  The current file begins at 10:30:07.871 and continues through 10:31:51.589.
- Across 537 heartbeats maximum excess delay was 150.777 ms. All showed
  16 emitted, 16 delivered and zero pending. These counters cannot prove
  controller idleness. Neither the original close nor the export sequence
  can be reconstructed from the retained interval.

MainWindow owns and reuses one WindowModal backend. SetupWizard accepts before
opening it. Returning to ARM or setup closes the idle backend. Directory
pickers are backend-parented and cancellation dispatches nothing. An idle
close accepts and normally hides the widget. Busy shutdown requests cancellation,
ignores close and retries on controller idle after thread cleanup. Reopening
clears the deferred-close flag. Main shutdown also waits for backend cleanup.
No retained evidence distinguishes a missed close, a deferred close or a
surface/activation problem in Qt or WSLg. No lifecycle change is justified.

Opt-in diagnostics now record close requests, spontaneous delivery, backend
shutdown decisions, blocking/unblocking, exposure events and Qt surface
visibility, exposure and activation. Heartbeats sample the modal widget and
modal window. Child activation duplicates are suppressed to conserve history.
Qt exposure does not prove physical visibility.

#### WSLg post-export retests on 2026-12-24

Both platforms retained verification reports. All 15 backend export checksums
matched on each platform. The Wayland diagnostic manifest verified 3/3 files,
the final XCB manifest 2/2 and the intermediate XCB snapshot 2/2. Session
lengths below use the last elapsed counter. Rotation retained only the last
part of each session. All times are UTC.

- **Wayland** reached about 7 min 22 s. Both retained backend decisions
  (10:46:56.215 and 10:47:08.632) recorded `accepted=true`, `busy=false`.
  The first was followed by unblocking, backend hide and a mouse press with
  no modal widget. The second is the last record.
- **XCB** reached 47 min 05 s. The controlled close at 12:04:30.675 recorded
  `accepted=true`, `busy=false`. Unblocking and backend hide followed, then
  a mouse press at 12:04:32.574 with no modal widget.

The operator reported responsive physical navigation after export on both
platforms and a previous automated run of 131 passes. Qt delivery records
alone cannot establish what the operator saw or clicked. Earlier Wayland
sessions overlapped with an older instance. Extended single-instance Wayland
testing and confirmation of cancellation during verification remain open.
The original inaccessible modal window remains unexplained. Keep Issue #19
open and Linux beta acceptance at **NO-GO**.

#### Automated Verilog close and reopen test

Use a development checkout with the GUI test dependencies, Icarus Verilog
and VVP installed. Run one session at a time from a terminal connected to
the display being tested. For a quick check omit `FIRMAVEX_MODAL_SOAK=1`.

```bash
export FIRMAVEX_REQUIRE_BACKENDS=1 PYTEST_QT_API=pyside6
QT_QPA_PLATFORM=wayland FIRMAVEX_MODAL_SOAK=1 python -B -m pytest -q -s tests/desktop/test_modal_icarus.py
QT_QPA_PLATFORM=xcb FIRMAVEX_MODAL_SOAK=1 python -B -m pytest -q -s tests/desktop/test_modal_icarus.py
```

This test uses one desktop session and a temporary workspace. It waits for
the simulator to print a marker before testing **Cancel**, workspace closure
during execution and a three-second timeout on separate runs. It checks the
saved outcomes, confirms the child processes exited and reopens the workspace
after each interruption. The timeout should report a deadline failure.
Neither cancellation should report a completed simulation.

Next it runs the bundled example, reopens the result, verifies the waveform,
cancels both export pickers and then saves the verification and full reports.
A second testbench generates a waveform without a verdict. Its result must
remain `invalid_output` and its export must use a separate directory under
the same parent. The test checks both checksum manifests and waveform files,
returns to the passing result and checks that all five run folders and the
first reports stayed unchanged.

The long run adds ten one-minute waits with Qt processing events and repeats
the navigation cycle after each wait. It checks that a busy close was refused
and retried after cleanup, and prints the Qt plugin, retained heartbeat
count, maximum heartbeat delay and export hash counts. Heartbeat delay
measures timer delivery.

The test drives Qt widgets and Qt folder dialogs programmatically. Native
desktop pickers, physical input and WSLg window switching still require
the hands-on procedure below.

#### Automated X11 input on a private display

Use this check to find cases where a direct Qt click works but a click
through the window manager fails. In the Linux development environment,
install the Qt XCB libraries, Icarus and the test dependencies above.
The display tools are `xvfb`, `xauth`, `dbus-daemon`, `x11-utils`, `xfwm4`
and `xdotool` on Ubuntu. Run from the checkout root.

```bash
bash tools/check_modal_x11.sh
# Optional extended run with ten one-minute waits
FIRMAVEX_MODAL_SOAK=1 timeout 850s bash tools/check_modal_x11.sh
```

The launcher starts a private Xvfb server, session bus and window manager.
It sets up the input test itself. Leave `FIRMAVEX_TEST_XVFB_DISPLAY` unset
in your own desktop session.

The first interruption uses a pointer click on **Cancel and clean up**.
Each cycle sends Alt+F4 to the active Verilog workspace, including once
during simulation. The main window must regain focus on its own and respond
to a navigation click. The test then minimizes and restores the main window,
clicks back to the welcome page and reopens Verilog with the workspace button.
The final cycle follows the missing-verdict export. A quick run checks eight
cycles and an extended run checks eighteen. A missing runtime, failed focus
check or lost click fails the test.

The Linux CI job runs the short check between demo upload and download.
It still requires the exact uploaded artifact and verifies the downloaded
files before installing them. The pointer and keyboard events here are
generated by XTEST. The folder dialogs still use Qt test controls.
Record operator results separately.

#### Interactive WSLg retest

Confirm no other FIRMAVEX instance is running. From the checkout in an
interactive Ubuntu WSLg terminal, activate the GUI environment first.
Use a disposable saved Verilog run with a listed VCD, outside acceptance storage.

```bash
out=$(mktemp -d "$HOME/firmavex-modal-retest-XXXXXX")
echo "$out"
mkdir "$out/wayland" "$out/xcb"
QT_QPA_PLATFORM=wayland FIRMAVEX_QT_DIAGNOSTICS_FILE="$out/wayland.jsonl" python3 -m firmavex.desktop.app
# After completing the Wayland procedure and exiting, repeat under XWayland.
QT_QPA_PLATFORM=xcb FIRMAVEX_QT_DIAGNOSTICS_FILE="$out/xcb.jsonl" python3 -m firmavex.desktop.app
```

Check `qt_platform` in the startup record or a recent heartbeat for each
session. Expect `wayland` or `wayland-egl` for Wayland and `xcb` for XWayland.
If it differs, record the mismatch and leave the requested path unverified.
When a modal widget is present, compare its heartbeat `minimized` flag with
what you see before and after restoring it.

1. For each launch record the display arrangement, scaling and UTC action
   times. Open Verilog from the main window. Close via the title-bar X and
   physically click two main navigation rows. Repeat three times.
2. Leave the session running for at least ten minutes with focus switches.
   Reopen Verilog, use **Open saved run…**, then **Verify folder…** on the
   same folder. Confirm the VCD hash match. Cancel each export picker once,
   then complete verification export followed by full report export to the
   platform's new output directory. Check verification.txt and REPORT.md.
3. Wait for idle, click X once, then click main navigation. Repeat through
   the setup wizard. Separately close during a long verification. Confirm
   cancellation and cleanup finish before reopening or admitting another job.
4. Check minimized-window recovery while idle. Start with the Verilog
   workspace in a normal window, minimize it and use the desktop switcher
   to restore it. Close the workspace and click two main navigation rows.
   Reopen Verilog in the same session. Confirm the workspace is visible,
   accepts a click and can be closed again. Repeat starting maximized.
   If the desktop offers a **Close** command on the minimized window's
   taskbar entry, repeat both cases closing it there before reopening.
   Record each starting state, close method, reopened state and navigation
   result separately. Mark unavailable controls as untested. A blocked main
   window while a modal workspace is open is expected. A workspace that
   stays inaccessible or a blocked owner after idle close needs investigation.
5. From Verilog, click **Runtime setup / repair…**, select ARM, advance
   to the runtime page and click **Check existing runtime**. If available,
   minimize the wizard during the check and restore it from the desktop
   switcher. Confirm that only one wizard is visible. Click **Cancel**
   while the check is still running. Once cleanup finishes, click two main
   navigation rows and reopen Verilog. Record whether each click worked.
   If the check finished before cancellation, mark cancellation untested.
   At the end of the session, repeat and request main-window closure during
   cancellation if the desktop permits it. Confirm that the application exits
   after cleanup without reopening setup. Record unavailable actions separately.
6. On failure record the exact UTC time, Alt+Tab inventory and physical click
   results. From a second terminal capture process state with
   `ps -eo pid,stat,comm`. Preserve both log generations before recovery.
   With the backend targeted try Alt+F4 once, record the time and retry
   navigation. After exit retain both generations again and checksum copies.
   Compare close delivery, backend_close, hide, unblocking and modal heartbeats.
   A busy refusal requires checking the later idle retry. Record any stopped
   process separately. Successful offscreen runs cannot qualify either path.
