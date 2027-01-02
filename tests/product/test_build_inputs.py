"""Offline integrity checks for reviewed immutable CI inputs."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]


def test_actions_are_immutable_and_catalogued():
    pins = json.loads((ROOT/'packaging/action-pins.json').read_text())['actions']
    observed=set()
    for workflow in (ROOT/'.github/workflows').glob('*.yml'):
        for action, ref in re.findall(r'uses:\s*([\w-]+/[\w-]+)@([^\s]+)',workflow.read_text()):
            assert action in pins, (workflow,action)
            assert re.fullmatch('[0-9a-f]{40}',ref), (workflow,ref)
            assert ref==pins[action]['commit']
            observed.add(action)
    assert observed==set(pins)


def test_build_lock_exact_hashes_and_platform_dependencies():
    text=(ROOT/'packaging/build-requirements.lock').read_text()
    requirements=text.replace('\\\n','').splitlines()
    names=[]
    for line in requirements:
        if not line or line.startswith('#'):continue
        assert re.match(r'[\w-]+==[\w.]+',line)
        assert re.findall(r'--hash=sha256:[0-9a-f]{64}(?=\s|$)',line)
        assert not re.search(r'https?://|--extra-index|--trusted-host',line)
        names.append(line.split('==')[0].lower())
    assert len(names)==len(set(names))
    assert {'pyside6','shiboken6','pyinstaller','pefile','macholib','colorama'}<=set(names)


def test_build_dependency_drift_rejected(tmp_path,monkeypatch):
    import pytest
    from tools import check_build_inputs
    lock=tmp_path/'lock'
    lock.write_text('example==1.2 --hash=sha256:'+'a'*64+'\n')
    monkeypatch.setattr(check_build_inputs.metadata,'version',lambda name:'1.2')
    assert check_build_inputs.check(lock)['verification']=='passed'
    monkeypatch.setattr(check_build_inputs.metadata,'version',lambda name:'1.3')
    with pytest.raises(ValueError,match='drift'):check_build_inputs.check(lock)


def test_platform_markers_and_empty_lock(tmp_path,monkeypatch):
    import pytest
    from tools import check_build_inputs
    lock=tmp_path/'lock'
    lock.write_text('missing==1 ; python_version < "1" --hash=sha256:'+'a'*64+'\n')
    with pytest.raises(ValueError,match='Empty'):check_build_inputs.check(lock)


def test_product_version_is_consistent():
    import tomllib
    from firmavex import __version__
    project=tomllib.loads((ROOT/'pyproject.toml').read_text())
    assert project['project']['version']==__version__=='0.3.0.dev2'
    assert 'AppVersion='+__version__.replace('.dev','-dev') in (ROOT/'packaging/windows.iss').read_text()


def test_cli_reports_actual_product_version(capsys):
    import pytest
    from firmavex.product.cli import parser
    with pytest.raises(SystemExit) as stopped:parser().parse_args(['--version'])
    assert stopped.value.code==0
    assert capsys.readouterr().out.strip()=='FIRMAVEX 0.3.0.dev2'


def _product_job(name):
    """Scope contract checks to one job without adding a YAML test dependency."""
    text = (ROOT / '.github/workflows/product.yml').read_text()
    match = re.search(r'(?ms)^  ' + re.escape(name) + r':\n(.*?)(?=^  [\w-]+:|\Z)', text)
    assert match is not None, name
    return match.group(1)


def test_linux_product_ci_installs_actual_processor_and_hdl_dependencies():
    import shlex
    job = _product_job('linux-real-firmware')
    installs = re.findall(r'^\s+(?:sudo apt-get|apt_retry) install ([^\n]+)$', job, re.M)
    packages = {word for command in installs for word in shlex.split(command)
                if not word.startswith('-')}
    assert {'gcc-arm-none-eabi', 'gcc-riscv64-unknown-elf', 'qemu-system-arm',
            'qemu-system-misc', 'gdb-multiarch', 'iverilog'} <= packages
    assert '--allow-unauthenticated' not in job
    assert 'trusted=yes' not in job


def test_linux_product_ci_requires_real_tools_across_all_test_selections():
    job = _product_job('linux-real-firmware')
    environment = job.split('    env:\n', 1)[1].split('    steps:\n', 1)[0]
    for flag in ('FIRMAVEX_REQUIRE_RUNTIME', 'FIRMAVEX_REQUIRE_BACKENDS'):
        assert re.search(r'^      ' + flag + r''': ["']1["']$''', environment, re.M)
        assert not re.search(flag + r'''\s*(?:=|:)\s*["']?0''', job)
        assert not re.search(r'\bunset\s+' + flag, job)
    assert 'tools/product_ci_tests.py -q tests/product' in job
    assert 'tools/product_ci_tests.py -q tests/desktop' in job
    assert 'tools/product_ci_tests.py -q tests --ignore=tests/product --ignore=tests/desktop' in job
    assert 'continue-on-error:' not in job


def test_host_matrix_keeps_synthetic_scope_without_candidate_admission():
    job = _product_job('product-unit')
    assert 'os: [ubuntu-24.04, windows-latest, macos-latest]' in job
    assert 'python: ["3.11", "3.12"]' in job
    assert 'FIRMAVEX_REQUIRE_RUNTIME' not in job
    assert 'FIRMAVEX_REQUIRE_BACKENDS' not in job
    assert 'FIRMAVEX_QUALIFY_BACKENDS' not in job
    assert 'FIRMAVEX_WINDOWS_RUNTIME_CANDIDATE' not in job
    assert 'tests/desktop -k "not real_desktop"' in job


def test_offline_demo_ci_artifact_is_a_bounded_offline_source_package():
    job = _product_job('linux-real-firmware')
    package = job.split('      - name: Build offline Linux demo package\n', 1)[1].split(
        '      - name: Whitespace check\n', 1)[0]
    assert 'python -m build --no-isolation --wheel --sdist --outdir "$demo_dist"' in package
    assert 'demo_dist="$RUNNER_TEMP/firmavex-offline-demo"' in package
    assert 'test ! -e "$demo_dist"' in package
    assert 'test ! -L "$demo_dist"' in package
    assert '"firmavex-offline-demo-source"' in package
    assert 'if source.exists() or source.is_symlink():' in package
    assert 'for name in ("pyproject.toml", "MANIFEST.in", "README.md", "LICENSE", ".gitattributes"):' in package
    assert 'for name in ("firmavex", "src", "firmware", "docs", "tests", "tools", "packaging"):' in package
    assert 'symlinks=True' in package
    assert 'if (repository / name).is_symlink():' in package
    assert 'if any(path.is_symlink() for path in source.rglob("*")):' in package
    assert '"__pycache__", "*.pyc"' in package
    assert 'cp docs/product/batch49-offline-linux-demo.md "$demo_dist/README.md"' in package
    assert 'working-directory: ${{ runner.temp }}/firmavex-offline-demo' in package
    assert 'sha256sum -- *.whl *.tar.gz README.md > SHA256SUMS' in package
    assert 'sha256sum --check SHA256SUMS' in package
    assert 'actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02' in package
    assert 'name: firmavex-offline-linux-demo-${{ github.sha }}' in package
    assert 'path: ${{ runner.temp }}/firmavex-offline-demo' in package
    assert 'if-no-files-found: error' in package
    assert 'github.workspace' not in package and 'evidence/' not in package
    assert 'pip install' not in package and '--allow-unauthenticated' not in package


def test_trusted_benchmark_ci_keeps_real_admission_and_exact_artifact_scope():
    unit = _product_job('product-unit')
    for module in ('test_benchmarking.py', 'test_benchmark_records.py', 'test_demo_timing.py'):
        assert 'tests/product/' + module in unit
    for module in ('test_benchmark_scan.py', 'test_benchmark_checkout.py', 'test_demo_archive_paths.py'):
        assert 'tests/product/' + module in unit
    for module in ('test_benchmark_replication.py', 'test_replication_records.py', 'test_replication_provenance.py'):
        assert 'tests/product/' + module in unit
    job = _product_job('linux-real-firmware')
    section = job.split('      - name: Run the fixed trusted benchmark protocol\n', 1)[1].split(
        '      - name: Build offline Linux demo package\n', 1)[0]
    prefix = '"$RUNNER_TEMP/firmavex-venv/bin/python" -B -m firmavex.product.benchmark '
    assert prefix + 'plan' in section
    assert prefix + 'run "$RUNNER_TEMP/firmavex-trusted-benchmark"' in section
    assert prefix + 'verify "$RUNNER_TEMP/firmavex-trusted-benchmark"' in section
    assert 'if: always()' in section and 'if-no-files-found: warn' in section
    assert 'name: firmavex-trusted-benchmark-${{ github.sha }}' in section
    assert 'path: ${{ runner.temp }}/firmavex-trusted-benchmark' in section
    assert 'continue-on-error' not in section and '|| true' not in section
    assert 'github.workspace' not in section and 'FIRMAVEX_QUALIFY_BACKENDS' not in section


def test_replication_readiness_ci_does_not_launch_a_second_experiment_or_collect_checkout():
    job = _product_job('linux-real-firmware')
    section = job.split('      - name: Prepare frozen-source replication readiness without guest execution\n', 1)[1].split(
        '      - name: Build offline Linux demo package\n', 1)[0]
    assert 'firmavex.product.benchmark_replication prepare' in section
    assert '--reference "$GITHUB_WORKSPACE/docs/product/benchmarks/batch53-linux-developer-host"' in section
    assert '--output "$RUNNER_TEMP/firmavex-replication-readiness"' in section
    assert 'path: ${{ runner.temp }}/firmavex-replication-readiness' in section
    assert 'name: firmavex-replication-readiness-${{ github.sha }}' in section
    assert 'if: always()' in section and 'if-no-files-found: warn' in section
    assert 'continue-on-error' not in section and 'benchmark run' not in section
    assert 'source-check' not in section and 'provenance --tools' not in section
    assert 'evidence/' not in section and 'path: ${{ github.workspace }}' not in section


def test_linux_desktop_lock_matches_only_the_reviewed_runtime_wheels():
    def requirements(name):
        source = (ROOT / 'packaging' / name).read_text(encoding='utf-8')
        return [line for line in source.replace('\\\n', '').splitlines()
                if line and not line.startswith('#')]

    names = {'pyelftools', 'PySide6', 'PySide6_Addons', 'PySide6_Essentials', 'shiboken6'}
    desktop = requirements('linux-desktop-requirements.lock')
    assert {line.split('==')[0] for line in desktop} == names
    assert len(desktop) == len(names)
    assert set(desktop) <= set(requirements('build-requirements.lock'))
    compact = requirements('linux-essentials.lock')
    assert len(compact) == 3
    assert {line.split('==')[0] for line in compact} == {'pyelftools', 'PySide6_Essentials', 'shiboken6'}
    assert set(compact) <= set(desktop)


def test_x11_input_check_runs_between_demo_upload_and_download():
    job = _product_job('linux-real-firmware')
    download = job.index('artifact-ids: ${{ steps.demo_upload.outputs.artifact-id }}')
    check = job.index('bash tools/check_modal_x11.sh')
    assert job.index('id: demo_upload') < check < download
    step = job[:check].rsplit('      - name:', 1)[1]
    assert 'timeout-minutes: 3' in step
    assert 'export PATH="$RUNNER_TEMP/firmavex-venv/bin:$PATH"' in step
    assert 'if:' not in step


def test_linux_demo_round_trip_uses_this_upload_and_fresh_locked_install():
    job = _product_job('linux-real-firmware')
    assert 'tests/product/test_verify_linux_demo.py' in _product_job('product-unit')
    assert 'id: demo_upload' in job
    assert job.index('[[ "$ARTIFACT_ID" =~ ^[0-9]+$') < job.index(
        'artifact-ids: ${{ steps.demo_upload.outputs.artifact-id }}')
    assert 'ARCHIVE_SHA256: ${{ steps.demo_upload.outputs.artifact-digest }}' in job
    checks = job.split('      - name: Check downloaded payloads and run the installed Linux demo', 1)[1]
    steps = [
        'diff --no-dereference --brief --recursive "$RUNNER_TEMP/firmavex-offline-demo" "$payload"',
        'sha256sum --check --strict SHA256SUMS', 'python -m venv "$trial/venv"',
        '--only-binary=:all: --require-hashes -r packaging/linux-desktop-requirements.lock',
        'cd "$trial"', '--no-index --no-deps --no-compile "$payload"/*.whl',
        'firmavex-desktop" --smoke-test', 'firmavex-demo" preflight',
        'firmavex-demo" run --output "$trial/demo"', 'firmavex-demo" verify "$trial/demo"',
        'find demo -type f -print0 | sort -z | xargs -0 sha256sum > retained.sha256',
        'test -s retained.sha256', '"$py" -m pip --isolated uninstall -y firmavex-desktop',
        'importlib.util.find_spec("firmavex") is None', 'find "$trial/venv/bin"',
        '"$py" -m pip --isolated check', 'sha256sum --check --strict --quiet retained.sha256',
    ]
    for step in steps:
        assert step in checks
        checks = checks.split(step, 1)[1]


def test_compact_trial_uses_checked_payload_and_transferred_demo_offline():
    job = _product_job('linux-real-firmware')
    checks = job.split('sha256sum --check --strict --quiet retained.sha256', 1)[1].split('      - name:', 1)[0]
    for step in ('python -m zipfile -c "$archive" "$payload"/*.whl', 'python -BS -m tools.install_linux_trial',
                 '--wheelhouse "$RUNNER_TEMP/desktop-wheels"', 'find_spec("PySide6.QtPdf") is None',
                 '"$bin/firmavex-demo" preflight', 'cp -a "$trial/demo" received',
                 '"$bin/firmavex-demo" verify "$HOME/received"', '"$bin/python" -IB "$reports" export',
                 'uninstall -y firmavex-desktop', '"$py" -IB "$reports" read',
                 'diff --no-dereference --brief --recursive "$trial/demo" received'):
        assert step in checks
        checks = checks.split(step, 1)[1]


def test_linux_installer_uses_this_jobs_compared_wheel_and_downloaded_setup():
    job = _product_job('linux-real-firmware')
    steps = (
        'diff --no-dereference --brief --recursive "$RUNNER_TEMP/firmavex-offline-demo" "$payload"',
        'python -BS -m tools.build_linux_setup --revision "$GITHUB_SHA"',
        '--wheel "$RUNNER_TEMP"/downloaded-demo/*.whl', 'id: setup_upload',
        'artifact-ids: ${{ steps.setup_upload.outputs.artifact-id }}',
        'SETUP_ZIP: ${{ steps.setup_upload.outputs.artifact-digest }}',
        'diff --no-dereference --brief --recursive "$RUNNER_TEMP/setup-output" "$RUNNER_TEMP/setup-download"',
        'cd "$RUNNER_TEMP/setup-download"', 'sha256sum FIRMAVEX-Setup.pyz',
        'python -IS FIRMAVEX-Setup.pyz --info | grep -F "$GITHUB_SHA"',
        'python -IS FIRMAVEX-Setup.pyz --wheelhouse "$RUNNER_TEMP/desktop-wheels"',
        'cmp "$bin"/../../*.whl "$RUNNER_TEMP"/downloaded-demo/*.whl',
        'audit_linux_trial() (',
        '"$RUNNER_TEMP/firmavex-venv/bin/python" -B -m tools.linux_trial_inventory',
        '--trial "${bin%/venv/bin}" --wheelhouse "$RUNNER_TEMP/desktop-wheels"',
        '--revision "$GITHUB_SHA" --setup-sha256 "$setup_hash"',
        'audit_linux_trial > "$inventory"', 'test -s "$inventory"',
        '"$bin/firmavex-demo" preflight --summary',
        'timeout 60s bash "$GITHUB_WORKSPACE/tools/check_modal_x11.sh" --installed "$bin/firmavex-desktop"',
        '"$bin/firmavex-demo" run --summary --output "$HOME/received"',
        '"$bin/firmavex-demo" verify --summary "$HOME/received"',
        '"$bin/python" -IB "$reports" export',
        'audit_linux_trial | cmp - "$inventory"',
        'find received summaries -type f -print0', 'test -s before-removal.sha256',
        'uninstall -y firmavex-desktop', 'find_spec("firmavex") is None',
        '"$bin/python" -I -m pip --isolated check',
        'find received summaries -type f -print0', 'cmp - before-removal.sha256',
        '"$RUNNER_TEMP/firmavex-venv/bin/python" -IB "$reports" read',
        'python -IS "$GITHUB_WORKSPACE/tools/linux_setup_summary.py"',
        '"$GITHUB_SHA" "$SETUP_ID" "$SETUP_ZIP" "$setup_hash" >> "$GITHUB_STEP_SUMMARY"',
        '::notice title=Verified Linux trial installer::',
        'sha256sum "$inventory"', 'name: firmavex-linux-inventory-${{ github.sha }}',
        'path: ${{ runner.temp }}/firmavex-linux-inventory.json', 'if-no-files-found: error',
    )
    for step in steps:
        assert step in job
        job = job.split(step, 1)[1]
