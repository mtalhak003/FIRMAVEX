"""Offline first-run guidance; descriptive, never runtime qualification."""


def instructions(host):
    system, arch = host.get('os'), host.get('arch')
    common = ('The built-in firmware examples need no cross-compiler. '
              'Check runtime after installation or repair. A capability check does not execute a target. '
              'Keep projects and results in your own folder outside the application/runtime directories. '
              'After dependencies are installed, local testing needs no account or internet connection.')
    if system == 'windows' and arch == 'x86_64':
        platform = ('Windows x64: choose Install / repair runtime and authorize the direct MSYS2 publisher download. '
                    'If inventory verification fails, inspect generations and roll back to a verified generation, '
                    'or repair using the publisher. Never disable signature checks. Downloads require internet.')
    elif system == 'linux' and arch == 'x86_64':
        platform = ('Ubuntu 24.04 x64: the portable archive does not install runtimes. '
                    'To install all example tools from Ubuntu, run this in a terminal:\n'
                    'sudo apt install qemu-system-arm qemu-system-misc gdb-multiarch iverilog\n'
                    'For ARM choose Check existing runtime. For RV32 or Verilog choose '
                    'Check runtime readiness in the selected workspace. '
                    'Automatic vendor download in this wizard is Windows-only.')
    elif system == 'macos':
        platform = ('macOS Apple Silicon: desktop preview only. Unified native execution is unsupported '
                    'because memory-resource admission fails. Installing tools cannot remove this restriction. '
                    'Do not bypass resource controls. The application is unsigned/unnotarized.')
    else:
        platform = ('This OS/CPU combination has no native qualification. Do not infer support from '
                    'a successful tool version check. Review the supported-platform matrix.')
    return platform + '\n\n' + common
