"""Read-only replication preparation and record analysis, never guest admission.

The experimental engine stays in a separate frozen checkout. Operator review is
a supplied claim, not a cryptographically authenticated proof of host identity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

from . import benchmark as benchmark
from . import benchmark_records
from . import replication_records as statistics
from . import replication_provenance as provenance
from .verification import check_cancel
from firmavex.backends.security import read_bytes

SOURCE = 'ce78176b236a6cb68d2fa2992b4da86d7ada3dc6'
REFERENCE_HOST = 'batch53-debian-developer'
REFERENCE_DIGESTS = {
    'protocol.json': 'aaa3046f38880466d513615f47100deb6f60a41f14a9d8181f8c2f639be69d04',
    'context-start.json': '58b161a0e2f42c2e585cb03063c96fb00d41e592811f8ca6b29251d18c25792b',
    'result.json': 'b746e5da1a32a9d071fda7688c319c4a6d6696f472cd870ce04fa2b1d9c400ff',
    'measurements.jsonl': '7f04d351f6914ba3880e2c4a16daf7a357d51e9578a12dc7e277f96203c99807',
    'SHA256SUMS': 'a7178c03850a57f060f4526aec922351e0c0d9783fbfcadcff68f080a1ea81d3',
}
MAX_METADATA = 1024 * 1024


def _encoded(value):
    return benchmark._encoded(value)


def reference(directory, *, cancel_event=None):
    """Validate the exact published excerpt, without promoting it to an archive."""
    root = provenance.location(directory, directory=True)
    contents = {}
    for name, digest in REFERENCE_DIGESTS.items():
        check_cancel(cancel_event)
        path = provenance.location(root / name)
        data = read_bytes(path, MAX_METADATA, cancel_event=cancel_event)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError('Frozen reference identity mismatch')
        contents[name] = data
    protocol = benchmark._loads(contents['protocol.json'])
    context = benchmark._loads(contents['context-start.json'])
    result = benchmark._loads(contents['result.json'])
    benchmark._context_record(context)
    if (not statistics.frozen_source(context, context)['compatible']
            or _encoded(protocol) != _encoded(benchmark_records.plan())
            or result['status'] != 'completed'
            or result['protocol_sha256'] != REFERENCE_DIGESTS['protocol.json']
            or _encoded(result['summary']) != _encoded(benchmark_records.validate_rounds(result['rounds']))):
        raise ValueError('Frozen reference declaration mismatch')
    trace = []
    for row in result['rounds']:
        trace.extend({'kind': 'command_timing', 'repetition': row['repetition'], 'record': event}
                     for event in row['commands'])
        trace.append({'kind': 'round_measurement', 'record': row})
    if _encoded([benchmark._loads(line) for line in contents['measurements.jsonl'].splitlines()]) != _encoded(trace):
        raise ValueError('Frozen reference trace mismatch')
    for name, data in contents.items():
        if read_bytes(provenance.location(root / name), MAX_METADATA, cancel_event=cancel_event) != data:
            raise ValueError('Reference changed during reading')
    return {'protocol': protocol, 'context': context, 'result': result,
            'contents': contents, 'record_class': 'published_excerpt_consistency_checked',
            'complete_archive_verified': False}


def source_check(checkout, reference_directory, *, cancel_event=None):
    """Inspect a controlled existing Linux checkout. Never fetch or execute it."""
    if not sys.platform.startswith('linux'):
        raise ValueError('Frozen engine source check requires Linux')
    ref = reference(reference_directory, cancel_event=cancel_event)
    root = provenance.location(checkout, directory=True)
    executable = Path(benchmark._git_executable())
    if executable == root or root in executable.parents:
        raise ValueError('Host Git must be outside the engine checkout')
    environment = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    environment.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                       GIT_CONFIG_SYSTEM=os.devnull, GIT_ATTR_NOSYSTEM='1',
                       GIT_TERMINAL_PROMPT='0', GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1')

    def git(*args):
        check_cancel(cancel_event)
        result = subprocess.run([str(executable), '--no-optional-locks', '--no-pager',
                                 '-c', 'core.fsmonitor=false', '-c', 'core.hooksPath=' + str(executable),
                                 '-c', 'protocol.allow=never', '-C', str(root), *args],
                                env=environment, stdin=subprocess.DEVNULL, capture_output=True,
                                timeout=20, check=True)
        if len(result.stdout) + len(result.stderr) > MAX_METADATA:
            raise ValueError('Git metadata exceeds limit')
        return result.stdout

    scope = ['--', '.', ':!evidence', ':!evidence/**']
    if Path(git('rev-parse', '--show-toplevel').decode('utf-8').strip()) != root:
        raise ValueError('Engine path must be the actual checkout root')
    revision = git('rev-parse', 'HEAD').decode('ascii').strip()
    if re.fullmatch('[0-9a-f]{40}', revision) is None:
        raise ValueError('Invalid source revision metadata')
    status = git('status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignore-submodules=all', *scope)
    sources = {name: {k: record[k] for k in ('sha256', 'size_bytes')}
               for name in ref['context']['source']['selected_source_files']
               for record in [provenance.file_record(root / name, cancel_event=cancel_event)]}
    repeated = {name: {k: record[k] for k in ('sha256', 'size_bytes')}
                for name in sources
                for record in [provenance.file_record(root / name, cancel_event=cancel_event)]}
    if (repeated != sources or git('rev-parse', 'HEAD').decode('ascii').strip() != revision
            or git('status', '--porcelain=v1', '-z', '--untracked-files=all', '--ignore-submodules=all', *scope) != status):
        raise ValueError('Source checkout changed during capture')
    matches = sources == ref['context']['source']['selected_source_files']
    return {'schema_version': 1, 'kind': 'firmavex_frozen_source_check',
            'state': 'ready' if revision == SOURCE and not status and matches else 'blocked',
            'expected_revision': SOURCE, 'observed_revision': revision,
            'clean_scoped': not bool(status), 'selected_source_identities_match': matches,
            'status_sha256': hashlib.sha256(status).hexdigest(),
            'consistency': {'status': 'stable_observed', 'atomic': False},
            'scope': 'Controlled checkout excluding evidence/**; no repository mutation or engine execution.'}


def _archive(directory, cancel):
    root = benchmark.demo._read_root(directory)
    identity = provenance.file_record(root / 'inventory.json', maximum=MAX_METADATA, cancel_event=cancel)
    verification = benchmark.verify(root, cancel_event=cancel)
    return {'root': root, 'identity': identity, 'verification': verification,
            'result': provenance.read_json(root / 'result.json', cancel_event=cancel),
            'context': provenance.read_json(root / 'context-start.json', cancel_event=cancel),
            'protocol': provenance.read_json(root / 'protocol.json', cancel_event=cancel)}


def _unchanged(archive, cancel):
    benchmark.verify(archive['root'], cancel_event=cancel)
    if provenance.file_record(archive['root'] / 'inventory.json', maximum=MAX_METADATA,
                              cancel_event=cancel) != archive['identity']:
        raise ValueError('Archive identity changed during assessment')


def assess(reference_directory, *, original_archive=None, candidate_archive=None,
           tool_files=None, review=None, cancel_event=None):
    """Produce a sanitized ledger. Missing evidence never becomes a zero sample."""
    ref = reference(reference_directory, cancel_event=cancel_event)
    ledger = {'schema_version': 1, 'kind': 'firmavex_replication_evidence_ledger',
              'reference_class': ref['record_class'], 'source_revision_required': SOURCE,
              'protocol_sha256': REFERENCE_DIGESTS['protocol.json'],
              'original_complete_archive': 'not_assessed', 'candidate_complete_archive': 'not_supplied',
              'independent_replication_verified': False, 'guest_execution_performed_by_this_command': False,
              'independence': 'not_established', 'comparison_state': 'not_performed',
              'comparison': None, 'blocking_reasons': [],
              'source_comparability': None, 'tool_provenance': None, 'host_review': None,
              'limits': ['n=3 per case', 'orchestration included', 'no statistical significance',
                         'no publisher trust or dependency-closure proof', 'non-atomic consistency']}
    captured = []
    try:
        original = None
        if original_archive is not None:
            original = _archive(original_archive, cancel_event)
            captured.append(original)
            if (_encoded(original['result']) != _encoded(ref['result'])
                    or _encoded(original['context']) != _encoded(ref['context'])):
                raise ValueError('Original archive differs from the frozen published reference')
            ledger['original_complete_archive'] = 'record_consistency_verified'
        else:
            ledger['blocking_reasons'].append('complete_original_archive_missing')
        if candidate_archive is None:
            ledger['blocking_reasons'].append('candidate_not_supplied')
            return ledger
        candidate = _archive(candidate_archive, cancel_event)
        captured.append(candidate)
        ledger['candidate_complete_archive'] = 'record_consistency_verified'
        if _encoded(candidate['protocol']) != _encoded(ref['protocol']):
            raise ValueError('Candidate protocol differs from frozen declaration')
        ledger['source_comparability'] = statistics.frozen_source(ref['context'], candidate['context'])
        if not ledger['source_comparability']['compatible']:
            ledger['blocking_reasons'].append('frozen_source_mismatch')
        if original is not None and (candidate['identity'] == original['identity']
                                     or _encoded(candidate['result']) == _encoded(original['result'])):
            ledger['blocking_reasons'].append('duplicate_archive_identity')
        if review is None:
            ledger['blocking_reasons'].append('host_review_missing')
        else:
            ledger['host_review'] = provenance.host_review(review, cancel_event=cancel_event)
            if not ledger['host_review']['attestation_recorded']:
                ledger['blocking_reasons'].append('host_review_incomplete')
            else:
                ledger['independence'] = 'operator_attested_not_independently_authenticated'
        if tool_files is None:
            ledger['blocking_reasons'].append('tool_binary_provenance_missing')
        else:
            inventory = provenance.tool_inventory(tool_files, cancel_event=cancel_event)
            ledger['tool_provenance'] = inventory
            if inventory['state'] != 'observed':
                ledger['blocking_reasons'].append('tool_binary_provenance_incomplete')
            else:
                roles = [('qemu_arm', 0, 'qemu'), ('gdb_arm', 0, 'gdb'),
                         ('qemu_rv32', 2, 'qemu'), ('gdb_rv32', 2, 'gdb'),
                         ('iverilog', 4, 'compiler'), ('vvp', 4, 'simulator')]
                for role, case, key in roles:
                    observed = candidate['result']['rounds'][0]['cases'][case]['tools'][key]
                    selected = inventory['tools'][role]['selected']
                    if any(selected[k] != observed[k] for k in ('sha256', 'size_bytes')):
                        ledger['blocking_reasons'].append('selected_tool_archive_identity_mismatch')
                        break
                architecture = candidate['context']['host']['architecture'].casefold()
                native = {'x86_64': (62, 64), 'amd64': (62, 64), 'aarch64': (183, 64),
                          'i386': (3, 32), 'i686': (3, 32), 'armv7l': (40, 32), 'riscv64': (243, 64)}.get(architecture)
                if native is None:
                    ledger['blocking_reasons'].append('native_binary_architecture_not_assessed')
                elif any((item['native_binary']['format']['machine'], item['native_binary']['format']['class_bits']) != native
                         for item in inventory['tools'].values()):
                    ledger['blocking_reasons'].append('native_binary_host_architecture_mismatch')
        if not ledger['blocking_reasons']:
            ledger['comparison'] = statistics.compare_rounds(original['result']['rounds'], candidate['result']['rounds'])
            ledger['comparison_state'] = 'descriptive_operator_attested_records'
            ledger['environment_confounders'] = {
                'host_records_differ': ref['context']['host'] != candidate['context']['host'],
                'pyelftools_versions_differ': ref['context']['source']['pyelftools_version'] != candidate['context']['source']['pyelftools_version'],
                'host_only_causal_effect_established': False}
        return ledger
    finally:
        # Do not replace cancellation/control flow with a new verification error.
        active = sys.exc_info()[0]
        if active is None:
            for archive in captured:
                _unchanged(archive, cancel_event)


def _write(path, data, cancel):
    check_cancel(cancel)
    provenance.location(path, exists=False)
    with path.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def capture_provenance(tool_files, *, review=None, cancel_event=None):
    """Read supplied files and local host metadata only; never run tool versions."""
    return {'schema_version': 1, 'kind': 'firmavex_replication_static_provenance',
            'replication_executed': False, 'independent_host_verified': False,
            'host_observations': benchmark._host_context(),
            'tool_inventory': provenance.tool_inventory(tool_files, cancel_event=cancel_event),
            'host_review': provenance.host_review(review, cancel_event=cancel_event),
            'scope': 'Current environment static identities; not a second host or observed tool execution.'}


def prepare(reference_directory, output, *, cancel_event=None):
    """Create a fresh readiness bundle; never run an experiment or install tools."""
    ref = reference(reference_directory, cancel_event=cancel_event)
    root = provenance.location(output, directory=True, exists=False)
    source = Path(__file__).absolute().parents[2]
    reference_root = provenance.location(reference_directory, directory=True)
    if (root == source or source in root.parents or root == reference_root
            or reference_root in root.parents or root in reference_root.parents):
        raise ValueError('Keep a fresh readiness output separate from source and reference')
    check_cancel(cancel_event)
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    _write(root / 'INCOMPLETE.json', _encoded({'status': 'incomplete_readiness_bundle'}), cancel_event)
    (root / 'reference').mkdir()
    payloads = {}
    for name, data in ref['contents'].items():
        payloads['reference/' + name] = data
        _write(root / 'reference' / name, data, cancel_event)
    review = {'schema_version': 1, 'kind': 'firmavex_replication_host_review', 'status': 'pending',
              'authorization': False, 'scope': 'unreviewed', 'reviewer_id': '',
              'reference_host': REFERENCE_HOST, 'candidate_host': '', 'review_reference': '', 'evidence_path': None}
    tools = {'schema_version': 1, 'kind': 'firmavex_replication_tool_files',
             'tools': {role: {'selected_path': None, 'native_binary_path': None, 'package_receipt_path': None}
                       for role in provenance.ROLES}}
    request = {'schema_version': 1, 'kind': 'firmavex_replication_readiness_request',
               'readiness_only': True, 'frozen_engine_revision': SOURCE,
               'protocol_sha256': REFERENCE_DIGESTS['protocol.json'],
               'selected_source_files': ref['context']['source']['selected_source_files'],
               'independent_host': 'not_established', 'replication_executed': False,
               'analysis_module_sha256': provenance.file_record(Path(__file__), cancel_event=cancel_event)['sha256']}
    for name, value in [('request.json', request), ('host-review.template.json', review),
                        ('tool-files.template.json', tools), ('evidence-ledger.json', assess(reference_directory, cancel_event=cancel_event))]:
        payloads[name] = _encoded(value)
        _write(root / name, payloads[name], cancel_event)
    instructions = f'''# Frozen benchmark replication readiness

This is a readiness package, NOT a completed experiment or complete raw archive.
No second host is established and no firmware runs when this package is created.
The analysis CLI is provided by the reviewed Batch 54 FIRMAVEX checkout/package.
It is intentionally separate from the experimental engine.

1. Have an authorized reviewer document a genuinely separate Linux host outside
   this tool. Copy templates to new operator-owned files, retaining originals.
   File hashes, VM labels and supplied booleans do not authenticate independence.
2. Use a separate clean engine checkout at {SOURCE}; never reset an existing
   project. Obtain dependencies through your already reviewed local procedure.
   This package installs/downloads nothing and contains no runtime binaries.
3. From the Batch 54 analysis checkout/environment, inspect the frozen source:

   python -m firmavex.product.benchmark_replication source-check --reference /ABS/BUNDLE/reference --engine /ABS/FROZEN_ENGINE

   A newer source is blocked even if its protocol matches. Review exact tool
   command paths AND underlying ELF binaries; versions are taken from genuine
   benchmark records, never inferred from a supplied filename or static ELF.

   python -m firmavex.product.benchmark_replication provenance --tools /ABS/REVIEWED_TOOL_FILES.json --review /ABS/HOST_REVIEW.json

   This command hashes supplied files without launching them. Missing package
   receipts keep the capture incomplete; receipt hashes do not authenticate a
   publisher. Review documents/IDs remain supplied claims. ZIP timestamps use a
   canonical 1980 epoch for reproducibility, not a claimed creation/event time.
4. Only after external authorization/review, manually execute the existing engine
   from its own directory/environment, with a new output outside every checkout:

   python -B -m firmavex.product.benchmark plan
   python -B -m firmavex.product.benchmark run /ABS/NEW_RAW_ARCHIVE
   python -B -m firmavex.product.benchmark verify /ABS/NEW_RAW_ARCHIVE

   No new collector is imported into the frozen experimental process. There are
   three serial rounds, six cases each, no discarded warmup/retry/resume/tuning.
   Keep failures/partial archives; never reconstruct missing observations.
5. Return to the Batch 54 analysis environment. Both full archives are required:

   python -m firmavex.product.benchmark_replication assess --reference /ABS/BUNDLE/reference --original /ABS/ORIGINAL_FULL_ARCHIVE --candidate /ABS/NEW_RAW_ARCHIVE --tools /ABS/REVIEWED_TOOL_FILES.json --review /ABS/HOST_REVIEW.json

   Redirect output only to a new file outside the original archives. The included
   reference is a published excerpt; it cannot pass complete archive verification.
   A recorded operator review remains an attestation, not automated physical-host
   proof. Version/hash/ELF observations do not authenticate a publisher, dependency
   closure, actual wrapper-to-binary binding or a security qualification.

All timing scopes include their declared orchestration. Do not pair repetition
labels across hosts, pool samples, discard outliers, infer significance, call
ratios speedups or compare guest-only performance. Original n=3 data is unchanged.
Review raw administrative paths/diagnostics before any publication. The inherited
MEDIUM concurrent-parent-replacement limitation remains: no atomic snapshot or
hostile filesystem containment. Windows runtime and namespace gates are intact.
'''
    payloads['README.md'] = instructions.encode('utf-8')
    _write(root / 'README.md', payloads['README.md'], cancel_event)
    if sum(map(len, payloads.values())) > 4 * MAX_METADATA:
        raise ValueError('Readiness payload exceeds its limit')
    sums = ''.join(hashlib.sha256(data).hexdigest() + '  ' + name + '\n' for name, data in payloads.items())
    payloads['SHA256SUMS'] = sums.encode('ascii')
    _write(root / 'SHA256SUMS', payloads['SHA256SUMS'], cancel_event)
    # ZIP only the fixed own-created allowlist. No archive reader/extractor or
    # recursive traversal is introduced, and no protected evidence is collected.
    archive = zipfile.ZipFile(root / 'replication-readiness.zip', 'x', compression=zipfile.ZIP_DEFLATED)
    try:
        for name, data in payloads.items():
            check_cancel(cancel_event)
            # Canonical ZIP epoch is packaging metadata, not an event timestamp.
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            archive.writestr(info, data)
    except BaseException as original:
        try:
            archive.close()
        except BaseException as cleanup:
            if isinstance(original, Exception) and not isinstance(cleanup, Exception):
                raise
        raise
    else:
        archive.close()
    check_cancel(cancel_event)
    identity = provenance.file_record(root / 'replication-readiness.zip', cancel_event=cancel_event)
    with zipfile.ZipFile(root / 'replication-readiness.zip') as archive:
        if len(archive.namelist()) != len(payloads) or set(archive.namelist()) != set(payloads):
            raise ValueError('Readiness ZIP member inventory mismatch')
        for name, data in payloads.items():
            check_cancel(cancel_event)
            info = archive.getinfo(name)
            if (info.file_size != len(data) or info.external_attr >> 16 != 0o100600
                    or archive.read(name) != data):
                raise ValueError('Readiness ZIP member identity mismatch')
        if archive.testzip() is not None:
            raise ValueError('Readiness ZIP integrity failed')
    for name, data in payloads.items():
        if read_bytes(provenance.location(root / name), MAX_METADATA, cancel_event=cancel_event) != data:
            raise ValueError('Readiness file changed during packaging')
    if provenance.file_record(root / 'replication-readiness.zip', cancel_event=cancel_event) != identity:
        raise ValueError('Readiness ZIP changed during verification')
    check_cancel(cancel_event)
    provenance.location(root / 'INCOMPLETE.json').unlink()
    return {'schema_version': 1, 'kind': 'firmavex_replication_readiness_bundle',
            'state': 'prepared_not_executed', 'replication_executed': False,
            'independence': 'not_established',
            'zip_identity': identity, 'zip_timestamp_policy': 'canonical ZIP epoch; not an event time'}


def main(argv=None):
    parser = argparse.ArgumentParser(description='Read-only replication readiness; no guest execution or qualification')
    commands = parser.add_subparsers(dest='command', required=True)
    prep = commands.add_parser('prepare')
    prep.add_argument('--reference', required=True, type=Path)
    prep.add_argument('--output', required=True, type=Path)
    source = commands.add_parser('source-check')
    source.add_argument('--reference', required=True, type=Path)
    source.add_argument('--engine', required=True, type=Path)
    capture = commands.add_parser('provenance')
    capture.add_argument('--tools', required=True, type=Path)
    capture.add_argument('--review', type=Path)
    assess_parser = commands.add_parser('assess')
    assess_parser.add_argument('--reference', required=True, type=Path)
    for name in ('original', 'candidate', 'tools', 'review'):
        assess_parser.add_argument('--' + name, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == 'prepare':
            result = prepare(args.reference, args.output)
        elif args.command == 'source-check':
            result = source_check(args.engine, args.reference)
        elif args.command == 'provenance':
            result = capture_provenance(args.tools, review=args.review)
        else:
            result = assess(args.reference, original_archive=args.original, candidate_archive=args.candidate,
                            tool_files=args.tools, review=args.review)
        print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
        if args.command == 'source-check' and result['state'] != 'ready':
            return 2
        if args.command == 'provenance' and result['tool_inventory']['state'] != 'observed':
            return 2
        if args.command == 'assess' and result['comparison_state'] == 'not_performed':
            return 2
        return 0
    except KeyboardInterrupt:
        print('Replication preparation interrupted; retain partial files.', file=sys.stderr)
        return 130
    except Exception as error:
        print('Replication preparation failed: ' + type(error).__name__ + '; no guest execution performed.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
