# Batch 55 — Trusted Linux beta acceptance

Date: **2026-12-04, Asia/Karachi**. Reviewed starting source:
`b0822ee7f187bfa90547bfcd10516cf971fcd303`.
[Issue #18](https://github.com/mtalhak003/FIRMAVEX/issues/18) tracks this acceptance
work. Independent research replication remains a separate gate in
[Issue #17](https://github.com/mtalhak003/FIRMAVEX/issues/17).

## Scope and decision

**Decision: NO-GO for Linux desktop beta acceptance.** A locally built wheel
passed installed CLI and offscreen GUI workflows with real trusted tools. The
original CI artifact has not been installed locally, and interactive Linux/WSLg
acceptance was NOT RUN. Neither source-built automation nor green product CI
closes those gates. See the [sanitized evidence ledger](batch55-acceptance-ledger.json).
This is a supervised trusted-workload trial, not public release approval or
hostile-input isolation qualification.

| Acceptance gate | Batch 55 observed status | Scope or remaining requirement |
|---|---|---|
| Exact-commit artifact identity | BLOCKED locally; separately user-reported pass | Authenticated metadata matches the requested ZIP; local downloads returned Forbidden/zero bytes. No local checksum or installation pass is claimed. |
| Offline package installation | PASS for local source-built application target | Existing trusted dependencies were reused; no downloaded-artifact, clean-OS or fresh dependency environment claim. |
| Six trusted ARM/RV32/HDL cases | PASS from source-built installed CLI | All six expected classifications, receipts, reports and cleanup checks passed. |
| Progress, cancellation, recovery, reproduction and export | PASS in automated product paths | Real tools, programmatic offscreen Qt and synthetic failure tests; interactive usability remains untested. |
| Read-only verification and tamper refusal | PASS for new test-owned archives | 117 inventoried files verified in a read-only copy with process launching disabled; original/copied bytes unchanged. Negative copies and incomplete runs rejected. |
| Human interactive Linux/WSLg workflow | NOT RUN | An actual accessible display and operator interaction, not merely display-related environment variables |
| Clean-OS or consumer installer acceptance | NOT ASSESSED | Separate clean-machine installation and dependency-delivery testing |
| Complete license/component redistribution review | NOT PROVEN | Exact component/source inventories and review; existing audit remains incomplete |
| Independently reviewed second Linux host | NOT ESTABLISHED | Explicit authorization and a separately reviewed host before any frozen replication |

These are separate evidence classes, not a combined acceptance sign-off. Missing
observations remain absent, not zero-valued measurements or inferred passes.

## Exact package identity and prerequisites

The baseline [product run 47089937793](https://github.com/mtalhak003/FIRMAVEX/actions/runs/47089937793)
passed seven jobs. Its Linux demo artifact is
`firmavex-offline-linux-demo-b0822ee7f187bfa90547bfcd10516cf971fcd303`,
ID **15708964969**, with API-recorded outer ZIP SHA-256
`b5163d59306027959a5c2da518012816427c79230b910bdf63afe9bd0cc3abc3`.
Fresh authenticated metadata confirmed the identity and unexpired status. The
user separately reported exact bytes, CRC and all three payload checks verified
in another environment. The recovered original and new normal local attempts
both retained zero bytes and a Forbidden marker. Escalation was requested but
has no completed result at this record. Therefore local ZIP verification and
installation remain NOT RUN. A source-built package is a different evidence
class and is never substituted as the downloaded artifact.

The artifact contains the application wheel, source distribution, the Batch 49
README and `SHA256SUMS`. It contains no Python dependency wheelhouse,
QEMU/GDB/Icarus binaries or standalone desktop installer. Check both the outer
ZIP identity and the inner inventory before installation. A matching checksum
does not establish publisher authenticity, runtime qualification or complete
dependency provenance. Review any archive paths before extraction; use a fresh
directory and refuse overwrites, aliases, links and unexpected entries.

Required, already reviewed prerequisites:

- Python **3.11+**, `pip`, `venv`, and `pyelftools>=0.32,<1` for the CLI.
- **PySide6==6.11.1** and its matching Qt/Shiboken dependencies for the GUI,
  plus the Linux Qt host libraries listed in the
  [current source-install instructions](../../README.md#install-and-launch).
- Trusted `qemu-system-arm` and `qemu-system-riscv32`; GDB capable of ARM and
  RV32 remote debugging, embedded Python and `hashlib`; `iverilog` and `vvp`.
- A real Linux desktop or WSLg session for interactive acceptance. WSLg is
  distinct from native Windows execution and from offscreen Qt automation.

No ARM/RV32 compiler is needed for the bundled images. Compiler-dependent
developer regressions have additional requirements. Tool presence/version text
alone does not admit execution: preserve the existing capability, platform,
hash and process-supervision checks.

## Current offline installation route

The [Batch 1 installation record](install.md) is historical and retains its
original no-GUI scope. For the current three-backend source workflow, use the
[project overview](../../README.md#install-and-launch),
[Batch 52 onboarding guide](batch52-linux-onboarding.md) and the exact-artifact
procedure here. No historical result is rewritten by this navigation correction.

After separately obtaining and verifying the artifact, use a fresh private
directory outside the repository, existing projects, archives and backups. The
following is an **operator procedure, not a claim that it ran**. Replace the
absolute paths with developer-controlled paths. The reviewed offline dependency
wheelhouse and pinned, hash-complete dependency lock are prerequisites; they are
not provided by the demo ZIP. The lock must use local wheel requirements, without
URL/VCS/editable entries, nested requirement files or additional repository
options. Include the desktop dependencies when GUI testing is intended. Review
the trusted Python/pip installation as well; these flags are not network isolation.

```sh
(
set -eu
unset PYTHONPATH PYTHONHOME
unset PIP_INDEX_URL PIP_EXTRA_INDEX_URL PIP_FIND_LINKS PIP_TRUSTED_HOST
unset PIP_REQUIREMENT PIP_CONSTRAINT PIP_BUILD_CONSTRAINT PIP_LOG
export PYTHONDONTWRITEBYTECODE=1
export PIP_CONFIG_FILE=/dev/null PIP_DISABLE_PIP_VERSION_CHECK=1
artifact_dir=/ABS/VERIFIED_DEMO_FILES
wheelhouse=/ABS/REVIEWED_DEPENDENCY_WHEELHOUSE
dependency_lock=/ABS/REVIEWED_DEPENDENCY_LOCK.txt
test -d "$artifact_dir"
test -d "$wheelhouse"
test -r "$dependency_lock"
(cd "$artifact_dir" && sha256sum --check SHA256SUMS)
acceptance_root=$(mktemp -d "$HOME/firmavex-linux-acceptance.XXXXXX")
python3 -m venv "$acceptance_root/venv"
acceptance_python="$acceptance_root/venv/bin/python"
"$acceptance_python" -m pip install --no-index --find-links "$wheelhouse" \
  --only-binary=:all: --require-hashes -r "$dependency_lock"
"$acceptance_python" -m pip install --no-index --no-deps --no-compile \
  "$artifact_dir/firmavex_desktop-0.3.0.dev2-py3-none-any.whl"
"$acceptance_python" -m pip check
cd "$acceptance_root"
"$acceptance_python" -I -B -c \
  'import firmavex; print(firmavex.__version__, firmavex.__file__)'
"$acceptance_root/venv/bin/firmavex-demo" preflight
"$acceptance_root/venv/bin/firmavex-demo" run --output "$acceptance_root/demo"
"$acceptance_root/venv/bin/firmavex-demo" verify "$acceptance_root/demo"
printf 'Retain acceptance files: %s\n' "$acceptance_root"
)
```

The procedure clears inherited repository/requirement options and disables pip
configuration files: `--no-index` alone does not ignore a configured remote
`find-links`. With the reviewed local-only lock above, it requires no dependency
downloads. Installation still
executes the trusted Python packaging tools, and runtime preflight launches
bounded probes of already trusted tools. It is not a no-execution archive review.
QEMU/GDB communication uses localhost; offline-first does not imply network
isolation or a tested physical network disconnection.

An existing dedicated, reviewed Python environment is another supported operator
route, as described in the artifact README. A fresh venv created with
`--system-site-packages` can inherit already installed **system** dependencies;
it is not a clean dependency environment or clean OS. Invoking `venv` from an
unrelated virtual environment does not establish that its packages are inherited.
Record actual import origins and versions, and stop if prerequisites are absent.
Do not silently download missing dependencies or replace an existing user's
FIRMAVEX installation to complete this trial.

## Trusted cases and retained outcomes

The existing six-case demonstration is fixed; no experimental or research setting
is changed by acceptance. All six actual source-built installed-CLI observations
matched these expected values. They are not observations from a downloaded ZIP:

| Case | Expected result | Required measurement class |
|---|---|---|
| ARM Cortex-M3 `(2, 1)` | `configured_failure_observed` | `real_firmware`; one charged evaluator attempt |
| ARM Cortex-M3 `(2, 0)` | `configured_failure_not_observed` | `real_firmware`; one charged evaluator attempt |
| RV32 `(2, 1)` | `triggered` | `real_firmware` |
| RV32 `(2, 0)` | `passed` | `real_firmware` |
| Trusted HDL counter | `passed`, exactly one valid verdict, waveform retained | `real_simulation` |
| Trusted missing-verdict HDL | `invalid_output`, waveform retained | `real_simulation` |

ARM uses QEMU `mps2-an385` and its unchanged 4 MiB Flash/RAM configuration.
RV32 uses the existing `virt` contract. HDL simulation is not firmware fuzzing or
physical FPGA testing. An intentionally invalid HDL verdict can be an expected
demonstration outcome; a zero simulator exit is not sufficient proof of a pass.
Charged ARM attempts are evaluator accounting, not verified physical executions.

Retain the raw per-case records, reports, image/source identities, tool evidence
and hash inventory. Compare the actual classifications with the table without
changing expected values. Export only to fresh destinations. Reopening saved
records and read-only verification must not trigger another guest execution.

Run the [existing GUI walkthrough](batch49-offline-linux-demo.md#gui-walkthrough)
only in a real display session. Record first launch, method selection, pending
progress, cancellation, post-cancellation recovery, configuration save/reopen,
supported reproduction and export. A cancelled job requires recorded cleanup;
a disabled button or disappearing window is not cleanup evidence. Preserve failed
and partial outputs rather than rerunning them silently. A separately authorized
fresh run repeats work; the demo does not implement implicit resume.

Read-only tamper tests must use copies of the new trial archive. Preserve the
original, compare its hashes before/after verification and reject rewritten
inventories, missing/unexpected files, links and partial markers. These checks
establish observable consistency, not publisher trust or execution authenticity.
The inherited **MEDIUM concurrent-parent-replacement limitation** remains.

## Dependencies, licensing and remaining acceptance gates

FIRMAVEX declares MIT licensing. The wheel uses external Python dependencies;
the demo does not redistribute QEMU/GDB/Icarus. Exact external binary/library
identities, acquisition provenance and applicable license/source obligations
remain separate from a successful functional run. The existing
[dependency review](../../packaging/dependency-review.json) records
`public_redistribution_approved=false` and an incomplete component/source audit.
[Third-party notices](../../packaging/THIRD_PARTY_NOTICES.md) identify Python,
pyelftools, PySide/Qt/Shiboken and distribution-tool obligations. This document
does not grant redistribution clearance or imply that all Python/Qt dependencies
are bundled in the demo wheel.

Desktop acceptance remains NO-GO until all mandatory functional gates, especially
the actual interactive workflow, have retained evidence and a reviewed decision.
A successful dependency-ready CLI trial is narrower evidence and may be reported
as such. No public installer, hostile workload, arbitrary ELF/BIN, physical device,
Windows/macOS runtime or security qualification follows from it. Keep main,
draft PR #15, frozen research, original evidence, runtime pins, signing, admission
and Linux namespace policy unchanged. Without an independently reviewed second
Linux host, research replication remains NOT RUN.

## Batch 55 execution record

Recovery first checked `pwd`, scoped Git status, branch/HEAD, the original artifact
directory and a process-name snapshot. The approved worktree remained detached
at the baseline, with no initial scoped changes. The original zero-byte ZIP and
Forbidden report survived. No prior focused log or owned guest/test process was
observed. No previous passing result was inferred, and nothing was reset or
cleaned. The original checkout and protected evidence were not inspected.

Current source preflight exited 0: all three profiles ready, no guest execution,
installation or requested network acquisition by that command. Selected trusted
tools reported QEMU ARM/RV32 10.0.13, GDB 16.3 with the required capability probes,
and Icarus/vvp 12.0. The host reports Linux 6.18.64 x86-64 and Python 3.12.14.
Static selected-wrapper/native-ELF identities were captured again, but missing
package receipts keep provenance incomplete. File hashes do not establish
publisher authentication, dependency closure or wrapper-to-binary execution
binding. No new tools were installed or downloaded for regression execution.

The source-built installed-CLI wheel was 353,556 bytes, SHA-256
`97385c5cc8091f1cb041c74d781388bb006a5fe57d810e7cb550376e363ef9af`.
Its 120 installed application/namespace payload files matched the wheel bytes.
This identity was recorded while the temporary wheel existed; that temporary
path was later absent and was not reconstructed. The read-only demo archive
copy and verification record were retained separately.
The six-case archive passed strict verification, then a byte-identical read-only
copy passed with subprocess creation disabled. Original and copied bytes stayed
unchanged. Its inventory SHA-256 is
`06d7d5728f7ccf41329593adb334ef9392066495faa28b2fcd8951c0fc2a1407`.
Neither identity is the requested original GitHub ZIP identity.

The new `tests/product/test_installed_desktop.py` installs a fresh source-built
wheel target outside the checkout and copies only explicit maintained GUI tests
and helpers. Seven nested real-tool cases must pass without skips. All 51 loaded
application modules observed at the check points came from that installed target,
including the canonical research API. Workers inherit the installed application
path; this is not complete import/native-library attestation. Qt is explicitly
offscreen, and all nested data, logs, JUnit and origins are retained together.

Test-draft review fixed unsafe group signalling after a leader was reaped and
preserved control-flow exceptions when ownership polling fails. A synthetic
reproducer initially propagated `OSError` instead of the original
`KeyboardInterrupt`; regression tests now require the correct exception object
and no signal when ownership is uncertain. Missing required GUI dependencies fail
instead of silently skipping. No existing application defect was established.

Independent review also demonstrated that pip `--no-index` can retain configured
remote `find-links`. The procedure above now disables configuration files and
clears inherited repository/requirement options. A synthetic parse-only check
confirmed the mitigation without networking or installation.

Completed selections use the existing reviewed tool environment, offscreen Qt,
`FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1` and
`python -B -m pytest -q -ra -p no:cacheprovider`:

| Selection | Actual result |
|---|---|
| `test_offline_demo.py`, `test_offline_demo_integration.py`, desktop Batch 47/48 real cases, `test_real_universal.py`, Batch 52 setup/context | 111 passed, zero failures/errors/skips/deselections, 84.10 s |
| `tests/product/test_installed_desktop.py` | 11 passed, zero failures/errors/skips/deselections, 29.10 s |
| Nested installed-GUI cases | 7 passed, zero failures/errors/skips; summed case time 26.823 s; overlaps existing cases |
| Complete `python -B -m pytest -q -ra -p no:cacheprovider` | 5,343 passed, 22 skipped, zero failures/errors/deselections; exit 0; 424.83 s |
| Final packaging and CI-input regression selection | 17 passed, zero failures/errors/skips/deselections; exit 0; 5.78 s |

Counts overlap. Skips require native Windows/NTFS or macOS behavior, explicit
candidate workflows, or namespace admission unavailable in this container. They
are not silent substitutions for the mandatory real-tool regressions.

An additional actual installed-source-wheel preflight with an empty child PATH
returned exit 1, all profiles blocked, no guest execution/installation/network
request. Existing-environment `pip --no-cache-dir check` exited 0 with no broken
requirements; this is not a fresh dependency environment. The initial check
warned about an unwritable cache; the explicit no-cache invocation avoided it
without changing permissions.

After the regressions, a process-name/state snapshot found no QEMU, GDB, Icarus,
ivl or vvp process. It also observed 205 Git, three Python and one gpg-agent zombie
processes elsewhere in the container. Their attribution was not established and
they were not forcibly cleared. Per-run cleanup assertions passed, but neither
that snapshot nor those assertions establish a clean host-wide process tree or
hostile-workload containment. This observation remains an acceptance limitation.

AST (two changed test files), Bash-procedure syntax, 202 local documentation
links/anchors, ledger classifications, preservation of the historical installation
page and tracked/untracked whitespace checks passed. Actionlint is unavailable
and NOT RUN. Exact-revision publication CI is tracked in Issue #18 only when
completed; it is not inferred from the green baseline.

Retained evidence is under `/workspace/firmavex-batch55-validation-ndozhztk/`;
acquisition records remain under
`/workspace/firmavex-batch55-artifact-wj8fggx8/`. Raw new test archives are outside
Git; the published ledger omits private local paths. Historical source and earlier
review-test logs remain distinct. Final publication/CI evidence is tracked in
Issue #18, without treating the green Batch 54 baseline as Batch 55 verification.
