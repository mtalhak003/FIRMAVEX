"""Verify a Linux demo ZIP against an independently obtained Actions digest.

No extraction, installation or tool execution. This checks the package shape
and byte identities, not the identity of a publisher or the safety of its code.
Use stable files in a private directory outside the source checkout.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zipfile
import zlib

from firmavex import __version__
from firmavex.backends.security import bounded_reads
from tools import artifact_member_integrity as integrity
from tools.windows_runtime_preflight import _lexical_path, _sha


# Order matters: the product workflow uses sha256sum -- *.whl *.tar.gz README.md.
PAYLOADS = (f'firmavex_desktop-{__version__}-py3-none-any.whl',
            f'firmavex_desktop-{__version__}.tar.gz', 'README.md')


def _check_members(data):
    count, _ = integrity._directory(data)
    if count != len(PAYLOADS) + 1:
        raise integrity.IntegrityError('inventory_mismatch')
    members = integrity._members(data, None)
    if set(members) != {*PAYLOADS, 'SHA256SUMS'}:
        raise integrity.IntegrityError('inventory_mismatch')
    if not all(members[name]['size_bytes'] for name in PAYLOADS):
        raise integrity.IntegrityError('empty_payload')
    # Compare with the exact CI output. Never interpret archive-supplied
    # strings as paths, and reject aliases, omitted rows and extra lines.
    expected = ''.join(f"{members[name]['sha256']}  {name}\n" for name in PAYLOADS).encode('ascii')
    if members['SHA256SUMS'] != {'size_bytes': len(expected), 'sha256': hashlib.sha256(expected).hexdigest()}:
        raise integrity.IntegrityError('checksums_mismatch')
    return members


def verify(archive, *, expected_sha256):
    report, _ = _verify_snapshot(archive, expected_sha256=expected_sha256)
    return report


def _verify_snapshot(archive, *, expected_sha256):
    """Return the checked bytes so installation never needs to reopen the path."""
    report = {'schema_version': 1, 'kind': 'firmavex_linux_demo_integrity',
              'status': 'blocked', 'read_only': True, 'publisher_authenticated': False,
              'installation_tested': False, 'production_qualified': False}
    code = 'invalid_archive_digest'
    try:
        pin = _sha(expected_sha256)
        code = 'unsafe_archive_path'
        if not isinstance(archive, (str, Path)):
            raise ValueError(code)
        path = _lexical_path(str(archive), Path.cwd())
        maximum = integrity.MAX_ARCHIVE
        with bounded_reads(4 * maximum + 8, calls=2):
            code = 'unreadable_or_changed_archive'
            data, before = integrity._snapshot(path, maximum, None)
            if hashlib.sha256(data).hexdigest() != pin:
                raise integrity.IntegrityError('archive_digest_mismatch')
            code = 'malformed_archive'
            members = _check_members(data)
            code = 'unreadable_or_changed_archive'
            final, after = integrity._snapshot(path, maximum, None)
            if before != after or final != data:
                raise integrity.IntegrityError('archive_changed')
        report.update(status='integrity_matched', archive_sha256=pin, size_bytes=len(data),
                      members=members, all_member_crc_checked=True)
        return report, data
    except integrity.IntegrityError as error:
        report['failure'] = str(error)
    except (OSError, ValueError, TypeError, KeyError, OverflowError, struct.error,
            zipfile.BadZipFile, NotImplementedError, zlib.error):
        report['failure'] = code
    return report, None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--archive', required=True)
    parser.add_argument('--archive-sha256', required=True, help='Independent lowercase SHA-256 of the ZIP')
    args = parser.parse_args(argv)
    result = verify(args.archive, expected_sha256=args.archive_sha256)
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'integrity_matched' else 2


if __name__ == '__main__':
    raise SystemExit(main())
