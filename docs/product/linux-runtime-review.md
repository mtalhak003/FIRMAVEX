# Linux runtime and redistribution review

On 2026-12-26 the prepared Debian 13 x86-64 environment used CPython 3.12.14.
All three [demo preflight](linux-beta-acceptance.md) profiles reported ready.
The checks ran trusted host programs. They dispatched no firmware and installed
no software. **Public redistribution remains blocked.** The demo needs external
runtimes and Python dependencies. A fresh machine and a bundled installer still
need separate acceptance.

## Repeat the checks

From the reviewed checkout with the desktop environment and trusted tools
already available, run the following offline.

```sh
python -m pip check
python -B -m tools.check_build_inputs --lock packaging/linux-desktop-requirements.lock
python -B -m firmavex.product.offline_demo preflight
```

Require exit zero and a ready result for every profile. Review the selected
paths locally. Redact personal paths before sharing. The lock check compares
versions only. Use the [hash-checked wheel installation](linux-beta-acceptance.md#install-into-a-new-environment)
to verify the actual dependency archives.

- ARM requires QEMU `mps2-an385` and GDB with ARM, embedded Python and
  `hashlib`. The [ARM locator](../../firmavex/product/tools.py) uses explicit
  tool selections, then managed tools, then host discovery.
- RV32 requires QEMU `virt` and GDB with RV32 and the same Python capability.
  Debian 13's `qemu-system-misc` depends on `qemu-system-riscv` and
  `qemu-system-s390x`. For RV32 alone, install `qemu-system-riscv` directly
  alongside `gdb-multiarch`. Package names vary by distribution.
- Icarus requires both `iverilog` and `vvp`. Their version probes cannot
  establish that all subtools and plugins work. Use the six trusted demo
  cases to check actual execution.
- The [RV32 and Icarus locator](../../firmavex/backends/tools.py) checks
  administrator-selected directories (`FIRMAVEX_BACKEND_RUNTIME_DIRS`),
  inventoried managed tools and then host discovery. On Linux, all three
  profiles ignore empty and relative PATH entries for implicit executable
  selection. Only use trusted absolute directories, libraries and plugins.
  This does not sanitize the environment inherited by external programs.

## Observed package identities

The local review verified both cached Debian InRelease signatures with
`sqv` and the Debian archive keyring. It checked distribution names, dates,
security metadata validity and SHA-256 of the two amd64 main package indexes
(trixie dated 2026-11-21 and trixie-security dated 2026-12-24). The following
four package archives matched their trixie index digests. All five selected
executable hashes matched the corresponding files inside those archives.
These are observations for this host, not required hashes for other hosts.

| Debian package and version | Executable | Executable SHA-256 |
| --- | --- | --- |
| qemu-system-arm 1:10.0.13+ds-0+deb13u1 | qemu-system-arm | `0dfd6c04c472cf2e6478092caf090a963a6e9ae354ffe39cfc309966430c093e` |
| qemu-system-riscv 1:10.0.13+ds-0+deb13u1 | qemu-system-riscv32 | `9f4d87b836f8198661e7053987bb9eb4651209858869929584f82bb2ec624406` |
| gdb-multiarch 16.3-1 | gdb-multiarch | `ab0fd7ce65808cd681877f7fd8ab3a1039b4119ba52dd87e0052da3c63fbe7cf` |
| iverilog 12.0-2+b1 | iverilog | `99633b21371b5fc6ddc3156c9402c10e2915a94feb99ddc5eb01ba8f02758462` |
| iverilog 12.0-2+b1 | vvp | `dc287630d71c187dcf258a9d3c7d4aa77d2c3c2c4c7515debe91d000ea40c1df` |

All five separately obtained wheels matched SHA-256 entries in the
[desktop lock](../../packaging/linux-desktop-requirements.lock) and the
installed versions matched. The downloads totaled 256,017,261 bytes, including
175,063,224 for PySide6 Addons alone. This figure excludes the application,
interpreter, external tools and host libraries.

## Open review items

- Debian copyright files describe QEMU as GPL v2 overall, GDB primarily
  GPL-3+ and Icarus primarily GPL-2+. Individual files have additional terms.
  Before bundling, inventory the exact executables, support data, patches,
  subtools, plugins and linked libraries. Retain applicable notices and
  establish corresponding-source delivery for the exact binaries.
- PySide6, Essentials, Addons and shiboken6 6.11.1 wheel metadata lists
  LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only. Review each actual Qt module,
  plugin and bundled library, applicable notices, replacement rights and source
  obligations. Pyelftools 0.33's license matches the
  [included copy](../../packaging/licenses/pyelftools-LICENSE) but refers to
  Construct. The wheel contains Construct code without a separate LICENSE
  entry for it. Obtain and verify the applicable upstream notice before shipping.
- Complete the exact artifact's dependency inventory, advisory review,
  interpreter and frozen bootloader review if included, and signing decision.
  No vulnerability scan or full transitive audit was performed here. Keep
  [redistribution approval](../../packaging/dependency-review.json) false
  pending clearance. Follow the [trusted-workload policy](../security/execution-threat-model.md)
  and [release gates](release-policy.md).
