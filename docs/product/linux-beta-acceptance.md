# Beta 0.1 Linux trial

**Public release remains blocked.** This procedure is for a supervised trial
with trusted tools and bundled examples on x86-64 Linux. The Python package
version remains `0.3.0.dev2`. Beta 0.1 is a release target. Choose
the single-file installer below or use a reviewed checkout with the original
demo ZIP. Both require trusted
host tools. Native Windows and macOS qualification are separate.

## Install without a checkout

Use a graphical Ubuntu 24.04 x86-64 session or WSLg. Start with the
[Ubuntu host packages](../../README.md#ubuntu-host-packages). You need
Python 3.11 or 3.12 with venv. Keep your projects and reports outside the
trial environment.

1. On the trusted Product Actions run, wait for all required jobs to pass.
   Find **Linux trial installer (unsigned)** in the run summary. Record the
   full revision, artifact ID, download ZIP SHA-256 and FIRMAVEX-Setup.pyz
   SHA-256 separately. PR runs use the merge revision. This is an unsigned
   development build. Only run code from a revision you trust.
2. Download **firmavex-linux-setup-<revision>**. Keep the original ZIP.
   In the folder containing it, replace the three placeholders below with
   values from the run summary. This checks the ZIP before unpacking the
   single executable file into a fresh private folder and checks its digest
   before Python loads it. Stop on any failure.

```bash
revision='FULL_REVISION'
zip_sha='DOWNLOAD_ZIP_SHA256'
setup_sha='FIRMAVEX_SETUP_PYZ_SHA256'
(
  set -euo pipefail
  umask 077
  [[ "$revision" =~ ^[a-f0-9]{40}$ && "$zip_sha" =~ ^[a-f0-9]{64}$ && "$setup_sha" =~ ^[a-f0-9]{64}$ ]]
  archive="firmavex-linux-setup-$revision.zip"
  printf '%s  %s\n' "$zip_sha" "$archive" | sha256sum --check --strict
  folder=$(mktemp -d "$HOME/firmavex-setup.XXXXXXXX")
  python3 -IS -m zipfile -e "$archive" "$folder"
  cd "$folder"
  printf '%s  FIRMAVEX-Setup.pyz\n' "$setup_sha" | sha256sum --check --strict
  python3 -IS FIRMAVEX-Setup.pyz --info
  printf 'Verified installer folder: %s\n' "$folder"
)
```

3. Confirm the printed revision matches. Open a terminal in the printed
   **installer folder**. For connected installation, run the following
   without sudo. It downloads three pinned dependency wheels. The
   application wheel is already inside the verified installer.

```bash
python3 -IS FIRMAVEX-Setup.pyz --download-dependencies
```

   To stay offline, use `--wheelhouse "$WHEELHOUSE"` in place of
   `--download-dependencies`. Prepare that folder as described
   [below](#install-into-a-new-environment). No Git checkout is needed on
   the trial machine. Do not rely on the embedded checksums to authenticate
   code. The external digest check must happen before any invocation,
   including `--info`.

4. Keep the printed **private trial directory**. Run the printed
   `preflight --summary` command to check trusted runtime tools. It shows
   readiness for each example and suggested packages for blocked profiles.
   The program does not run sudo. After a repair, repeat the check.
5. Use the printed desktop command and follow [Run your first test](first-test.md).
   To check all six cases, set `trial` to the private trial directory and
   follow [Run the trusted examples](#run-the-trusted-examples). Use this
   same directory for [removal](#remove-the-trial-application). Keep the
   previous working environment until the replacement has passed.

## Identify the package

The remaining installation routes use a matching checkout and the separate
original demo ZIP. Skip them if you already installed from the single file.

Use a reviewed checkout and the **same revision** of a successful
[product workflow](../../.github/workflows/product.yml). Record the repository,
full commit, run ID, artifact ID and upload ZIP SHA-256 independently of the
download. A pull request run may test a merge revision. Confirm the actual
revision before comparing. Select `firmavex-offline-linux-demo-<commit>`.
A locally built replacement cannot establish the identity of a CI download.

From the reviewed checkout, set `DEMO_ZIP` to the absolute path of a stable
private copy outside the checkout and `ACTIONS_SHA256` to the independent
64-character lowercase digest. Run this check **before extracting anything**.

```bash
python3 -B -m tools.verify_linux_demo \
  --archive "$DEMO_ZIP" --archive-sha256 "$ACTIONS_SHA256"
```

Require exit 0 and `integrity_matched`. The read-only checker compares the
outer digest, the four flat member names, bounded ZIP structure, CRCs and the
exact three-line GNU checksum inventory. It expects a wheel and source archive
for this checkout's version plus README.md and SHA256SUMS. The
[existing ZIP limits](batch43-artifact-integrity.md) apply, including rejection
of ZIP64. An unsupported archive must stay blocked for review. The check does
not authenticate the publisher, inspect the contents of nested distributions,
or provide an atomic snapshot. Use only a trusted, stable directory without
concurrent writers.

## Install into a new environment

Install the [Ubuntu host packages](../../README.md#ubuntu-host-packages) first.
Use Linux x86-64 with CPython 3.11 or 3.12. Run the following from the
matching reviewed checkout as your ordinary user. Use the two values
verified above. The installer checks the ZIP again and uses only the wheel
from the checked bytes. It never runs code from the source archive.

**Connected setup** downloads three hash-locked binary dependencies
(pyelftools, PySide6 Essentials and Shiboken) and installs into a new
private directory. Use a trusted connection. For offline setup skip this
command and use the next one instead.

```bash
python3 -BS -m tools.install_linux_trial --archive "$DEMO_ZIP" \
  --archive-sha256 "$ACTIONS_SHA256" --download-dependencies
```

**Offline setup** uses a trusted local wheel directory. To prepare it on a
matching connected machine, follow the download command below with
`packaging/linux-essentials.lock` for the smaller set. The full wheelhouse
also works. Transfer the files privately and set `WHEELHOUSE` to the local
absolute directory.

```bash
python3 -BS -m tools.install_linux_trial --archive "$DEMO_ZIP" \
  --archive-sha256 "$ACTIONS_SHA256" --wheelhouse "$WHEELHOUSE"
```

Wait for the desktop smoke check to pass. On failure, keep the printed
directory, check the first error and review the host packages. A missing
`libfontconfig.so.1` needs `libfontconfig1`. Install `fonts-dejavu-core`
if no fonts are available. Use a fresh trial for a retry.

## Run the trusted examples

The installer prints an optional command that runs all six examples and
checks the saved files. Run it once from outside the checkout, after all
three readiness checks pass. Setup and preflight never start a guest.

If you need to type the commands yourself, set `trial` to the private trial
directory printed during installation. Stop on the first error.

```bash
"$trial/venv/bin/firmavex-demo" preflight --summary &&
  "$trial/venv/bin/firmavex-demo" run --summary --output "$trial/demo" &&
  "$trial/venv/bin/firmavex-demo" verify --summary "$trial/demo"
```

Wait for **All 6 examples matched** and the saved-file check to finish.
The ARM example deliberately trips a failure at `[2, 1]`. The RV32 trigger
and invalid Verilog output also test detection. These are expected results.
Open `demo/reports` to inspect the cases.

To check a saved demo again without running any target, use only the
last command. To run fresh examples, choose a new output folder for both
commands. An existing folder is never overwritten. Omit `--summary` for JSON.

Next, launch the printed desktop command from your graphical terminal and
follow [Run your first test](first-test.md). Keep the directory for the
[removal check](#remove-the-trial-application). Skip the alternative below
if you already installed the trial.

### Alternative manual installation with full Qt

The dependency lock is an exact subset of the build lock. It includes
pyelftools, PySide6, Essentials, Addons and Shiboken. On a connected machine
matching the destination platform and Python version, choose a fresh private
`WHEELHOUSE` and run the following from the reviewed checkout.

```bash
python3 -m pip download --only-binary=:all: --require-hashes \
  -r packaging/linux-desktop-requirements.lock --dest "$WHEELHOUSE"
```

Transfer the wheelhouse separately if needed. Do not distribute it without
the applicable component and license review. The ZIP contains no dependency
wheels or runtime tools. Once the earlier check passes, run the following in
Bash from the reviewed checkout on the trial machine. Use an absolute local
`WHEELHOUSE` path. Keep the printed directory for inspection even on failure.

```bash
(
  set -euo pipefail
  unset PYTHONPATH PYTHONHOME
  export PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1
  trial=$(mktemp -d "$HOME/firmavex-trial.XXXXXX")
  echo "$trial"
  python3 -B -m tools.verify_linux_demo --archive "$DEMO_ZIP" --archive-sha256 "$ACTIONS_SHA256"
  mkdir "$trial/package"
  python3 -B -m zipfile -e "$DEMO_ZIP" "$trial/package"
  (cd "$trial/package" && sha256sum --check --strict SHA256SUMS)
  python3 -m venv "$trial/venv"
  py="$trial/venv/bin/python"
  "$py" -m pip --isolated install --no-index --only-binary=:all: --require-hashes \
    --find-links "$WHEELHOUSE" -r packaging/linux-desktop-requirements.lock
  cd "$trial"
  "$py" -m pip --isolated install --no-index --no-deps --no-compile "$trial/package"/*.whl
  "$py" -m pip --isolated check
  "$py" -I -B -c 'import firmavex, pathlib, sys; assert pathlib.Path(firmavex.__file__).is_relative_to(sys.prefix); print(firmavex.__file__)'
  "$trial/venv/bin/firmavex-demo" preflight
  "$trial/venv/bin/firmavex-demo" run --output "$trial/demo"
  "$trial/venv/bin/firmavex-demo" verify "$trial/demo"
)
```

Compare all six results against the [trusted case table](batch55-linux-beta-acceptance.md#trusted-cases-and-retained-outcomes).
The missing-verdict HDL case must return `invalid_output`. Verification should
report six cases and no firmware dispatch. Preserve partial results on failure.
Never rerun into an existing destination. For rollback, retain the previous
environment, projects and archives independently. Switch back to its launcher
only for compatible data. Retire the new environment separately after saving
reports and reviewing the trial. No automatic migration or cleanup occurs.

## Desktop retest

Launch the new environment's `bin/firmavex-desktop` from outside the checkout
in an interactive Linux session. Follow the [GUI walkthrough](batch49-offline-linux-demo.md#gui-walkthrough)
and [single-instance WSLg procedure](desktop.md#interactive-wslg-retest) where
applicable. Keep one fresh diagnostic file per launch and preserve both
generations. Use disposable copies of trial data for any negative tests.

- Pick a saved Verilog run with a listed VCD. Without scrolling, click
  **Verify folder…** in the footer and cancel the picker. Press **Alt+V**
  with the workspace active and choose the saved run folder. Check the
  folder, per-file outcome and freshness. Scroll to the artifact table on
  a short screen. Export verification and full reports to new folders.
- **Close workspace** or Ctrl+W returns to the main window when idle. During
  work the footer keeps **Cancel and clean up** available. A title-bar close
  requests cancellation and defers closure until the controller is idle.
  Do not start another job or terminate the worker during cleanup.
- For a long verification, check the log in session order. Look for
  `started`, `cancel_requested` and `result` with outcome `cancelled`.
  A result of `verified` means completion won the race. A worker error or
  missing record cannot establish successful cancellation. For deferred
  closure, also check the initial busy refusal and later idle acceptance,
  parent navigation, explicit reopening and unchanged saved bytes.
- Record the platform, display and scaling, exact artifact, operator actions
  and UTC times. Review logs and reports for private paths before sharing.

## Remove the trial application

Close the desktop after all workers finish. Set `trial` to the exact private
trial directory printed during installation. Use this only for the disposable
virtual environment created above. Inspect the package location first. Keep
the original download, reports, evidence and any earlier installation.

```bash
"$trial/venv/bin/python" -m pip --isolated show firmavex-desktop
```

The location must be inside this trial's venv. If you skipped the six cases
and have no `demo` folder, back up your projects and settings, run only
`"$trial/venv/bin/python" -I -m pip --isolated uninstall firmavex-desktop`
and check the preserved files against your backup. With a completed demo,
record hashes of the demo before removal and confirm that its files remain unchanged. Run this once
in Bash, after saving a separate backup of your work.

```bash
(
  set -euo pipefail
  cd "$trial"
  py="$PWD/venv/bin/python"
  audit=$(mktemp -d "$PWD/removal-check.XXXXXX")
  find demo -type f -print0 | sort -z | xargs -0 sha256sum > "$audit/retained.sha256"
  test -s "$audit/retained.sha256"
  "$py" -m pip --isolated uninstall firmavex-desktop
  "$py" -I -B -c 'import importlib.util; assert importlib.util.find_spec("firmavex") is None'
  test -z "$(find "$PWD/venv/bin" -name 'firmavex*' -print -quit)"
  "$py" -m pip --isolated check
  sha256sum --check --strict --quiet "$audit/retained.sha256"
)
```

This removes the trial application and its launchers. Python, dependency
wheels, the virtual environment, external runtime tools, settings and user
data remain. Use a new environment for the next trial.

## Release decision

On 31 December 2026 the owner reported successful extended Wayland and
XCB testing, cancellation and recovery on `61b0a2c`. The original
[issue #19](https://github.com/mtalhak003/FIRMAVEX/issues/19) cause remains
unknown. See the [operator evidence and remaining checks](../../STATUS.md)
before applying results to a different revision. [Issue #18](https://github.com/mtalhak003/FIRMAVEX/issues/18)
still requires exact-artifact evidence and review. CI compares unpacked bytes
with its local build and reports the upload digest. This is distinct from an
independent check of the outer ZIP. Retain both records.

The [release policy](release-policy.md) and [component review](../../packaging/dependency-review.json)
still require a clean reviewed revision, applicable native and installation
evidence, redistribution and signing decisions and explicit approval. A
trusted wheel trial supplies no clean-OS installer or hostile-input assurance.
Separate research replication and frozen results are outside this decision.
