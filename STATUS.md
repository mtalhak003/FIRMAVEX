# FIRMAVEX Beta 0.1 status

**Public release blocked.** Product version `0.3.0.dev2`. The target is a
trusted-workload Linux desktop beta. [Roadmap](ROADMAP.md) ·
[PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23) ·
[Product CI](https://github.com/mtalhak003/FIRMAVEX/actions/workflows/product.yml) ·
[GUI issue #19](https://github.com/mtalhak003/FIRMAVEX/issues/19) ·
[Roadmap issue #21](https://github.com/mtalhak003/FIRMAVEX/issues/21).

## 2027-01-02 · Batch 64 · Check Linux package directories before and after use

On `fix/batch56-1-modal-window` the clean starting head
`6e4dfbd4a9be038b7379c35ebf987182d5759933` passed ten checks in
[Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/53253409401)
and [backend CI](https://github.com/mtalhak003/FIRMAVEX/actions/runs/53253409407).
Use PR #23 for the new head's CI, tested merge revision and artifacts.

A harmless extra file in a disposable copy's PySide6 Qt plugin folder
left the old inventory unchanged. The updated inventory rejected that
copy without executing it. The Product workflow now compares audits
before launch and after report export. Changes cover
`tools/linux_trial_inventory.py`, `.github/workflows/product.yml`,
`tests/product/test_{linux_trial_inventory,build_inputs}.py`, this status
and the [scope and reproduction guide](docs/product/linux-runtime-review.md#installed-wheel-inventory).

- On prepared Linux, nine new regression cases failed against the old
  check as expected. Final focused run passed 83 with zero failures,
  errors or skips. Whitespace check passed. Use
  `FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 QT_QPA_PLATFORM=offscreen PYTEST_QT_API=pyside6 python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/product/test_{linux_trial_inventory,build_inputs,verify_linux_demo}.py`.
- Fresh private install from the starting head's local setup SHA-256
  `33634fd9e2a5894e895110504ac9c299bf7c761c84cd6630a458d8c526cf32b7`
  with cached wheels. The updated check matched 2,720 files including
  279 ELF files and checked 213 package directories. Both inventory
  digests were `773566ab30a3b3684ba6051e8ed6634e04ae8d87cecb4c21e856dd7057e3c00a`.
  This is local evidence for that build only.
- Follow the Product job's installed preflight, X11 check, demo run,
  saved verification and report export/read commands. All three tools
  were ready, 10/10 Xvfb focus cycles returned, 6/6 cases matched,
  117 saved files verified and all six HTML/PDF pairs matched. Local
  readback ran with the build interpreter before removal. CI covers
  uninstall and post-removal readback.
- Next review the Qt and embedded libraries' notices and corresponding
  sources. Native Ubuntu acceptance and issue #19 remain open. No
  conclusion about the original freeze's cause or release approval.

## 2027-01-02 · Batch 64 · Audit the installed Linux trial

Follow [PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23) on
`fix/batch56-1-modal-window`. The Product job now audits the exact
downloaded setup before running the installed demo. It uploads a separate
Linux inventory with relative names, wheel and ELF hashes, declared
licenses and notice files. The [reproduction guide](docs/product/linux-runtime-review.md#installed-wheel-inventory)
explains coverage and limits. The trial installer remains a single file.

Using this audit on a fresh private install of local build
`9d4c13420919f4075143dfca91f1f7db2a222dd1` matched 2,717 payloads
and 279 ELF files across the application and three locked dependency
wheels. The rebuilt setup matched SHA-256
`7127cff3bbabc3fe8dc6869b7f854cfe494c53a5b0cadaa663cb7947c31ffc1b`.
Neither Qt dependency wheel had a separate notice file. The next build
includes the Qt trial information and GNU LGPLv3/GPLv3 texts in the
application wheel and sdist. These change the expected file count. Do
not reuse earlier digests or counts to qualify a new installer.

- The build helper, new inventory tool, workflow, packaging and associated
  tests and review changed. No pre-existing local edits were present.
- PySide6 offscreen on prepared Linux with both required-tool flags set
  to 1 passed 120 tests, zero failures, errors or skips. A subsequent
  17-test build input selection also passed after the digest annotation
  change. Whitespace review passed.
- Run `python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/product/test_{linux_trial_inventory,build_inputs,verify_linux_demo,packaging,component_inventory,release_bundle}.py`.
- Verify the current head's two CI runs, installer and inventory before
  acceptance. Complete per-component notice and source review, including
  Qt and embedded libraries. PyPI metadata alone cannot clear these
  dependencies. Physical Ubuntu acceptance and #19 remain open. No
  publication, merge or redistribution approval is implied.

## 2027-01-02 · Batch 64 · Verify the upstream Construct license

The initial checkout was clean. Head `e4b9947f037e019c646f446e20e923caa59602b0`
passed all ten checks in [Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/53188276027)
and [backend CI](https://github.com/mtalhak003/FIRMAVEX/actions/runs/53188276024).
Use PR #23 for subsequent heads. The earlier installer is a separate build.

The signed Debian unstable Sources index authenticated the original
upstream pyelftools 0.33 tarball retained by Debian. All ten Construct
modules were byte-identical to the locked PyPI wheel. The application
now carries the upstream MIT notice verbatim. The [review](docs/product/linux-runtime-review.md)
records source, wheel, notice and manifest digests. The release approval
flag remains false. This resolves only the Construct notice for 0.33.

The notice, LF handling, third-party notice index, dependency review,
Linux review and packaging regression changed. An initial pytest
selection named a nonexistent release approval module and collected no
tests. The corrected command exercised the release assessment through
`test_component_inventory.py`.
`python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/product/test_packaging.py tests/product/test_component_inventory.py`
passed 23 with no skips or failures. Whitespace checks passed.
Next, account for native files and notices in the actual compact Linux
installation. Keep physical GUI acceptance and distribution review open.

## 2027-01-01 · Batch 58 · Verify a Linux download without copying hashes

**Last tested application.** PR #23 head
`92dd768843441f26d1a094b765f14c68c26fbd28` passed ten checks
([Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/53173255661),
[backends](https://github.com/mtalhak003/FIRMAVEX/actions/runs/53173255672)).
Its merge revision `209638722eb94e7424891772fa0ebca566fde988`
has the same tree. [Ubuntu job 164659991155](https://github.com/mtalhak003/FIRMAVEX/actions/runs/53173255661/job/164659991155)
passed the downloaded install, desktop, examples, reports and removal.
Installer artifact `18414803945` had ZIP SHA-256
`b4b07ca78075c1d96a781ca7f8c56ea52b884ad659ab0f87f038d5af73301c1b`.
Use that run's own summary for the independent executable digest.

- The separate local build at that head had setup SHA-256
  `c35c7a6a1714072e6903c217a65bec5780ebca1367adbac1d8985bc6caaa60be`
  and wheel SHA-256 `922f82049e4bff95c105a1d6cc89d5b8488bef3775ad0dbf76a9384027e974d3`.
  In an offline Ubuntu 24.04.5 container a new unprivileged trial passed
  all three readiness checks, ten installed desktop X11 cycles and six
  expected outcomes. Verification checked 117 saved files. After backup
  and trial app removal, imports and launchers were absent, pip check
  passed, 130 paths and hashes matched, and an independent reader matched
  all twelve HTML/PDF summaries. The sorted file manifest had SHA-256
  `90c1cd0486c52e59f8a25241ce9c5104bf0e95729421c997e9498d651134be06`.
- Nested Weston 14.0.2 with Pixman on a private Xvfb, Qt Wayland at
  1600×1100 and scale 1 passed both footer sizes and Alt+V. With
  `FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 PYTEST_QT_API=pyside6 QT_QPA_PLATFORM=wayland FIRMAVEX_MODAL_SOAK=1`,
  `python -B -m pytest -q --tb=short -s -p no:cacheprovider tests/desktop/test_modal_icarus.py::test_real_desktop_icarus_verify_export_close_and_reopen`
  passed in 614.36 s. Recorded 18 cycles, 613 retained heartbeats,
  17.671 ms maximum delay and 30 matching export hashes. Missing drag
  cursor and shell artwork warnings did not affect these checks.
  This scripted evidence does not establish a physical WSLg fix.

**New handoff.** Updated the Product workflow, Linux guide, summary
generator and build-input and Linux demo verification tests. The trusted
job summary now supplies the exact download check, with both digests
also recorded in a check annotation. The block never launches the
installer. It verifies the original ZIP before parsing and the sole
installer before writing it. On Linux, 57 passed with no failures,
errors or skips using `python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/product/test_build_inputs.py tests/product/test_verify_linux_demo.py`.
A local ZIP fixture using the actual local setup above passed the
generated Bash block, byte comparison and subsequent revision check.
Whitespace checks passed. No unrelated local edits were present.

Check the new head and both CI runs before using its own summary and
[guide](docs/product/linux-beta-acceptance.md#install-without-a-checkout).
Never mix digests across runs. Physical Ubuntu and WSLg checks, #19 and
distribution clearance remain open. No release is authorized.

## 2027-01-01 · Batches 58–60 · Check the downloaded install end to end

The stationary footer fix `fb7493714780a4dc1f186ca89400553609d691ca`
passed all ten checks ([Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/53170449727),
[backends](https://github.com/mtalhak003/FIRMAVEX/actions/runs/53170449746)).
The test merge `c329da7130524195ce0618caca49dc05c27317c2` has the same
tree. Prior installer artifact `18414019773` had ZIP SHA-256
`5ea74fcabe5ddeb19e05b1f167ba463aa1e33c2cf0c1aade9d40ed3a85f33b21`.
Metadata was readable. The cloud ZIP request returned HTTP 403. Those
results do not qualify a newer installer.

The installer now prints an optional quoted command for the six examples
and a separate read-only check. The [guide](docs/product/linux-beta-acceptance.md#run-the-trusted-examples)
explains the intentional outcomes. CLI summaries show progress and next
steps on failure. JSON stays the default. Setup never runs a guest.
The Product job now also uses its downloaded setup's own installation to
execute the six cases, verify the archive, export reports, compare every
saved path and digest after removing the app, and reread HTML/PDF in
a separate Qt environment. Check this head's runs for actual CI results.

The checkout started clean. Updated the Linux installer, offline demo,
guide, Product workflow and corresponding tests. Whitespace checks passed.
On prepared Linux with both required-tool flags set to 1, PySide6 and
offscreen Qt, both selections passed with zero skips, failures or errors.

```bash
python -B -m pytest -q --tb=short -p no:cacheprovider tests/product/test_{offline_demo,verify_linux_demo}.py  # 83
python -B -m pytest -q --tb=short -p no:cacheprovider tests/product/test_{build_inputs,packaging,offline_demo_integration}.py  # 38
```

Resume at PR #23. Obtain the new installer identity and both digests from
its green Product run. A physical Ubuntu trial, the WSLg follow-up for #19
and redistribution review remain open. Hourly automation is still paused.

## 2027-01-01 · Batch 56.2 · Keep workspace buttons stationary

[PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23) had 9/10 checks
passing at `447d6e4e58c6d9807016e70f9cee6c0705caa1dc`.
[Ubuntu job 164577469574](https://github.com/mtalhak003/FIRMAVEX/actions/runs/53147024365/job/164577469574)
timed out waiting for Verify folder to receive the pointer. Reproduced
on Ubuntu 24.04.5 with Python 3.12.3, PySide6 Essentials 6.11.1,
Icarus 12.0, Xvfb 1600×1100 and Xfwm 4.18 in a network-isolated container.

After opening the saved run, the pointer reached (1257, 1078) while the
button center moved to (1257, 1064). Qt identified the status bar under
the pointer. The window frame stayed fixed. A wrapping status message
changed the height of the shared row. The new size regressions failed
at both 1100×760 and 760×580 before the fix. Feedback now wraps above the
button row. In the instrumented retest both pointer and button center
were at (1257, 1081) and Qt reported a hovered push button.

- With `FIRMAVEX_REQUIRE_RUNTIME=1`, `FIRMAVEX_REQUIRE_BACKENDS=1`,
  `PYTEST_QT_API=pyside6` and `QT_QPA_PLATFORM=offscreen`,
  `python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/desktop/test_{batch29_universal,universal,verification_close,modal_restore,modal_icarus}.py`
  passed 143 with no failures, errors or skips.
- `bash tools/check_modal_x11.sh` passed all four Ubuntu X11 cases,
  including eight navigation cycles and both 15-file hash checks.
  A separate instrumented X11 selection passed the same Icarus case
  and the two new geometry cases. The original click test is unchanged.

The initial checkout was clean. Changes cover `firmavex/desktop/universal.py`,
`tests/desktop/test_batch29_universal.py` and this handoff. Check the
latest PR head's Product and backend runs before using any installer.
Keep #19 open. This X11 miss does not establish the original WSLg freeze
cause. Physical desktop acceptance on the exact build is still pending.
Scheduled work remains paused.

## 2027-01-01 · PR #23 · Verify folder X11 follow-up

On `525b93e620c52ae077be6c65b1266dc2778c17d6`, 9/10 checks passed.
[Ubuntu job 164572606350](https://github.com/mtalhak003/FIRMAVEX/actions/runs/53145487537/job/164572606350)
reported an eight-second wait for Verify folder's clicked signal after
opening a saved Icarus run. The other three X11 cases passed. That failure
preceded the installed check. The annotation does not establish why the
click was missed. The test now requires Qt to see pointer entry at the
target and an XTEST press before releasing the button. No retry,
forced activation or programmatic click was added. The original clicked
timeout, modal checks and result assertions remain. All four isolated
X11 cases passed locally with both sets of 15 export hashes. Check the
new head's CI before using an installer. The app build is unchanged.

## 2027-01-01 · Batch 58 · Offline Ubuntu install, GUI and removal

Resume on the development branch of PR #23. The app revision tested
locally was `faa763dfa2b827830504bd27fa49804e6eb73970`, including the
owner restoration fix and both parser notices. The subsequent check in
the Product workflow exercises the actual downloaded installer before
removal. Recheck the current PR head and its matching runs on GitHub.
Earlier Product run 53128577012 and backend run 53128576907 passed for
`796b0e9` only. Downloading its setup artifact ZIP here returned HTTP 403.
This trial therefore used a local wheel and installer, built as described
in the offline handoff below. No GitHub upload identity is inferred.

| Local item | SHA-256 |
| --- | --- |
| Application wheel | `09efdd460c8d2a007f73fa464ae820027fccd5755920c73a251fac08932953f2` |
| FIRMAVEX-Setup.pyz | `da805485ad53544a45399c3ee302214946a9eae035bd97688e7477f75fab39a9` |
| Sorted 130-file manifest before and after uninstall | `b6a88606484e63a741de6f0aee5c886d159fd7629c5d596e9473b37499e7d779` |

A fresh container used an exported Ubuntu 24.04.5 root filesystem from
the previous minimal trial (base image ID
`sha256:6226d003cc97b3276d3822186efd8a17356b0c186e7210dd1fd8fc71d2ec1969`).
A separate RAM-backed /usr from that same export and temporary trial
storage avoided duplicating the full system on the small VFS disk.
Python was absent before provisioning. Ubuntu supplied Python 3.12.3,
QEMU 8.2.2, GDB Multiarch 15.1, Icarus 12.0, Qt host libraries, Xvfb
and Xfwm 4.18.0. The container network was disconnected before setup.
An ordinary Ubuntu user had a new HOME, the read-only local installer,
three locked wheels and test helpers. No developer checkout or venv
was mounted. This is automated container evidence only.

- Setup, dependency checks, offscreen startup, three readiness checks,
  all six expected demo outcomes and verification of 117 files passed.
  The venv occupied 253,508,944 bytes. Both parser notices were installed.
- A local integrity check resolved each distribution file inside the
  trial venv and compared sizes and SHA-256 with installed RECORD entries.
  All 2,758 hashed files matched across the app (162), pyelftools (60),
  Essentials (2,477) and Shiboken (59). The 101 unhashed entries were
  bytecode or RECORD files. This checks consistency only.
- Ten XCB open/close cycles returned focus to the same desktop. On the
  first cycle the owner was confirmed Iconic while the workspace was
  active. Ctrl+W restored the owner without forced activation. Ctrl+Q
  exited cleanly. From a private directory outside the checkout, repeat
  with the trusted installed launcher and the script from this PR.

  ```bash
  timeout 60s bash "$checkout/tools/check_modal_x11.sh" --installed "$bin/firmavex-desktop"
  ```

- 17 build-input tests and all four source X11 tests passed with the
  updated harness. The installed check also passed on the local build.
- A separate full Qt reader matched all six HTML and six PDF summaries.
  After verifying a backup, only the new trial app was uninstalled.
  Import and launchers were absent, pip check passed, all 130 paths and
  hashes matched and the independent reader passed again.

**Still open.** Clean native graphical Ubuntu acceptance with the exact
CI download, physical Wayland and XCB follow-up for #19, and the remaining
security, licensing and signing gates precede RC approval. Keep prior WSLg
evidence scoped to its recorded revisions. Scheduled work remains paused
at the owner's request. No merge or release.

## 2027-01-01 · Batch 64 · Construct attribution and packaging

Following GUI fix `69e4c51e9e2b43d7b15e6c06e9872a60bc2e6340`, the locked
pyelftools 0.33 wheel was compared to Debian 0.33-1. All ten Construct
modules matched by path and bytes. The [review](docs/product/linux-runtime-review.md)
records exact digests and how to repeat the comparison. The wheel and
sdist now include both notices. 37 packaging and Linux verification
tests passed. Upstream notice confirmation, Qt and native component
review and redistribution clearance remain outstanding.

## 2027-01-01 · Batch 56.2 · Recover the minimized desktop

The original checkout is synced through `796b0e9`. All 12 pending files
matched the remote version byte for byte. Moving two hash-checked pip
cache entries to temporary RAM freed 213 MiB on the overlay. Installed
tools and user data were left in place. Keep large builds off that disk.

On isolated Xvfb/Xfwm the backend and a plain Qt modal both stayed
visible on a direct minimize request. Minimizing the **owner** instead
left the modal active. Before this fix, Ctrl+W closed the workspace
and the desktop remained minimized and unexposed for the full five
second test timeout. The active modal now restores a minimized owner on
accepted close, preserving maximization. An inactive or minimized child
and a shutting-down owner must leave it alone.

- 94 passed offscreen across `test_modal_restore`, `test_modal_icarus`,
  `test_modal_history`, `test_verification_close` and `test_window`.
- 4 passed with `bash tools/check_modal_x11.sh`, including XTEST owner
  minimize, active workspace close, navigation click and reuse of the
  same workspace. Both 15-file export hash checks passed.
- This reproduces a distinct X11 behavior. The original WSLg input
  loss remains unexplained. Keep #19 and native acceptance open.

## 2027-01-01 · Offline installed trial and handoff

Resume from [PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23)
on `fix/batch56-1-modal-window`. The original cloud checkout started clean.
Docker exhausted the overlay space while creating a fresh Ubuntu container.
No previous containers, user data or evidence were removed to make room.
Work continued in a separate RAM-backed checkout at the same verified
baseline. The original checkout may retain earlier edits. Use a fresh
checkout from GitHub if storage is still full. Preserve and compare local
differences before continuing. No private trial files are required.
The owner paused scheduled work. This was a manually requested run.

### Tested revision and results

The installer change is `3c5085eca470a003d21434ce372ab6fa6568062f`.
Application, installer and test sources for the installed trial are
`9c3e6c274d725821dcd23b627662ab894574806e`. The installer was 401,789 bytes.
Local build identities are separate from GitHub upload identities.

- Installer SHA-256 `a09265d8c7b0eb8c67ab2607bd39b12efd6d48d5c6d2741ff24cbbffa393685e`
- Application wheel SHA-256 `fdccf0e2eed1456c1d417ea7573860b80b524fbdc8432a8c5e663420982e868c`

An unprivileged Debian 13 trial used Bubblewrap with separate mount, PID
and network namespaces. Only loopback was available. Neither checkout nor
developer venv was visible. CPython 3.12.14, trusted host libraries, external
runtime tools and three hash-locked local wheels were provided. A fresh
graphical Ubuntu install still needs acceptance.

- Offscreen startup, three readiness checks and all six trusted cases passed.
  Verification checked 117 files with no firmware dispatch. The test venv
  occupied 250,561,033 bytes.
- All 12 summaries matched outcome, profile, mode and input hash in the
  separate reader. Poppler also recovered all six PDF outcomes. The demo
  inventory was unchanged by export.
- After backup, only the trial app was uninstalled. No app import or
  launcher remained. Dependency checks passed and all 118 demo files
  plus 12 summaries matched by path and SHA-256. The independent report
  reader passed again.
- Installed XCB startup, setup dismissal, ten Alt+B / Return / Ctrl+W
  workspace cycles with main-window focus recovery and Ctrl+Q exit passed
  on Xvfb/Xfwm at 1600×1100. An additional exploratory X11 probe did
  **not** confirm minimized-modal recovery. The initial check ended early.
  A diagnostic run lost its display at startup. A subsequent check could
  not observe ICCCM Iconic state within five seconds of requesting
  minimization on the backend window. No cause was established. Keep
  #19 open. These automated checks are separate from physical acceptance.

### Reproduction

Use the scoped Product workflow build inputs at the tested revision and
the [Linux guide](docs/product/linux-beta-acceptance.md) for the wheelhouse.
With a fresh distribution directory, build via
`python -IB -m build --no-isolation --wheel --sdist --outdir "$dist" "$source"`
and `python -BS -m tools.build_linux_setup --revision "$(git rev-parse HEAD)" --wheel "$dist"/*.whl --output "$out/FIRMAVEX-Setup.pyz"`.
Provide this trusted locally built installer and
`tools/check_linux_trial_reports.py` in /input and the dependencies in
/wheels, both read-only. In a new private directory and HOME, with the
required-tool flags below, run

```bash
python3 -IS /input/FIRMAVEX-Setup.pyz --info
python3 -IS /input/FIRMAVEX-Setup.pyz --wheelhouse /wheels
bin=("$HOME"/firmavex-trial-*/venv/bin)
test "${#bin[@]}" = 1
"$bin/firmavex-demo" preflight --summary
"$bin/firmavex-demo" run --output "$PWD/received"
"$bin/firmavex-demo" verify "$PWD/received"
"$bin/python" -IB /input/check_linux_trial_reports.py export
find received summaries -type f -print0 | sort -z | xargs -0 sha256sum > full-before.sha256
```

Use `python -IB /input/check_linux_trial_reports.py read` in a separate
full Qt environment. After backup follow the guide's removal procedure
for this venv. Compare the recomputed file list and hashes with
`full-before.sha256`. Confirm both CI conclusions at the PR head, and
record the current installer ID and digest before physical acceptance.
No build has been approved for redistribution.

## 2027-01-01 · Batch 61 · ARM sharing and desktop checks

The main **Results & reproduction** page can now save local HTML or PDF
summaries for completed ARM observations, searches and replays. A summary
includes the outcome, measurement, accounting, timestamp and firmware hash.
Paths, logs, input values and source stay out. An incomplete inspection,
inconsistent counts or a changed selection during the picker blocks export.
The existing detailed evidence export remains separate. See the
[first-test guide](docs/product/first-test.md#review-repeat-and-export).
The installed report check now covers all six cases in both formats.

On the prepared Debian host, using the same flags as the installation
entry, both overlapping selections passed with no failures, errors or
skips. The broader selection includes the installed desktop workflow with
seven required nested tests. The XCB selection used the available xdotool
and libxdo3 packages with Xvfb, Xfwm and XTEST. It passed all three tests,
eight navigation cycles and 30 export hashes. These are automated checks.
They do not close issue #19 or replace operator acceptance.

```bash
python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/desktop/test_share_report.py tests/desktop/test_batch47_real_observation.py tests/desktop/test_batch47_workflow.py tests/desktop/test_window.py  # 156 passed
python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/product/test_verify_linux_demo.py tests/product/test_build_inputs.py tests/product/test_ci_apt.py tests/product/test_offline_demo.py tests/product/test_offline_demo_integration.py tests/product/test_packaging.py tests/product/test_installed_desktop.py tests/desktop/test_share_report.py tests/desktop/test_batch47_real_observation.py tests/desktop/test_batch47_workflow.py tests/desktop/test_window.py tests/desktop/test_batch48_export_context.py tests/desktop/test_first_test.py tests/desktop/test_setup_wizard.py  # 353 passed
bash tools/check_modal_x11.sh  # 3 passed
```

## 2027-01-01 · Batches 58–60 · Linux setup without Git

[PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23) started at
`d14f90e42d5e32f3bbe06a29138736a54bf4f924`. All ten checks passed in
[Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52982463268)
and [backend CI](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52982463185).
The matching merge was `1c39588bff6d4f0cabe9c4f9dcc1e2a31e743283`.
The original demo ZIP, artifact `18336129128`, has Actions digest
`74241937a472b6d2f93db28b47ce5ca3f455dc01386fd36a0c481bdcff9a01fc`.
Metadata was accessible. The binary request returned HTTP 403. The PR
rollup and run API supplied check results when `gh pr checks` returned 403.

A separate [single-file installer](docs/product/linux-beta-acceptance.md#install-without-a-checkout)
uses the same application wheel as the four-file demo. The Product job
publishes its own installer artifact with independent ZIP and executable
digests, compares downloaded bytes, and tests an offline install from a
new user directory. Keep both digest checks before running any downloaded
installer. An embedded pin cannot authenticate its own bootstrap code.
Ubuntu users can now request `firmavex-demo preflight --summary` for
per-profile guidance. Default JSON output and runtime admission stay intact.
Neither installation nor a readiness check starts a guest.

Prepared Debian 13, Python 3.12.14. These focused selections passed with
no failures, errors or skips. Flags throughout this entry and the next
are `FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 PYTEST_QT_API=pyside6 QT_QPA_PLATFORM=offscreen`
unless a display test selects XCB.

```bash
python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/product/test_verify_linux_demo.py tests/product/test_offline_demo.py  # 76 passed
python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/product/test_build_inputs.py tests/product/test_ci_apt.py  # 42 passed
```

## 2026-12-31 · Installation, transfer and release review

**Batches 58–59.** A fresh Ubuntu 24.04.5 x86-64 container
(`ubuntu@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09`)
used the [host packages](README.md#ubuntu-host-packages) without recommends.
After repairing the missing dependencies described below, only loopback
remained. An ordinary user ran the [offline trial](docs/product/linux-beta-acceptance.md)
with Python 3.12.3, QEMU 8.2.2, GDB Multiarch 15.1 and Icarus 12.0.
Three isolated installations passed dependency checks, offscreen startup,
preflight, all six expected cases and read-only verification of 117 files each.

- Full Qt and compact Qt used the same earlier GitHub download, artifact
  `18227853045`, merge `b2c66686ce25d0b1ae75b8206cbd8b3264f470aa`,
  ZIP SHA-256 `3ab1b6863e93f53533254b9a117a67f4397ba54e974021288ff97aff06420042`.
  Both the external pin and internal manifest matched. This compatibility
  comparison used the newer trial helper with the older payload.
- The third used the compact helper and a local build of
  `e76e326dc699b8ddbe6761bdd3a6fd16f892da09`, wheel SHA-256
  `8ef16fb4fd20801a958c1f5bb85fa3ae60b8e67e1388e3fc76b32451f5ba26e2`.
  Local fixture ZIP `4dcf88920777b47f858fe05191f07b16c8e1771235bf5f7bd7449a6da374aa36`.
  Built with `python -m build --no-isolation --wheel --sdist` from scoped
  committed inputs and the Product workflow checksum order. The local hash
  establishes no GitHub provenance. Download of artifact 18280940475 returned
  HTTP 403 here. No original ZIP check of that revision is claimed.
- Backed up the generated files, removed only the trial application with
  `python -I -m pip --isolated uninstall -y firmavex-desktop` in each private
  venv and confirmed no import or launchers remained. Dependency checks passed.
  Pre/post SHA-256 inventories matched exactly for all 118 files per demo and
  24 additional project and report files. The prepared host stayed untouched.

**60–62.** Installed offscreen desktop regressions ran all seven nested
workflows on Debian. For the Ubuntu local build, all four RV32 and HDL cases
exported HTML and PDF with Essentials only. Debian Poppler `pdftotext` and
HTML checks matched outcome, target and measurement in 8/8 files without the
tested path or stream markers. A separate Debian compact install exported
the transferred results and Qt PDF in the full environment read them back,
including input digests. CI now checks both environments on its existing job.

A copied Ubuntu demo verified on Debian with six cases, 117 files and no
dispatch. Following the [ARM transfer procedure](docs/product/portable-project.md)
through the project API, version 1 configuration with budget 12 went from
Ubuntu to Debian and back. Each recipient used a local image, imported and
reopened the project with subprocess creation blocked. Both hashes matched.
This was a container and its host, not two physical machines.

**63–66.** [Size, timing and component review](docs/product/linux-runtime-review.md#compact-linux-trial)
shows a 63% smaller test environment, with slower median smoke completion.
The upstream Construct notice, Qt obligations and distribution review remain
open. No candidate designated. Keep the previous launcher and original data
for rollback. Before approval identify one exact CI artifact and independent
digest, complete physical and clean-desktop checks on that build, and record
remaining limitations and signing decision. No release or merge authorized.

Additional Debian selections with the same flags below passed with no
failures, errors or skips. The last selection repeats the CI contract checks
after adding the two-environment report check. Whitespace review passed.

```bash
python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/product/test_installed_desktop.py tests/product/test_release.py tests/product/test_release_attestation.py tests/product/test_release_bundle.py  # 62 passed
python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/product/test_build_inputs.py  # 16 passed
```

**Resume** at [PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23).
Check both workflows against the pushed head, then obtain its original ZIP
and independently recorded digest for installed desktop acceptance. Keep
the earlier operator results scoped to the revision below.

## 2026-12-31 · Batches 58–60 · Smaller Ubuntu installation

The [Linux trial](docs/product/linux-beta-acceptance.md) now accepts a
trusted wheel directory or explicit online dependency download. It checks
the independent SHA-256 and inventory before creating a new private venv,
installs from the same verified bytes, checks dependencies and starts Qt
offscreen. No automatic guest execution or system runtime installation.
The full Qt path remains available. Product CI also exercises the compact
path with a local fixture made from its compared download and checks a
copied demo after removal. The fixture cannot establish the outer ZIP pin.

The minimal Ubuntu image had no fonts and the first smoke test stopped at
missing `libfontconfig.so.1`. Updated host and Debian dependencies cover the
observed Qt, display and font requirements. The setup guide names the Ubuntu
runtime packages and separate readiness checks. The Verilog tutorial shows
the footer shortcut. A missing Linux library now gets a repair hint.

On the prepared Debian 13 host, Python 3.12.14 with
`FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 QT_QPA_PLATFORM=offscreen PYTEST_QT_API=pyside6`,
the following overlapping selections passed with 0 failures, errors or
skips in each. The second includes the additional package and CI tests.

```bash
python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/product/test_verify_linux_demo.py tests/product/test_build_inputs.py tests/desktop/test_app.py tests/desktop/test_setup_wizard.py tests/desktop/test_first_test.py tests/desktop/test_share_report.py tests/desktop/test_portable_project.py tests/product/test_offline_demo_integration.py  # 124 passed
python -B -m pytest -q --tb=short -ra -p no:cacheprovider tests/product/test_build_inputs.py tests/product/test_packaging.py  # 23 passed
python -B -m pip check
python -B -m tools.check_build_inputs --lock packaging/linux-essentials.lock
python -B -m tools.check_build_inputs --lock packaging/linux-desktop-requirements.lock
```

## 2026-12-31 · Batches 56.2–57 · Owner's WSLg acceptance

**User-provided evidence** for `61b0a2c6af515687a297620e44f5408002bca599`.
The owner reported the following results from manual WSLg testing on
31 December 2026. This summary records the owner's review of the newer
trial separately from the two older logs analyzed below.

- Extended stability passed under both Wayland and XCB. The owner reviewed
  5,678 diagnostic records and confirmed recovery in all 11 recorded modal
  blocking cycles.
- Verilog simulation and reproduction passed. HTML and PDF exports passed.
  Independent export verification passed 15/15.
- The owner confirmed active verification cancellation, correct deferred
  window closure and a successful simulation after cancellation.
  Recovery run ID `501da08b5c7c44b082c2cc8d4e0b1b08`.

**56.2** — The reported stability and recovery retest passed. The original
intermittent freeze's root cause remains unknown. Keep issue #19 available
for recurrences. No further repeat of the same successful steps is needed
to record this result.

**57** — Physical WSLg evidence now covers the two display modes and the
reported Verilog workflow. The summary did not specify monitor layout,
scaling, session times, exact downloaded ZIP or the installed ARM and RV32
walkthrough results on this revision. Those details remain outstanding.
Earlier ARM results belong to the earlier build. Neither trial establishes
native Windows qualification or clean-machine installation.

GitHub independently shows ten successful checks for the PR head in
[Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52844884179)
and [backend CI](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52844884180).
[Artifact 18280940475](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52844884179/artifacts/18280940475)
is for CI merge `665b2f9df9a32e528c8e77a4546556876c545f4b` with ZIP SHA-256
`d03668bb330e86752a8d2e6439d96535d7652e17f7f1de400a79c42c96f69a4d`.
This identifies the CI upload independently of the owner's report.

## 2026-12-30 · Batch 56.2 · Reach Verify folder after simulation

**Partial physical trial, issue #19 open.** The owner ran the WSLg launcher
for [artifact 18251408746](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52776840684/artifacts/18251408746)
on Ubuntu 24.04, Python 3.12.3. PR head
`952303d6989ea62c19b8e2cf7013d4febb233e6b` passed all ten
[Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52776840684)
and [backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52776840766)
checks. CI merge `f8cc94c61afa994f669264d0b2b5b93c56579591` had the same
tree. ZIP SHA-256 `3c1f22243d8c6910a38a7c279b1e96b0e989bd1840336d1ca89c2ca21546b42a`.

On Wayland, the owner reported successful navigation after three Verilog
closes. The ARM example observed the configured failure for `2, 1` and no
failure for `2, 0`. Replay matched 3/3 and the UI reported export complete.
The Icarus counter passed with cleanup verified. The owner then reported
that title-bar controls worked while in-window actions appeared stuck.

The two private log generations contained 1,979 records in one session.
From 21:21:40 through 21:26:38 UTC, 294 heartbeats showed zero pending
progress updates, with a maximum reported Qt timer delay of 5.09 ms.
Qt recorded 65 window-level mouse presses and 65 releases in that
interval. No press reached a push button. No verification start
was recorded. The logs omit pointer coordinates, and loss of activation
when switching apps cannot establish the cause. This rules out a continuous
event-loop stall during that interval. It does not establish why clicks
missed their intended controls.

**Reproduced separately.** At 1100×760 and 760×580 the Verify folder
button remained clipped even after scrolling the outer workspace to its
end. The saved-history pane required independent scrolling. The existing
button now stays in the footer with Alt+V. Selection, input consent, busy
guards and worker dispatch are unchanged. The X11 scenario now clicks
the actual button through XTEST before checking the waveform and exports.

- Baseline offscreen failed both new visibility cases and the new shortcut
  case. Updated offscreen passed 146 cases in `test_batch29_universal.py`,
  `test_universal.py`, `test_verification_close.py`, `test_modal_restore.py`
  and `test_modal_history.py`.
- Headless Weston lacked keyboard focus. Nested Weston with an X11 input
  seat exposed a test timing issue. Waiting for native surface activation
  and edit focus before sending Alt+V gave 33 passes in
  `test_batch29_universal.py`, `test_modal_icarus.py` and `test_verification_close.py`.
- `bash tools/check_modal_x11.sh` passed all three cases. Each display's
  real Icarus scenario completed eight recovery cycles and checked 30
  export hashes. No final skips. The automated checks used required real
  backends and PySide6. No private logs or process lists are committed.

**Next** — Check CI for the new PR head. On its own build repeat the
[footer and window checks](docs/product/linux-beta-acceptance.md#desktop-retest)
on WSLg Wayland and XCB, recording display scaling, focus, verification,
cancellation and exports. Keep the pre-change trial distinct. Physical
confirmation and the cause of the broader input problem remain open.

## 2026-12-30 · Batch 56.2 · Restore maximized setup on X11

**One X11 failure found and fixed locally. Physical acceptance remains open.**
The supplied [Linux ZIP](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52718278123/artifacts/18227853045)
predates this fix. Its PR head `f2da91fc9cb059fc29b693528b93891c87c8f37d`
passed all ten [Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52718278123)
and [backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52718278152)
checks. CI merge `b2c66686ce25d0b1ae75b8206cbd8b3264f470aa` had the same
Git tree. The 1,615,766-byte ZIP matched the GitHub artifact metadata and
SHA-256 `3ab1b6863e93f53533254b9a117a67f4397ba54e974021288ff97aff06420042`.

### Installed artifact before the fix

On prepared Debian 13 x86-64, the [trial procedure](docs/product/linux-beta-acceptance.md)
verified the archive before extraction and all three payload checksums.
A fresh Python 3.12.14 venv used the locked wheels and the supplied package
outside the checkout. All 160 hashed installed entries matched. Preflight
was ready, all six trusted demo outcomes matched, and verification checked
117 files without dispatching firmware. All 118 files including the inventory
retained their original hashes after desktop testing.

Both launchers passed smoke checks. Each extended `test_modal_icarus.py`
run used PySide6 6.11.1, `FIRMAVEX_MODAL_SOAK=1` and an isolated display.
Each completed 18 close, two-row navigation and reopen cycles. Both verified
the VCD and 15 export hashes per outcome, including the missing verdict.

| Automated session | UTC diagnostics | Heartbeats | Max timer delay | Additional pytest cases |
| --- | --- | ---: | ---: | --- |
| Weston 14 headless, Qt Wayland input | 14:38:17–14:48:28 | 611 | 62.649 ms | 27 passed |
| Xvfb, Xfwm, XTEST input | 14:49:32–14:59:56 | 624 | 108.518 ms | 26 passed, 1 failed |

The extra selection covered ARM observations, three real backend workflows,
RV32 configuration, verification cancellation, modal restore and setup.
Cancellation used a supervised worker with a deliberate delay on test data.
Setup used a synthetic controller. Two more scripted checks per display
ran RV32 with `2, 0` and the demo's retained invalid Verilog source. Each
verified the saved outcome and all 12 and 15 export hashes respectively.

### Fix and source retest

`test_reopen_minimized_setup_restores_same_wizard[True]` failed on XCB.
Xfwm omitted both maximize actions for the wizard. A probe observed a
720×650 dialog even when Qt reported a maximized state. Requesting the
maximize hint on XCB restored both actions and a 1600×1076 client on a
1600×1100 display. The isolated X11 CI check now exercises normal and
maximized setup restore and checks actual growth as well as Qt state.

The corrected source passed all 27 additional X11 cases and the three
checks in `bash tools/check_modal_x11.sh` (overlapping selections).
Offscreen passed 109 cases across `test_window.py`, `test_setup_wizard.py`,
`test_batch52_setup.py` and `test_modal_restore.py`. Weston passed both
setup restore cases and both setup modules, 38 cases in total. No skips.
The long sessions above apply only to the original ZIP.

**Next** — Check PR #23 CI and use the corrected head's own artifact and
digest for the [interactive retest](docs/product/desktop.md#interactive-wslg-retest).
Record physical clicks, focus, scaling, cancellation and cleanup on the
affected WSLg machine. This setup defect does not establish the cause of
issue #19. A clean host, removal and data retention also remain unverified.

## 2026-12-30 · Batch 56.2 · Release the modal before reloading saved runs

Baseline `6599cb6ee8a912159fa1a229754090e539ed7f94` passed all ten
[Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52713483618)
and [backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52713483576)
checks. Its backend window listed the runs folder on the Qt thread after
every job, even before releasing the owner on a pending close. The first
ten [regression cases](tests/desktop/test_modal_history.py) produced seven
failures and three passes on that baseline.

A local offscreen probe used the synthetic desktop controller and one
temporary saved folder. It delayed only that history root's `Path.iterdir`
by 250 ms, queued a zero-delay Qt timer, then delivered cancellation.
These single observations measure an injected delay, not WSLg click latency.

| Operation | Baseline timer | Updated timer | History scans before → after |
| --- | ---: | ---: | --- |
| Verify | 270.5 ms | 23.4 ms | 1 → 0 |
| Export | 267.3 ms | 18.4 ms | 1 → 0 |
| Close while executing | 262.9 ms | 11.5 ms | 1 → 0 |

Review and export preserve the selection. A cancelled run can still
create a folder, so close waits for cleanup and the next visit reloads
history once. Normal run completion and configuration changes still
refresh the list. Use **Refresh** for external changes. Listing on initial
open, explicit refresh and required reloads still uses the GUI thread.
This explains a specific delay. The original intermittent loss of clicks
still needs the [WSLg retest](docs/product/desktop.md#interactive-wslg-retest).

Prepared Linux, `fix/batch56-1-modal-window`, with `PYTEST_QT_API=pyside6`,
`FIRMAVEX_REQUIRE_RUNTIME=1` and `FIRMAVEX_REQUIRE_BACKENDS=1`.
Offscreen passed 191 tests, including all eleven final history cases.
Xvfb with Xfwm passed one XTEST scenario. Weston 14 headless passed
12 tests with Qt Wayland. Each display scenario completed eight recovery
cycles and verified 30 export hashes. Zero final failures, errors or skips.
Weston lacked drag cursors. These checks use no drag gestures.

```bash
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_modal_history.py tests/desktop/test_universal.py tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py tests/desktop/test_window.py tests/desktop/test_real_universal.py tests/desktop/test_modal_icarus.py
timeout 100s bash tools/check_modal_x11.sh
QT_QPA_PLATFORM=wayland timeout 100s python -B -m pytest -q -s -p no:cacheprovider --tb=short tests/desktop/test_modal_icarus.py tests/desktop/test_modal_history.py
```

The tree was clean before changes to the two desktop windows, the new
history tests, desktop guide and this entry. Whitespace checks passed.
Check PR #23 at its current head before resuming. Issue #19 remains open.

## 2026-12-30 · Batch 56.2 · Recover from interrupted Verilog sessions

Base `6b719d21d7d0203f4c69496153d4d509cd9e2d1e` passed all ten
[Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52663153748)
and [backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52663153728)
checks, including the [X11 and installed-demo steps](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52663153748/job/162976245475).

The [desktop regression](tests/desktop/test_modal_icarus.py) now waits for
actual VVP output, then exercises Cancel, workspace close during execution
and a three-second timeout on separate runs. It verifies two cancellations,
one deadline failure, saved results and process cleanup before proceeding.
It runs the bundled example and a testbench with a waveform but no verdict
in the same session. Both exports used separate directories. Each had 15
verified checksums. The missing verdict stayed `invalid_output`. All five
run folders and the original reports retained their bytes.

Prepared Linux, PySide6, Icarus, `fix/batch56-1-modal-window`.
Environment flags were `PYTEST_QT_API=pyside6 FIRMAVEX_REQUIRE_RUNTIME=1
FIRMAVEX_REQUIRE_BACKENDS=1`. Final test file Git blob
`dab0bf59835a68fe91babd931591503acf4b6339`:

| Selection | Passed | Elapsed | Close and reopen cycles in the expanded scenario |
| --- | ---: | ---: | ---: |
| Focused offscreen tests | 18 | 20.27 s | 8 |
| Weston 14.0.2 headless, Qt Wayland | 1 | 10.19 s | 8 |
| Xvfb and Xfwm, Qt XCB, XTEST | 1 | 13.93 s | 8 |

The extended X11 test passed in 620.41 s, with 18 cycles, 619 retained
heartbeats and maximum timer delay 85.757 ms. The log confirmed refusal
of a busy close and acceptance after cleanup. This longer run used test
blob `35ab845fa0902aa16e575c109413878d2ca4a6b6` before restoring an
immediate visibility assertion for idle, non-X11 closes. Only the short
runs above are claimed for the final test file. Zero failures, errors or
skips. Weston reported missing drag cursors. No drag actions were tested.

```bash
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_modal_icarus.py tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py tests/desktop/test_real_universal.py::test_real_unified_cancel_icarus_after_simulator_dispatch 'tests/desktop/test_batch48_real_export.py::test_real_desktop_new_run_never_inherits_previous_export[icarus]'
QT_QPA_PLATFORM=wayland timeout 100s python -B -m pytest -q -s -p no:cacheprovider --tb=short tests/desktop/test_modal_icarus.py
timeout 100s bash tools/check_modal_x11.sh
FIRMAVEX_MODAL_SOAK=1 timeout 850s bash tools/check_modal_x11.sh
```

See the [display setup](docs/product/desktop.md#automated-verilog-close-and-reopen-test).
Clean starting tree. Only the regression, desktop guide and this entry
changed. Whitespace checks passed. Verify PR #23 at the new head.
The original loss of clicks did not recur. Issue #19 still requires
[physical WSLg acceptance](docs/product/desktop.md#interactive-wslg-retest).

## 2026-12-30 · Batch 56.2 · Window manager and pointer input

Starting head `328a82ec5d25b11525320f69ee4853fd34935dee` passed 9/10 checks.
The [Ubuntu job](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52514597643/job/162468511864)
passed the real tests but its download could not find the uploaded demo
in the same second the upload finished. GitHub later listed ID `18141368516`.
Installed acceptance did not run. The previous retry request was denied,
and the original run remains failed. The new required X11 check runs in
that interval. This gives the artifact time to appear without changing
permissions, retries, ID selection, checksums or installation gates.

[Reproduce the test](docs/product/desktop.md#automated-x11-input-on-a-private-display)
on Linux. XTEST sent Alt+F4, two navigation clicks and a Verilog button
click per cycle. The first click followed automatic focus return. The second
followed minimization and restoration of the main window. An exploratory
attempt to minimize the modal itself timed out. Xfwm kept it active and
exposed. That case remains unverified here. The Qt folder dialogs still
use programmatic controls.

| Debian 13, Qt XCB, Xvfb 1600 × 1100, Xfwm 4.20 | Cycles | Pointer clicks | Matching export hashes | Result |
| --- | ---: | ---: | ---: | --- |
| Short | 4 | 12 | 15 | 1 passed in 5.42 s |
| Extended | 14 | 42 | 15 | 1 passed in 614.22 s |

Both sessions ran Icarus, verified the VCD, cancelled and completed both
exports and preserved the original run bytes. The extended test retained
613 heartbeats with a maximum timer delay of 23.57 ms. No physical WSLg
input was available. Keep [issue #19](https://github.com/mtalhak003/FIRMAVEX/issues/19)
open for the [operator retest](docs/product/desktop.md#interactive-wslg-retest).

Prepared Linux environment on `fix/batch56-1-modal-window`, with
`PYTEST_QT_API=pyside6 FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1`.
The cloud used xdotool and libxdo3 from verified Debian packages in a
private prefix. CI installs the display tools via apt.

```bash
bash -n tools/check_modal_x11.sh
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/product/test_ci_apt.py tests/product/test_build_inputs.py tests/desktop/test_modal_icarus.py tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py
timeout 90s bash tools/check_modal_x11.sh
FIRMAVEX_MODAL_SOAK=1 timeout 850s bash tools/check_modal_x11.sh
```

The offscreen selection passed 56 tests. All final selections had zero
failures, errors or skips. Shell syntax and whitespace checks passed.
The starting tree was clean. Changed the Product workflow, X11 launcher,
modal Icarus test, apt and build-input tests, desktop guide and this entry.
Check PR #23 at the new head for the X11 and downloaded-demo steps.

## 2026-12-29 · Batch 56.2 · Keep exports tied to the chosen result

Baseline `96a605525fdd9a2fe8c29d24f3c356fd9a240d8e` passed all ten checks
([Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52508938046),
[backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52508938068)).
A simulated change of run, record or verification session during folder
selection dispatched an export in all three cases. The workspace now
ignores those folder choices. Tests confirm a fresh attempt still works.

On `fix/batch56-1-modal-window`, prepared Linux environment with
`PYTEST_QT_API=pyside6 FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1`:

```bash
# Before fix, new tests only (3 failed, 89 deselected)
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -p no:cacheprovider --tb=line tests/desktop/test_universal.py -k stale_folder_choice
# After fix, including real Icarus (20 passed, 84 deselected, no failures, errors or skips)
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_universal.py tests/desktop/test_modal_restore.py tests/desktop/test_modal_icarus.py -k 'export or modal or folder or test_real_desktop_icarus_verify_export_close_and_reopen'
```

Clean starting tree. Changed `firmavex/desktop/universal.py`,
`tests/desktop/test_universal.py` and this entry. Whitespace checks passed.
Verify PR #23 at its current head. The original freeze still requires the
[interactive WSLg retest](docs/product/desktop.md#interactive-wslg-retest).

## 2026-12-29 · Batch 56.2 · Protect unsaved edits during confirmation

Baseline `6e7ff8b30dbe8630d0df723b165c877d982abc3f` passed all ten checks
([Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52506142244),
[backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52506142214)).
With a simulated late Yes, New Project reset the editor after shutdown,
an intervening edit or a job start. The shared discard prompt now accepts
Yes only while idle on the same project with unchanged editor values.

Prepared Linux environment, branch `fix/batch56-1-modal-window`, with
`PYTEST_QT_API=pyside6 FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1`.
The initial five cases produced 3 failures, 2 passes and 56 deselections.
After the fix and a sixth case for switching projects, 73 tests passed
with no failures, errors or skips.

```bash
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -p no:cacheprovider --tb=line tests/desktop/test_window.py -k discard_prompt
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_window.py tests/desktop/test_modal_restore.py
```

Clean starting tree. Changed `firmavex/desktop/window.py`,
`tests/desktop/test_window.py` and this entry. Whitespace checks passed.
Verify PR #23 at its current head. Issue #19 still needs the
[interactive WSLg retest](docs/product/desktop.md#interactive-wslg-retest)
on the original host. The tests above simulate dialog responses.

## 2026-12-29 · Batch 56.2 · Recovery and restart confirmations

On `19d0560a800e015f91915762c4131ec4464624ee` all ten
[Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52502216472)
and [backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52502216439)
checks passed. On that baseline an offscreen Qt probe queued recovery after
closing the main window. A timer found a visible modal QMessageBox with its
owner hidden. The new synthetic-controller tests also showed that switching
runs during confirmation could redirect recovery or restart to the other run.

The main window now checks shutdown and busy state before and after the
question and accepts approval only for the original run. The post-fix probe
queued both actions after close and found no active dialog. No firmware ran.
The worktree was clean before editing `firmavex/desktop/window.py`,
`tests/desktop/test_window.py` and this status entry.

Prepared Linux environment on `fix/batch56-1-modal-window` with
`PYTEST_QT_API=pyside6 FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1`:

```bash
# Before the fix, with the new cases only (4 failed, 6 passed, 46 deselected)
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -p no:cacheprovider --tb=line tests/desktop/test_window.py -k run_confirmation
# After the fix (67 passed, 0 failed, 0 errors, 0 skipped)
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_window.py tests/desktop/test_modal_restore.py
```

Whitespace checks passed. Check PR #23 on this commit before resuming.
This separate modal bug does not establish the cause of issue #19. The
[interactive WSLg retest](docs/product/desktop.md#interactive-wslg-retest)
still needs the original host. Batch 56.2 remains open.

## 2026-12-29 · Batch 56.2 · Long Verilog sessions on Wayland and XCB

Starting revision `922af8b29c2983db98f35b3af86d2112f6b3f2cb` passed all ten
[Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52367797342)
and [backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52367797333)
checks. This change adds a regression test and instructions. No application
code or CI selection changed.

The [new test](tests/desktop/test_modal_icarus.py) ran in two separate sessions
on Debian 13, Python 3.12.14, PySide6 6.11.1 and Icarus 12.0. Both used
1440 × 1000 virtual displays. Each session ran the example, closed and
reopened the modal workspace 14 times with two navigation clicks per cycle,
reopened the saved run, verified the VCD, cancelled both export dialogs and
then completed both exports. The verification report recorded a waveform
hash match. All 15 exported hashes matched in each session and the original
run files stayed byte-for-byte unchanged.

| Qt plugin in the log | Display server | Elapsed | Retained heartbeats | Maximum timer delay |
| --- | --- | ---: | ---: | ---: |
| wayland | Weston 14.0.2 headless, desktop shell, Pixman | 603.95 s | 603 | 42.037 ms |
| xcb | Xvfb with Xfwm 4.20.0, compositing off | 604.55 s | 603 | 11.371 ms |

Each long run passed one test. The existing modal and verification selection
passed 15 tests per display. The short offscreen run passed one test.
No failures, errors or skips. Whitespace checks passed. With the corresponding
display running, use the [session instructions](docs/product/desktop.md#automated-verilog-close-and-reopen-test)
and these commands. Set `QT_QPA_PLATFORM` to `wayland` or `xcb` per session.

```bash
export PYTEST_QT_API=pyside6 FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1
python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py
FIRMAVEX_MODAL_SOAK=1 timeout 850s python -B -m pytest -q -s -p no:cacheprovider --tb=short tests/desktop/test_modal_icarus.py
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_modal_icarus.py
```

**Still open.** The tests drove Qt widgets and dialogs programmatically.
Neither headless display reproduces Windows input routing or native WSLg
window switching. The original loss of clicks did not recur in these runs.
Review [PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23) on its new
head and complete the [physical retest](docs/product/desktop.md#interactive-wslg-retest)
before closing [issue #19](https://github.com/mtalhak003/FIRMAVEX/issues/19).

## 2026-12-28 · Batch 56.2 · Identify the active Qt display plugin

Starting head `f3ba79900873b664e8168d9bb24daff55bba4353` passed all ten
[Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52364720034)
and [backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52364719525)
checks, including the Linux demo download and installed run.

Opt-in startup and heartbeat records now identify the Qt plugin that loaded.
Unknown names become `other`. No display address or requested platform string
is recorded. Heartbeats retain the active modal widget's minimized state
after log rotation. Five new cases failed before the change. Each command
below passed **27 tests, 0 failed, 0 errors, 0 skipped**. The live plugins
tested were offscreen and XCB under Xvfb. Wayland names were simulated.

```bash
export PYTEST_QT_API=pyside6
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -p no:cacheprovider tests/desktop/test_qt_diagnostics.py tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py --tb=short
QT_QPA_PLATFORM=xcb xvfb-run -a python -B -m pytest -q -p no:cacheprovider tests/desktop/test_qt_diagnostics.py tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py --tb=short
```

Verify the new head on [PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23).
For the [physical retest](docs/product/desktop.md#interactive-wslg-retest)
check each session's `qt_platform` before interpreting modal state. WSLg
is absent here, so the original freeze remains unconfirmed.

## 2026-12-28 · Batch 56.2 · Setup retest and CI handoff

Step 5 of the [interactive retest](docs/product/desktop.md#interactive-wslg-retest)
now covers setup restoration, cancellation, navigation and shutdown. Check
each display backend separately. This cloud host lacks WSLg.

At `8afd2447c1563de29020c1a047132008ff916677` the test merge was
`57d4b7163a05ddb63049bc084c0c89bb21c7a650`. Nine checks passed including
[backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52362605749)
and all six desktop jobs. The [Linux job](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52362605790/job/161958141862)
uploaded the demo but its download step could not find the artifact ID.
The run API subsequently listed artifact `18078633023`. Installed acceptance
was skipped and GitHub denied a failed-job retry with HTTP 403.
Check the new PR head independently. This follow-up changes documentation
only. The 22-test selections below apply to the unchanged application code.

## 2026-12-28 · Batch 56.2 · Setup cancellation during main shutdown

All ten checks passed on starting head `b3acdfc9ccfe0f7f161f8db946153afdfdba7ccc`
([Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52310994414),
[backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52310994400)).

An XCB probe with a synthetic controller reproduced two problems. A setup
request during a running check left the wizard minimized and modal. Cancelling
the check then closing the main window emitted two wizard completion signals
when cleanup finished. The existing wizard now restores without starting new
work. Both close paths clear the pending cancellation before dismissing it.

Both new tests failed before the fix. Each final command passed 22 tests with
44 deselected and no failures, errors or skips. Whitespace checks passed.

```bash
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -p no:cacheprovider tests/desktop/test_window.py tests/desktop/test_setup_wizard.py tests/desktop/test_first_test.py -k "setup or wizard" --tb=short
QT_QPA_PLATFORM=xcb xvfb-run -a python -B -m pytest -q -p no:cacheprovider tests/desktop/test_window.py tests/desktop/test_setup_wizard.py tests/desktop/test_first_test.py -k "setup or wizard" --tb=short
```

Verify the new head on [PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23).
[Physical WSLg testing](docs/product/desktop.md#interactive-wslg-retest)
remains necessary to confirm the original incident. No full local suite while
Batch 56.2 remains open.

## 2026-12-28 · Batch 56.2 · Cancel setup from Verilog

All ten checks passed on `005545dd187288caced797d31db9310047c5839e`
([Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52286108781),
[backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52286108818)).
The new regression follows Verilog into setup, cancels a synthetic runtime
check and verifies that reopening waits for cleanup. Main navigation then
works and the same workspace reopens. No setup completion marker is written.

Each command passed 20 tests with 38 deselected, zero failures, errors or skips.

```bash
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -p no:cacheprovider tests/desktop/test_window.py tests/desktop/test_setup_wizard.py -k setup --tb=short
QT_QPA_PLATFORM=xcb xvfb-run -a python -B -m pytest -q -p no:cacheprovider tests/desktop/test_window.py tests/desktop/test_setup_wizard.py -k setup --tb=short
```

For head `1333243fa306499515b997999ffa9cec9d063321`, test merge
`fcad55dc8c0185ae99c17328e112d797a96d33ef` matched the head tree.
[Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52308708405)
passed. [Backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52308708447)
was cancelled after the Linux installation delay. The later head above passed.

The [WSLg retest](docs/product/desktop.md#interactive-wslg-retest)
remains open for the original physical input issue.

## 2026-12-28 · Batch 56.2 · Minimized setup wizard

Starting head `bf192f39a7e6005b043fc4019f52a83c2df57aa8` passed all ten
[Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52276267294)
and [backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52276267284) checks.
On XCB the wizard remained minimized and modal when setup was requested
again. Both new offscreen cases failed before the fix. Reopening now restores
the same wizard, preserving normal or maximized state. Dismissal releases
the owner without worker dispatch.

Each focused command passed 19 tests, 38 deselected, zero failed, errored
or skipped. Whitespace checks passed. Verify the new head on PR #23.
[Physical WSLg retesting](docs/product/desktop.md#interactive-wslg-retest)
remains open for the original incident.

```bash
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -p no:cacheprovider tests/desktop/test_window.py tests/desktop/test_setup_wizard.py -k setup --tb=short
QT_QPA_PLATFORM=xcb xvfb-run -a python -B -m pytest -q -p no:cacheprovider tests/desktop/test_window.py tests/desktop/test_setup_wizard.py -k setup --tb=short
```

## 2026-12-28 · Batch 56.2 · Main window shutdown

All ten checks passed at starting head `1708187685417d2cb69de1d814e2242eb048f594`
([Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52273980110),
[backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52273980134)).
Test merge `39f506dde290b9df2c4ce032bd50ff8e28ac3cff` matched the head tree.

An XCB probe under Xvfb found that closing the main window could leave the
saved-run picker or first-launch wizard active. After the fix neither dialog
remained modal, and the picker returned without the probe's fallback. The
main window marks shutdown before callbacks, waits for worker cleanup and
rejects only its own visible modal dialogs. Late picker and checksum answers
cannot start local work. Export ignores a changed run or newly busy window.

The first five new offscreen cases failed before the change and passed after
it. Three more cover export selection. Both focused commands below passed
**83 tests each, 0 failures, 0 errors, 0 skips** on Linux. The XCB smoke
test and whitespace check passed. Runtime installation was simulated.

```bash
export PYTEST_QT_API=pyside6
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_window.py tests/desktop/test_setup_wizard.py tests/desktop/test_first_test.py tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py tests/desktop/test_qt_diagnostics.py
QT_QPA_PLATFORM=xcb xvfb-run -a python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_window.py tests/desktop/test_setup_wizard.py tests/desktop/test_first_test.py tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py tests/desktop/test_qt_diagnostics.py
QT_QPA_PLATFORM=xcb xvfb-run -a timeout 10s python -B -m firmavex.desktop.app --smoke-test
```

Check [PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23) on the new head.
Keep [issue #19](https://github.com/mtalhak003/FIRMAVEX/issues/19) open for
the [interactive WSLg retest](docs/product/desktop.md#interactive-wslg-retest)
on Wayland and XCB. WSLg is absent here. The original incident is unconfirmed
and Batch 56.2 remains open, so no full local rerun.

## 2026-12-28 · Batch 56.2 · Regression test set folder dialogs

On `23b2daa09b7f665ee054eb796c8707cd4de68a38` all ten CI checks passed
([Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52267099128),
[backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52267099268)).
Its test merge was `3d0e1834d9ffeac1b4353b59146b9d8c51c0ab6d`.

Under XCB with Xvfb, closing the workspace during **Open regression results**
left the panel's Qt directory dialog visible and modal. The probe needed a
fallback rejection. With all four panel pickers owned by the workspace, the
same probe returned idle with no active modal and no fallback. Late choices
after close cannot start work. Report export also stops if either selected
run changes. A refused inspection clears the pending previous-run selection.

Seven new offscreen cases failed before the change and passed after it.
The final tests include Qt dialogs, simulated late returns and fresh retries.
The commands below passed **29 offscreen** and **31 XCB** tests respectively,
each with zero failures, errors or skips. XCB includes the RV32 and Verilog
worker round trips through verification, report export and error recovery.
Whitespace checks passed.

```bash
export PYTEST_QT_API=pyside6 FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_regression_workflow.py tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py
QT_QPA_PLATFORM=xcb xvfb-run -a python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_regression_workflow.py tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py tests/desktop/test_real_universal.py::test_real_regression_dashboard_verify_and_text_report
```

Verify [PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23) checks against
the new head. The [original WSLg incident](https://github.com/mtalhak003/FIRMAVEX/issues/19)
still needs the [interactive Wayland and XCB retest](docs/product/desktop.md#interactive-wslg-retest).
This host has no WSLg. Batch 56.2 remains open, so no full local rerun.

## 2026-12-28 · Batch 56.2 · Close with an open file dialog

Starting head `2f0a6b444d793f86ab6ebedbf0a9b4685044691a` matched the tree of
test merge `b6b85093bc20866fd31b1d9123692bf724ae10b3`. All ten checks passed
on that revision, including Windows and the installed Linux demo
([Product](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52261879615),
[backend](https://github.com/mtalhak003/FIRMAVEX/actions/runs/52261879579)).

A Qt file or directory picker could remain modal after its workspace accepted
a close. The workspace was hidden but the main window stayed blocked. The
source picker reproduced this offscreen and on XCB under Xvfb. In the first
six new offscreen cases, five failed before the fix and the unrelated picker
control passed. After the fix, all six passed. A repeat XCB source selection
returned after close without the fallback timer having to reject the picker.

An accepted close now rejects only visible modal file dialogs owned directly
by the workspace. Late file choices cannot change the source, read a diagnostic
or submit a revision after close and reuse. Two additional cases cover profile
changes while picking a file. Tests exercise Qt's own nested dialog loop and
simulate late results. They do not certify native WSLg dialogs.

Both commands below passed **111 tests each, 0 failures, 0 errors, 0 skips**
on Linux with Python 3.12 and PySide6 6.11.1. Whitespace checks passed.

```bash
export PYTEST_QT_API=pyside6
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_modal_restore.py tests/desktop/test_universal.py tests/desktop/test_verification_close.py tests/desktop/test_qt_diagnostics.py
QT_QPA_PLATFORM=xcb xvfb-run -a python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_modal_restore.py tests/desktop/test_universal.py tests/desktop/test_verification_close.py tests/desktop/test_qt_diagnostics.py
```

Check [PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23) for CI on
the new head. Keep 56.2 open for the [interactive WSLg retest](docs/product/desktop.md#interactive-wslg-retest)
with Wayland and XCB. The original incident remains unconfirmed. No full
local rerun while this batch is open.

## 2026-12-28 · Batch 56.2 · Desktop CI and folder picker regression

At `eb79de90ffbfeb7ee0ae8f9b6e6d1ed08b2e5ecc` the [backend checks](https://github.com/mtalhak003/FIRMAVEX/actions/runs/51977917726)
passed. All five [failed Product jobs](https://github.com/mtalhak003/FIRMAVEX/actions/runs/51977917721)
identified the same PDF assertion in `test_read_standalone_redacted_snapshot`.
The three Ubuntu jobs could not find the contiguous action label. The two
Windows jobs extracted empty text. GitHub check annotations were available
although downloading the raw logs was blocked.

After `f15b2b462bfac14928d167ca38c2ac0f469331e4`, the desktop CI fix starts
the instruction on a new line, points Windows offscreen Qt at system fonts
and refuses PDF output if Qt resolves no font family. All original content
and privacy assertions remain. With fontconfig restricted to
`/usr/share/fonts/truetype/dejavu`, the original PDF assertion failed before
the change and passed after it. A separate Linux process with an empty font
directory reproduced empty extracted text before the change and refused the
export without writing a file after it. Windows requires native CI confirmation.

On the combined changes below **each command passed 133 tests with 0 failures,
0 errors and 0 skips**. Linux, Python 3.12, PySide6 6.11.1. The checkout was
clean before this work. Whitespace checks passed.

```bash
export PYTEST_QT_API=pyside6
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py tests/desktop/test_share_report.py tests/desktop/test_universal.py
QT_QPA_PLATFORM=xcb xvfb-run -a python -B -m pytest -q -ra -p no:cacheprovider --tb=short tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py tests/desktop/test_share_report.py tests/desktop/test_universal.py
```

Check the [PR #23](https://github.com/mtalhak003/FIRMAVEX/pull/23) head and
its merge revision for the new Product and backend runs before retrying CI.
The original WSLg acceptance gate remains open. Xvfb cannot certify it.

## 2026-12-28 · Batch 56.2 · Close during folder selection

Starting from PR #23 head `eb79de90ffbfeb7ee0ae8f9b6e6d1ed08b2e5ecc`,
four new offscreen cases reproduced stale folder choices after a modal close,
including reuse before the picker returned. Verification requested a worker
or a PDF was written after close. The retained workspace now discards those
choices. A fresh choice still works and the owner accepts navigation.

With the fix, the command below passed **8 tests, 0 failed, 0 errors, 0 skipped**.
The picker callback is simulated. This does not establish the original WSLg
cause. Keep Batch 56.2 open for the [physical retest](docs/product/desktop.md#interactive-wslg-retest)
on Wayland and XCB. No full rerun while this batch remains open.

```bash
QT_QPA_PLATFORM=offscreen PYTEST_QT_API=pyside6 python -B -m pytest -q -ra -p no:cacheprovider tests/desktop/test_modal_restore.py --tb=short
```

## 2026-12-26 · Batch 56.2 regression update

Added a minimized workspace close during active verification to
`tests/desktop/test_verification_close.py` on base `7e8c606`. The worker
cancelled and exited before reuse. Main navigation responded, the workspace
reopened visibly, repeat verification passed and the saved bytes did not change.
Each command passed **4 tests, 0 failed, 0 errors, 0 skipped**.

```bash
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider tests/desktop/test_verification_close.py --tb=short
QT_QPA_PLATFORM=xcb xvfb-run -a python -B -m pytest -q -ra -p no:cacheprovider tests/desktop/test_verification_close.py --tb=short
```

Only the regression test and this log changed. No full rerun while the batch
remains open. WSLg is absent here. The operator retest below remains the next
step. GitHub checks and shared quota counts were unavailable.

## 2026-12-26 · Batch 56.2 handoff

The next step is the [interactive WSLg retest](docs/product/desktop.md#interactive-wslg-retest).
Step 4 now covers normal and maximized workspaces, including close while
minimized where supported. Record Wayland and XCB separately. The cloud
desktop could not accept input. No physical result or root cause for the
original incident is claimed. Keep 56.2 open until the operator evidence is reviewed.

PR #23 and its source branch both reached `2563fba0ac06402e6d58e11e1307ecee2f8429ec`.
The required-tool offscreen product, backend and desktop command below completed
on that unchanged revision with **4,067 passed, 21 skipped, 0 failed, 0 errors**
in 612.02 seconds. Twenty skips require Windows or a Windows candidate workflow,
one requires a macOS alias. GitHub check conclusions remain unverified.

The earlier overlapping run had 4,046 passes, 21 skips, two Icarus deadline
failures and eight fixture errors after the Git revision changed mid-benchmark.
The unchanged benchmark selection passed nine tests. The isolated HDL selection
passed seven with 92 deselected. No deadlines or integrity checks were weakened.
Keep the checkout still and avoid competing builds during timed tests.
The handoff itself changes only documentation and reuses the completed run.

## Resume from GitHub

Use the prepared environment and the latest verified tip of
`fix/batch56-1-modal-window`. Its reviewed baseline was
`a4f2fec37b874e30d02b5fe9e5dbd56363853bcb`. Check for newer work before
editing. Use [AGENTS.md](AGENTS.md) and the commands below. If the PR moved,
inspect its base, head, and other active work before choosing a successor.
Remote pull refs establish revision identity only. Check Actions for the exact
head and tested merge revision, investigate failing jobs and record their links.
Never treat a missing run as green. Do not merge or publish.

```bash
source /workspace/firmavex-env/activate
cd /workspace/FIRMAVEX
git status -sb -- . ':!evidence'
git fetch origin --no-tags
git ls-remote origin 'refs/heads/*' 'refs/pull/*/merge' refs/pull/23/head
git log -5 --oneline
git worktree list
python -m pip check
python -m tools.check_build_inputs
export FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 PYTEST_QT_API=pyside6
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider tests/product tests/backends tests/desktop
python -B -m pytest -q -ra -p no:cacheprovider tests --ignore=tests/product --ignore=tests/backends --ignore=tests/desktop
git diff --check -- . ':!evidence'
```

## Evidence and next actions

| Batch | Verified locally | Outstanding |
| --- | --- | --- |
| 56.2 | Owner confirmed 11/11 modal recoveries, cancellation, deferred closure and successful reuse on `61b0a2c`. | Original cause unknown. Track recurrences separately from the passed stability retest. |
| 57 | Owner reports extended Wayland and XCB stability, Verilog replay and report export checks on `61b0a2c`. | Complete the record of display settings, timing, artifact identity and same-revision ARM and RV32 walkthroughs. |
| 58 | Prior Ubuntu trials plus a standalone offline Debian install and removal preserving 130 files. | Current downloaded build on a fresh graphical host. |
| 59 | All three runtime profiles ready offline, with per-profile troubleshooting via preflight --summary. | Graphical repair and readiness walkthrough. |
| 60 | Seven nested installed desktop regressions. | First-time operator walkthrough on candidate. |
| 61 | ARM, RV32 and Verilog summaries matched 12/12 installed HTML and PDF files. | Candidate viewer and cancellation evidence. |
| 62 | Ubuntu to Debian demo verification and ARM configuration round trip. | Independent-machine acceptance. |
| 63 | Compared wheel bytes, installed size, elapsed smoke time and peak RSS. | Representative desktop responsiveness and memory. |
| 64 | Locked wheel and notice review in the Linux runtime guide. | Transitive advisories, notices, licenses and source review. |
| 65 | No candidate designated. | Required green CI, original downloaded bytes and digest, clear distribution and acceptance gates. |
| 66 | No release approval. | Owner review of the exact candidate. |

## Daily validation

**2026-12-25** · [Local rehearsal and hashes](docs/product/development-progress.md#2026-12-25--linux-trial-work-after-batch-561)
on the baseline plus the original 21 files. Required-tool suites above passed
3,991 tests with 21 platform skips and 1,392 research tests with no skips.
Zero failures or errors. Twenty skips require native Windows features or
explicit Windows candidate workflows, one requires a macOS path alias.
The local ZIP digest came from the local build. Do not reuse it as a CI digest.

**2026-12-26** · PR #23 and the branch still matched the baseline before editing.
Reviewed the original patch (SHA-256
`1c6ed14fb408acc19763c776f827c91fe00947638481da4753b5e12a925c6ea2`).
Four minimized-window cases failed before the fix. Each Qt selection below
passed 123 tests. Packaging and preflight passed 308. No failures, errors or
skips in these three selections. Rechecked the local ZIP with Python's ZIP
reader for both verification and extraction, then checked all three hashes.
The cloud Git transport exposes no issue or check-run details. Live issue
state and required GitHub CI conclusions remain unverified.

```bash
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py tests/desktop/test_universal.py tests/desktop/test_window.py tests/desktop/test_qt_diagnostics.py
QT_QPA_PLATFORM=xcb xvfb-run -a python -B -m pytest -q -ra -p no:cacheprovider tests/desktop/test_modal_restore.py tests/desktop/test_verification_close.py tests/desktop/test_universal.py tests/desktop/test_window.py tests/desktop/test_qt_diagnostics.py
QT_QPA_PLATFORM=offscreen python -B -m pytest -q -ra -p no:cacheprovider tests/product/test_verify_linux_demo.py tests/product/test_build_inputs.py tests/product/test_packaging.py tests/product/test_windows_preflight_validation.py tests/product/test_windows_runtime_preflight.py
```
