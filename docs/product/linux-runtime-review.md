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

## Compact Linux trial

On 31 December 2026 the [Ubuntu container comparison](../../STATUS.md)
used the same verified older application wheel and the same host libraries.
The compact path uses the three unchanged rows in
[linux-essentials.lock](../../packaging/linux-essentials.lock). It omits the
PySide6 metapackage and Addons. The full test environment still provides
Qt PDF to independently read exports.

| Measurement | Full Qt | Essentials |
| --- | ---: | ---: |
| Dependency wheel bytes | 256,017,261 | 80,381,935 |
| Venv bytes after demo, `du -sb` | 686,581,334 | 253,464,306 |
| Median elapsed smoke check, ms | 453.00 | 568.09 |
| Median peak child RSS, KiB | 83,868 | 83,504 |

Three alternating runs per installation used `QT_QPA_PLATFORM=offscreen
firmavex-desktop --smoke-test`, a monotonic timer and Linux `wait4`.
Times include the timed close. The smaller install saves space. These
samples show no speed improvement or reliable memory benefit.

The five downloaded Linux wheels matched the digests of their exact files
in PyPI version metadata. None was yanked and those five responses listed
no advisory IDs. This limited check excludes embedded libraries and OS
packages. By archive name, Essentials contained 261 shared objects, including
86 in plugin directories, and Shiboken contained two. Neither wheel had
a filename containing LICENSE, COPYING or NOTICE. Review actual content
and obligations before any bundling.

The ten Construct Python files in the pyelftools wheel matched the PyPI
0.33 source archive (SHA-256
`660d82dcbeb8e83d1702bd97f223f761625da06111c0cc988eac6b8ab0c1b61f`).
That archive also lacks the referenced separate Construct license. Direct
access to the upstream tag returned HTTP 403 here.

### Construct attribution checked on 2027-01-01 and 2027-01-02

A separate APT cache with signed Debian unstable metadata supplied
`python3-pyelftools_0.33-1_all.deb` without installing it. Debian attributes
Construct to Tomer Filiba and Corbin Simpson under MIT.
The [notice](../../packaging/licenses/Construct-MIT.txt) preserves its
attribution and terms. The app wheel and source distribution carry the
notice and pyelftools license. The frozen distribution spec collects the
same files. This comparison applies only to these inputs.

| Input | SHA-256 |
| --- | --- |
| PyPI pyelftools 0.33 wheel | `f215ad5f47d3f1373a21496a6c9e0707c622840d0622f23ff7ce08678b020036` |
| Debian binary package | `15ad64b438ec47db5878aea65e814c9ee40110e7d961320b7f5e3a239cb9577f` |
| Debian copyright file | `c1ba49df3eae8cb9f8f4bb2799834580ec08298c9686d83717800194769ce4c2` |
| Construct file list with hashes | `24de970a3b4a2a52c04acbf2029115f45ce5149aa4edac340e2e1a752db8e0d9` |

To repeat, verify both package hashes, unpack the Debian archive with
`dpkg-deb -x` and compare the wheel against `usr/lib/python3/dist-packages`.
Both contained the same ten paths and identical bytes. From each package
root, run `find elftools/construct -type f -name '*.py' -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum`.
Compare the notice with the Construct stanza and MIT terms in
`usr/share/doc/python3-pyelftools/copyright`. The Debian attribution was an initial cross-check.

On 2027-01-02 the Debian archive's signed source index provided an
independent route to the original upstream source. In an empty directory
with the signed Debian unstable source index enabled, run
`apt-get source --only-source --download-only python-pyelftools=0.33-1`.
Check the following digests before comparing the source with the wheel.

| Input | SHA-256 |
| --- | --- |
| `python-pyelftools_0.33.orig.tar.gz` | `5507d69b42ac7211e5db57b42f427376b2cf3e3ab9a72b9239f4fc243566869d` |
| `pyelftools-0.33/elftools/construct/LICENSE` | `f8d0c347a0dcc6ebe1671640dfae8d2411b6ded892e06a6764f8208b218b2af4` |

All ten Construct Python modules matched the wheel by name and bytes,
including the same sorted manifest digest above. The included notice
is now a byte-for-byte copy from the original source archive. This
resolves the missing notice for the checked 0.33 dependency only.
Repeat this comparison on upgrades.

## Installed wheel inventory

The Linux Product job uses the application wheel and lock from the fresh
installation to rebuild the setup archive in memory. Its SHA-256 must match
the downloaded installer from the same job. A separate
`firmavex-linux-inventory-<revision>` artifact contains the inventory JSON.
Use the JSON digest from the run summary, separate from either ZIP digest.

To reproduce on Linux, use the same reviewed checkout, Python major/minor
and compression environment as the build. From a build venv with
`packaging`, set `trial` to the new private directory and `WHEELHOUSE` to
the directory with the three exact downloaded dependency wheels. Use the
full merge revision and installer file digest from the trusted job.

```bash
python -B -m tools.linux_trial_inventory --trial "$trial" \
    --wheelhouse "$WHEELHOUSE" --revision "$revision" --setup-sha256 "$setup_sha"
```

The check parses the dependency archives only after matching their outer
hashes to the compact lock. Each non-RECORD wheel member needs a matching
RECORD size, SHA-256 and installed file. For the relocated pyelftools
script it also accounts for pip replacing the interpreter line. The
report lists ELF files by content, including helpers without extensions,
and notice candidates by filename or distribution license directory.

The job runs this check before launching the installed demo and again
after exporting the reports. Both inventories must match byte for byte.
To repeat the comparison, redirect the two command outputs to separate
files and run `cmp before.json after.json`. Use a fresh private trial
with no concurrent writers.

In directories containing wheel payloads and their parents below
`site-packages`, an extra plugin, helper, module or directory fails the
audit. The only optional entries are a package's top-level
`.dist-info/{RECORD,INSTALLER,REQUESTED,direct_url.json}` and
`__pycache__` entries for installed Python sources with the current
interpreter tag and default optimization. The audit checks the types of
these generated entries and rejects links. It does not authenticate
their contents. Unrelated trees in `site-packages`, generated launchers,
the interpreter and host tools remain outside this check. A matching
inventory does not grant approval.

On 2027-01-02 the three compact dependency wheels matched the exact
filename and digest in each PyPI version response. None was yanked and
the responses listed no advisory IDs. This excludes embedded libraries.
The local 6.11.1 Essentials wheel contained 277 ELF files, of which 86
were under plugin directories. The 16 additional files beyond the earlier
shared-object count were 14 programs and two object files. Shiboken had
two ELF files. Neither wheel contained a separate notice file. The app
includes [Qt dependency information](../../packaging/licenses/Qt-trial-notices.txt)
and the existing GNU LGPLv3 and GPLv3 reference texts. The official Qt
source endpoint returned HTTP 403 from this environment. Exact module
notices, corresponding sources and their obligations remain under review.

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
  entry for it. Retain the separately verified upstream notice above.
- Complete the exact artifact's dependency inventory, advisory review,
  interpreter and frozen bootloader review if included, and signing decision.
  No vulnerability scan or full transitive audit was performed here. Keep
  [redistribution approval](../../packaging/dependency-review.json) false
  pending clearance. Follow the [trusted-workload policy](../security/execution-threat-model.md)
  and [release gates](release-policy.md).
