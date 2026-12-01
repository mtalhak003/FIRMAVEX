# Batch 51 — Bounded Ubuntu dependency retries

Date: **2026-12-01, Asia/Karachi**. Development baseline:
`2be61fc119780787adf9dafba91f4d32657f4003`.

## Failure and scope

The [previous product run](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46423394048),
[real-Ubuntu job](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46423394048/job/141864044469),
failed during **Install actual ARM, RV32 and HDL tools**, with apt exit 100,
before FIRMAVEX tests. The user supplied the precise retained-log finding:
`security.ubuntu.com` returned HTTP **503 Service Unavailable** for
`gdb-multiarch`, `binutils-arm-none-eabi` and `gcc-arm-none-eabi`. That repository
download failure is separate from a firmware, evaluator or test assertion failure.
Evidence retrieval limitations are recorded below; an inaccessible original log
is not reconstructed from annotations or simulated output.

The read-only `gh run view 46423394048 --repo mtalhak003/FIRMAVEX --job
141864044469 --log-failed` request returned exit 1 / GitHub job API `Forbidden`.
An escalated retry did not complete and yielded no raw log. The precise HTTP 503
diagnosis remains attributed to the user; independent source review confirmed
the original apt commands with no explicit retry settings and required packages/flags.

Only that installation step in `.github/workflows/product.yml` changes. The
platform matrix, original package list, 25-minute job budget, test selections,
action pins and mandatory `FIRMAVEX_REQUIRE_RUNTIME=1` /
`FIRMAVEX_REQUIRE_BACKENDS=1` remain unchanged. Other installer/qualification
workflows are not silently patched or declared healthy by this change.

## Retry contract

- Each `apt-get update` / `install` operation admits at most **three attempts**.
- Only exit **100** is retried, with **5 seconds** then **10 seconds** of backoff.
  That code includes permanent apt errors; it is not a transient-error detector.
- Success returns zero. Exhaustion returns the actual last apt status. Other
  failures, including cancellation-style 130/143 statuses, return immediately.
- A failed/interrupted backoff returns its own status without another attempt.
- `Acquire::Retries=0` prevents nested apt retries; HTTP and HTTPS I/O timeouts
  are 30 seconds. A **six-minute GitHub step timeout** bounds the orchestration;
  I/O limits alone do not bound all package downloads or installation work.
- Explicit Bash execution preserves GitHub's `-e -o pipefail` behavior. Update
  and install remain separate top-level calls: failed update never admits install,
  and failed install cannot admit downstream tests.

No `--fix-missing`, unauthenticated packages, ignored exit status, missing-tool
substitution, `continue-on-error`, runtime promotion or security-policy relaxation
is introduced. Publisher/signature requirements and production admission remain
unchanged. No QEMU/GDB version is qualified by a recovered package download.

## Regression design and local evidence

`tests/product/test_ci_apt.py` executes the **committed workflow shell block**,
with `sudo` and `sleep` replaced by Bash functions. It performs no apt invocation,
network download, privilege escalation or real delay. Twenty-five cases check
unchanged dependencies/options, immediate success, recovery after exit 100,
update/install exhaustion, no install after failed update, non-100 statuses,
cancelled backoff and final failure propagation. The execution cases are Linux-
specific; the static contract is portable. These are synthetic CI-orchestration
checks, not a reproduction of Ubuntu's HTTP outage or native Windows evidence.

The existing build-input test now recognizes the helper's install call while
retaining its dependency and authentication assertions. No existing check is
removed. An independent read-only review found no blocking issue.

Focused command:

```sh
PYTHONDONTWRITEBYTECODE=1 python -B -m pytest -q -ra -p no:cacheprovider \
  tests/product/test_ci_apt.py tests/product/test_build_inputs.py
```

Actual local result: **35 passed, 0.22 seconds**, zero failures/errors/skips/
deselections. Independent review ran the same selection: **35 passed, 0.20
seconds**; these overlapping counts are not additive. Python AST, workflow YAML,
Bash syntax, mandatory runtime flags and whitespace checks passed. Actionlint
and PowerShell are unavailable and were not run.

The actual host is Debian Linux x86-64/Python 3.12.14 with existing PySide6 6.11.1.
Retained developer tools probe as QEMU ARM/RV32 10.0.13, GDB 16.3 with embedded
Python 3.13.5/`hashlib` and both target architectures, ARM/RV GCC 14.2.1/14.2.0,
and Icarus/vvp 12.0. Previous temporary authenticated provenance files did not
survive the environment refresh. Current versions/capabilities and identities
were recorded separately; they are **not fresh publisher authentication** or
complete dependency closure. A fresh private GDB data copy excludes 18 existing
bytecode caches and preserves all original files. No tools were downloaded or
installed for this validation.

Broader commands, using that existing trusted tool environment and
`PYTHONDONTWRITEBYTECODE=1`:

```sh
QT_QPA_PLATFORM=offscreen FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 \
  python -B -m pytest -q -ra -p no:cacheprovider \
  tests/product tests/backends tests/desktop
FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 \
  python -B -m pytest -q -ra -p no:cacheprovider tests \
  --ignore=tests/product --ignore=tests/backends --ignore=tests/desktop
```

| Actual selection | Result |
|---|---|
| Product/backend/desktop, including actual trusted guest and HDL tests | **3,545 passed, 22 skipped**, 206.81 s |
| Complementary research regressions | **1,371 passed**, 171.44 s |

Together these partition every test directory: **4,916 passed, 22 skipped**,
zero failures/errors/deselections. Focused/reviewer counts overlap and are not
added. Skips require native Windows/NTFS, a macOS alias, explicit candidate
workflows, or unavailable UID-map namespace admission (`Read-only file system`).
No missing real-tool dependency was silently skipped under the required flags.
This is regression validation, not a controlled campaign or native Windows test.

## Observed automatic CI on the implementation commit

The normal fast-forward push published
[`10330ede2068a92250b160b65f554942566bad11`](https://github.com/mtalhak003/FIRMAVEX/commit/10330ede2068a92250b160b65f554942566bad11).
Its exact-revision
[Product desktop and engine run 46625148189](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46625148189)
completed with **7/7 jobs passed**, observed on 2026-12-01:

- Ubuntu, Windows and macOS platform-regression jobs passed on Python 3.11/3.12
  (six jobs). Their host/UI tests are not native firmware qualification.
- The [real-Ubuntu job 142564787688](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46625148189/job/142564787688)
  passed dependency installation in 45 seconds, environment setup and tool checks,
  actual product/desktop tests, research regressions, the installed CLI demo, and
  the offline package build/checksum/upload steps. Those steps ran, rather than
  being skipped after dependency failure.

These are independently observed public CI job/step conclusions. Original raw
pytest/JUnit accounting and apt retry warnings were not retrieved. No CI test
totals or live retry count are invented, and no claim is made that the earlier
HTTP 503 outage recurred or that a retry caused this run's success. Synthetic
tests separately establish the bounded retry and failure-propagation behavior.
Other runtime, installer and isolation qualification workflows retain their own
requirements; this 7/7 product result is not release or sandbox qualification.

At that same revision, the separate
[aggregate isolation run 46625148317](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46625148317)
failed with recorded `RTM_NEWADDR: Operation not permitted` and cleanup, and
[installer run 46625148249](https://github.com/mtalhak003/FIRMAVEX/actions/runs/46625148249)
failed at the required Windows checksum-qualified runtime gate. Release,
distribution, beta and unified qualification runs were cancelled; public
annotations include unsupported `macos-14-arm64-us-default` and Windows profile
rejection. No all-workflow-green, runtime approval or resolved isolation claim
follows from the product result.

## Publication and remaining boundaries

At preflight, remote development matched the stated baseline and the inspected
worktree was clean. It remains the existing detached development worktree; normal
publication targets `product/desktop-batch11` explicitly, without resetting or
switching another checkout. Remote `main` independently advanced to
`0088cecb6dffe819c0274d397fafd8a6cc2bdbdc` through PR #13, carrying the prior
research-report repair. This batch neither performs that merge nor changes main.
Main has the research reporting workflow, not this product/runtime workflow;
there is no useful standalone main PR for this narrowly scoped product CI repair.

The observed 7/7 result above applies to the implementation commit, not a later
untested revision. Subsequent documentation-only publication has separate CI;
its result must not be inferred from this one. No manual CI dispatch, release or
qualification is performed. Windows runtime identities,
signing/consumer acceptance, fail-closed namespace isolation, and the inherited
MEDIUM hostile-parent-replacement limitation remain separate unresolved gates.
Frozen research, runtime pins, admission, protected/original evidence and the
other checkout are untouched.
