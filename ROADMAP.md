# FIRMAVEX Beta 0.1 roadmap

The first release is a lightweight desktop application for beginners running
trusted examples. Start with Linux x86-64 and the existing ARM Cortex-M3,
RV32 and Icarus Verilog profiles. Keep offline use possible. Maintain existing
platform tests and state the support matrix from actual evidence. Defer new
architectures, mobile, web and other nonessential features until after launch.

| Batch | Approved scope | Evidence needed to close |
| --- | --- | --- |
| 56.2 | Resolve the GUI freeze and add regression tests | Reproduce the blocking behavior, fix it, cover modal restore, cancellation, close and reuse. Confirm the original incident in an interactive session. |
| 57 | Interactive Linux acceptance | Record operator, desktop, scaling, revision and the results of [the walkthrough](docs/product/linux-beta-acceptance.md#desktop-retest), including recovery and navigation. |
| 58 | Clean-machine installation and uninstallation | Verify a downloaded artifact, install on a fresh system, run and verify the examples offline, remove the trial application and show user data is intact. |
| 59 | Integrated QEMU, GDB and Icarus runtime setup | Detect and validate each required runtime, explain missing tools, exercise setup and the three examples on a clean host. Establish distribution rights before bundling. |
| 60 | Beginner tutorial, example projects and repeat testing | A novice can skip, replay or follow setup, observe each example, understand outcomes, reproduce and reopen results. |
| 61 | Downloadable, shareable HTML and PDF reports | Check saved results against offline reports, protect private paths and logs, handle cancellation, invalid input and write failures. |
| 62 | Portable project and evidence sharing | Test a versioned round trip, compatibility and rejection of unsafe, altered or incomplete input. Opening shared content must never execute a target. |
| 63 | Performance and memory optimization | Record baseline and comparison for startup, memory, responsiveness and package size on representative hardware. Preserve safety checks. |
| 64 | Security, licensing and dependency review | Review threat model, pinned inputs, component inventory, licenses, source obligations, vulnerabilities and distribution integrity. Resolve blockers before redistribution. |
| 65 | Prepare Beta 0.1 release candidate | Identify one immutable build and its digest. Record green required CI, test and acceptance evidence, known limitations, rollback and release notes. |
| 66 | Final acceptance and release | Review that same candidate and obtain the owner's explicit approval before any publication. No release is currently authorized. |

Use [STATUS.md](STATUS.md) to resume. A blocked operator check does not block
independent work. A simulated or scripted check cannot certify a physical host.
Continue to protect private data, frozen research evidence and existing security
policies. Keep the product's package version separate from the beta milestone.
