# Batch 50 — Reproducible reporting and a focused main integration

## Scope and branch evidence

This work was performed on **2026-11-30, Asia/Karachi**. Remote `main` was
`0cd4fc8ada05a45d0b01146fc7eb36e5dff066c7`; development was
`4488081e3c21e73b5772786bc263894bbb596c79`. Their common ancestor was
`4cdedd23997aa3455585512f03bbe69b179ad887`. Git recorded seven main-only
commits and 150 development-only commits. The seven main-only commits were
documentation PR/merge history; development added the desktop, backends and
associated product infrastructure. Merging the entire development branch would
therefore be a materially different integration from this reporting repair.

An isolated branch, `integration/batch50-research-integrity`, was created from
the exact main revision. Its
[commit `383df2863b79c20fec83a97a2b37ff6cdf643dea`](https://github.com/mtalhak003/FIRMAVEX/commit/383df2863b79c20fec83a97a2b37ff6cdf643dea)
contains one reporting guard, six unit cases and a focused, independent CI
workflow. It imports no incomplete desktop/product dependencies into main.
The same guard and test file are independently applied to development; the
main-only workflow is not copied into the existing development CI.

## Demonstrated defect and behavior

`generate_failure_report()` previously began minimization when the reproduction
job returned `success=True`, even if `reproducible=False`. A completed observation
job can report all-negative or mixed predicate observations. It does not establish
that the discovered input reproduces the configured failure. Continuing could
dispatch unnecessary firmware work and populate a minimum without reproducible
discovery evidence.

The reporting layer now stops if reproduction is unsuccessful **or**
nonreproducible. It preserves the original discovery, triggering input, search
count and reproduction-attempt count. The report returns `success=False`, leaves
`minimal_triggering_input=None` and records zero minimization executions. The
successful report dictionary and minimizer arguments remain unchanged.

The six synthetic cases exercise all-negative and mixed replay observations,
successful reporting, infrastructure-failed reproduction, and propagation of the
original `KeyboardInterrupt` and `SystemExit`. They use the existing reproducer
with synthetic symbol observations and never dispatch firmware. The two original
real-report tests remain unchanged and were included in the full research suite.

This is legacy report orchestration, not a new evaluator accounting rule or
search algorithm. The frozen `ExperimentRunner`/protocol path does not call this
report generator. No corpus, predicates, ground truth, strategies, protocol,
production runtime pin/admission, signing, isolation or campaign records changed.

## Actual validation

Host: Debian 13 Linux x86-64, Python 3.12.14. Desktop regressions used PySide6
6.11.1 with offscreen Qt. The retained identities/sizes of 94 trusted tool files
were rechecked before actual regression execution. Selected tools were QEMU
ARM/RV32 10.0.13, GDB 16.3 with embedded Python 3.13.5/`hashlib`, ARM/RV GCC
14.2.1/14.2.0, and Icarus/vvp 12.0. This check does not establish complete host
library closure, repository freshness, redistribution rights or native Windows
qualification. Tool selection reused the authenticated cached environment from
the preceding Linux demonstration work.

Commands below use the existing trusted Python/tool environment and
`PYTHONDONTWRITEBYTECODE=1`; `-B` and `-p no:cacheprovider` avoid new Python/pytest
caches. Actual research tests build only their existing regression fixtures in
temporary directories, not an experimental campaign.

```sh
# Both worktrees: synthetic reporting and existing runtime-integrity checks.
python -B -m pytest -q -ra -p no:cacheprovider \
  tests/test_reporting_flow.py tests/test_runtime_integrity.py

# Isolated main-based branch: complete research suite.
python -B -m pytest -q -ra -p no:cacheprovider tests

# Development: complementary selections covering every test directory.
QT_QPA_PLATFORM=offscreen FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 \
  python -B -m pytest -q -ra -p no:cacheprovider \
  tests/product tests/backends tests/desktop
FIRMAVEX_REQUIRE_RUNTIME=1 FIRMAVEX_REQUIRE_BACKENDS=1 \
  python -B -m pytest -q -ra -p no:cacheprovider tests \
  --ignore=tests/product --ignore=tests/desktop --ignore=tests/backends
```

| Worktree and selection | Actual local result |
|---|---|
| Main, new cases against the old guard (RED) | **2 failed, 4 passed, 2 existing real-report tests deselected**, 0.06 s |
| Main, new cases after repair | **6 passed**, 0.04 s |
| Main, final reporting/runtime-integrity selection | **30 passed**, 0.16 s |
| Main, complete research suite | **1,371 passed**, 167.76 s |
| Development, initial reporting/runtime-integrity selection | **30 passed**, 0.17 s |
| Development, product/backend/desktop | **3,520 passed, 22 skipped**, 204.51 s |
| Development, complementary research suite | **1,371 passed**, 169.69 s |
| Development, final reporting/runtime-integrity/build-input selection | **40 passed**, 0.37 s |

All successful selections had zero failures/errors/deselections. The complete
main selection had no skips. Development's complementary runs total **4,891
passed, 22 skipped**; overlapping focused runs are not added. Skips require
native Windows/NTFS or macOS behavior, explicit Windows candidate workflows, or
unavailable UID-map namespace admission (`Read-only file system`). They do not
represent successful namespace isolation or native qualification. An independent
review found no blocking issue and separately ran the 30 synthetic/integrity cases.

The initial staged whitespace check caught an extra trailing blank line, but a
shell sequencing mistake still created a local unpublished commit. The blank
line was removed, the focused selection and staged checks passed, and only that
unpublished commit was replaced before the branch was pushed. No published
history was rewritten. Final syntax/YAML/whitespace checks apply to the corrected
candidate. Actionlint and PowerShell are unavailable; those tools were not run.
One YAML-contract attempt used the pytest environment, which lacks PyYAML and
raised `ModuleNotFoundError`; the same static check passed with the already
available host Python/PyYAML. No dependency was installed to conceal that limit.

The final 40-test command adds `tests/product/test_build_inputs.py` to the first
selection above. Python AST checks, byte equivalence of the owned main/development
code and test files, 175 local Markdown link targets, four full commit references,
and whitespace checks passed. These static checks do not retrieve private evidence
or establish a missing GitHub permission.

## Integration, approval and contribution visibility

[Issue #11's maintainer instruction](https://github.com/mtalhak003/FIRMAVEX/issues/11#issuecomment-7262735941)
requires a standalone validated slice, a **draft PR**, and explicit approval
before merge. No merge has been performed. Passing local or automatic branch CI
does not replace that approval or any repository-required checks.

The isolated candidate was pushed normally. Authenticated `gh pr create` and
`gh pr list` both returned `Post "https://api.github.com/graphql": Forbidden`.
Private account-email and branch-protection API reads were also unavailable;
their absence from public pages is not proof that no protections exist. No PR
URL or approval is inferred from a successful Git push. A maintainer with the
required access can open the
[focused comparison](https://github.com/mtalhak003/FIRMAVEX/compare/main...integration/batch50-research-integrity?expand=1)
as a **draft**, using the isolated branch rather than the full product branch.

The main candidate adds a read-only-permission, immutable-action-pinned workflow
for Python 3.11/3.12. Its 30 synthetic/integrity checks and retained JUnit files are
separate from the complete local real-tool suite. Automatic CI must be assessed
at the exact commit; workflow presence alone is not a passing result. No manual
workflow dispatch is performed.

Normal configured author/committer identity is
`mtalhak003 <mtalhak003@gmail.com>`. Public GitHub commit attribution maps this
identity to `mtalhak003`; private verified-email status cannot be inspected through
the blocked account API. The repository is public and its default branch is
`main`, not this development/integration branch. GitHub's
[contribution rules](https://docs.github.com/en/account-and-profile/reference/profile-contributions-reference)
and [troubleshooting guidance](https://docs.github.com/en/account-and-profile/how-tos/contribution-settings/troubleshooting-missing-contributions)
govern graph eligibility. Branch-only commits do not satisfy the default-branch
criterion. A qualifying PR/approved merge may produce contribution activity under
those rules; no calendar credit, processing time or merge is manufactured or
guaranteed. No empty or backdated commits were created.

## Remaining actions

1. Obtain the missing GitHub PR API permission or have an authorized maintainer
   create the scoped draft. Preserve the independent branch and its full diff.
2. Review exact-revision CI and repository requirements, then obtain explicit
   approval before any merge. Main remains unchanged until that separate step.
3. Keep Windows runtime provenance/consumer acceptance and Linux namespace
   qualification blockers separate. This report repair does not resolve them or
   the inherited MEDIUM hostile-parent-replacement limitation.
