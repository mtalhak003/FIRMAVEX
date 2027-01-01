# FIRMAVEX Desktop

Firmware testing and configured-failure discovery with reproducible inputs.

FIRMAVEX provides a **PySide6 desktop application**, an installable command-line
tool, and a supervised firmware execution worker. The desktop supports project
creation, compatible ELF import, configuration, tool checks, bounded testing,
progress and cancellation, saved results, reproduction, and report export.

This is a **beta-readiness development candidate**. Unsigned Windows installers,
Linux portable/Debian packages and unnotarized macOS DMGs are built in native CI.
See [first launch and runtime setup](docs/product/beta-setup.md) for qualification
status, download instructions and remaining blockers.
Start with the [documentation index](docs/README.md),
[development history](docs/product/development-progress.md), and
[readiness snapshot](docs/product/batch28-release-readiness.md). Historical batch
reports describe their tested revisions; they are not qualification of every
later commit. The history labels subsequent user-reported evidence separately.
For the complete development record through Batch 29, see the
[research and source register](docs/development/history-sources.md),
[troubleshooting lessons](docs/development/troubleshooting-history.md), and
[testing/CI history](docs/development/validation-history.md).
The execution profile is symbolized ARM Cortex-M3 ELF compatible with QEMU
`mps2-an385`, with typed uint32 inputs and explicit input-ready/completion functions.
Arbitrary vendor MCU firmware, raw BIN, hardware execution, and automatic
vulnerability judgments are unsupported. The guided strategy uses runtime
signatures, without an AI model. No discovery within a budget is not a safety
assessment.

The unified **Backends** workspace also provides bounded RISC-V RV32 symbol
observations and Icarus Verilog testbench simulation. These methods have different
contracts from ARM search; see the [capability guide](docs/product/unified-desktop.md).

## Install and launch

For a supervised Linux trial, [install without a Git checkout](docs/product/linux-beta-acceptance.md#install-without-a-checkout).
Use the single-file installer from the reviewed Product run and check both
digests before starting it. It creates a new private environment, installs
the compact Qt dependencies and tests desktop startup. The original demo
ZIP and [checkout-based trial](docs/product/linux-beta-acceptance.md#identify-the-package)
remain available. Both support offline installation with local wheels.

### Ubuntu host packages

On Ubuntu 24.04 x86-64 or WSLg, install these once for either trial or
source setup. Minimal installations also need fonts and Qt display libraries.

```bash
sudo apt update
sudo apt install python3-venv qemu-system-arm qemu-system-misc gdb-multiarch iverilog \
  libegl1 libgl1 libopengl0 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 \
  libxcb-keysyms1 libxcb-shape0 libwayland-cursor0 libdbus-1-3 libfontconfig1 \
  libfreetype6 fonts-dejavu-core
```

For a downloaded ZIP, return to the [Linux trial guide](docs/product/linux-beta-acceptance.md).
For a **source install** from a reviewed checkout, use Python 3.11 or 3.12
and a new environment directory. Choose a different name if this one exists.

```bash
python3 -m venv "$HOME/.venvs/firmavex-desktop"
source "$HOME/.venvs/firmavex-desktop/bin/activate"
python -m pip install '.[desktop]'
firmavex-desktop
```

On Debian 13 you can install `qemu-system-riscv` in place of
`qemu-system-misc` for RV32. Keep `gdb-multiarch`. The
[Linux runtime review](docs/product/linux-runtime-review.md) lists the
required tools and open redistribution checks.

Use a Linux graphical desktop or WSLg. Installation downloads require a network;
local testing is offline after the required tools and Python packages are installed.
The bundled ARM/RV32 firmware images require no ARM/RISC-V compiler. Verilog
simulation requires Icarus, which compiles the supported testbench.

[Run your first test](docs/product/first-test.md) walks through the three
examples and their expected results. Choose **Guide to your first test
(optional)** in setup for a short preview. Replay it from **Welcome**.

In first-launch setup, choose ARM, RV32 or Verilog. ARM checks its runtime before
preparing the built-in project. RV32/Verilog review opens their workspace without
requiring ARM tools or approving a runtime: check the selected runtime there,
prepare an example, acknowledge trust and run. Welcome-page shortcuts reopen
those workspaces. See the [Linux onboarding walkthrough and actual validation](docs/product/batch52-linux-onboarding.md)
for saved configurations, cancellation, reproduction, exports and limitations.
Examples are independent of the frozen research campaign. This source setup is
not clean-machine installer or interactive WSL qualification.

The existing `firmavex` CLI remains available. `firmavex desktop` launches the same
application. [Desktop usage and installation](docs/product/desktop.md) contains
exact commands, supported firmware requirements, evidence limits, and platform
status. [Batch 1 documentation](docs/product/batch1.md) remains the historical
engine reference.

## Platform boundaries

- **Linux:** bounded actual QEMU/GDB execution and offscreen desktop integration
  are tested. This does not qualify every Linux distribution or tool version.
- **WSL2:** requires WSLg for the interactive GUI; this cloud batch is not native
  WSL qualification.
- **Windows x86-64:** actual ARM adapter, supervised CLI, GUI and frozen-executable
  example workflows passed historical native CI for the exact qualified profile.
  ARM production admission remains pinned to QEMU 11.1.2 / GDB 18.1; candidate QEMU
  11.1.3 rejection/lifecycle passes do not approve it. The installer is unsigned.
- **macOS Apple Silicon:** desktop preview; current unified native execution is
  unsupported because its resource-admission requirement remains unqualified.
  Historical ARM-only source/app-bundle passes do not qualify the later unified
  contract. See the [memory-admission investigation](docs/product/macos-memory-admission.md).
  Intel macOS remains unqualified; the DMG is unnotarized.

These are development candidates, not a public beta. They do not yet include a
qualified one-click QEMU/GDB runtime distribution. See the [Batch 3 validation
record](docs/product/batch3-validation.md) for observed CI results and remaining
gates. The Batch 2 record remains historical.

## Research preservation

The desktop lives under `firmavex/desktop/` and reuses `firmavex/product/`.
The research engine retains its canonical `src.firmavex` imports. Frozen protocols,
benchmark predicates, ground truth, campaign archives, and original results are
not product defaults and remain unchanged.

Research-paper work is paused. Step 19 findings remain preliminary and
journal-derived: execution verification failed, with supplementary evidence
missing at zero-based position 7. They are not desktop-validation evidence.

Cross-platform distribution candidates and runtime-pack setup: [Batch 3](docs/product/batch3.md). Windows firmware execution is limited to the checksum-qualified native runtime profile.
