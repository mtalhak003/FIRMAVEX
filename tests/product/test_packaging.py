"""Validate distributable contents and imports outside the source checkout."""

import json
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import zipfile

import elftools
import pytest


REPOSITORY = Path(__file__).resolve().parents[2]


def _run(command, *, cwd, timeout=120, check=True):
    environment = os.environ.copy()
    environment.pop("PYTHONPATH", None)
    environment.pop("PYTHONHOME", None)
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        command, cwd=cwd, env=environment, capture_output=True, text=True,
        check=check, timeout=timeout,
    )


@pytest.fixture(scope="module")
def distributions(tmp_path_factory):
    working = tmp_path_factory.mktemp("package outside checkout")
    source = working / "source"
    source.mkdir()
    for name in ("pyproject.toml", "MANIFEST.in", "README.md", "LICENSE", ".gitattributes"):
        shutil.copy2(REPOSITORY / name, source / name)
    for name in ("firmavex", "src", "firmware", "docs", "tests", "tools", "packaging"):
        shutil.copytree(
            REPOSITORY / name, source / name,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.elf", "*.bin", "*.exe"),
        )
    output = working / "distributions"
    output.mkdir()
    _run(
        [sys.executable, "-B", "-c",
         "import setuptools.build_meta as b,sys; destination=sys.argv[1]; b.build_wheel(destination); b.build_sdist(destination)",
         str(output)], cwd=source,
    )
    return working, next(output.glob("*.whl")), next(output.glob("*.tar.gz"))


def test_wheel_contains_product_and_single_legacy_namespace(distributions):
    _, wheel, _ = distributions
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
    assert "firmavex/__init__.py" in names
    assert "firmavex/product/cli.py" in names
    assert "firmavex/product/offline_demo.py" in names
    assert "firmavex/backends/examples/offline_invalid_verdict.v" in names
    assert "firmavex/product/release_bundle.py" in names
    assert "firmavex/product/setup_guidance.py" in names
    assert "firmavex/desktop/app.py" in names
    assert "firmavex/desktop/window.py" in names
    assert "firmavex/product/windows_job.py" in names
    assert "src/firmavex/evaluation/api.py" in names
    assert "firmavex/evaluation/api.py" not in names
    assert "firmware/benchmarks/cortex_m/startup.c" in names
    assert "firmware/benchmarks/cortex_m/linker.ld" in names
    assert "firmware/benchmarks/cortex_m/corpus/manifest.json" in names
    assert "firmware/benchmarks/cortex_m/corpus_v2/manifest.json" in names
    assert "firmavex/product/resources/example/image.json" in names
    assert "firmavex/product/resources/example/main.c" in names
    assert "firmavex/product/resources/example/startup.c" in names
    assert "firmavex/product/resources/example/linker.ld" in names
    assert not any(name.startswith("tests/") for name in names)
    assert not any("ground_truth" in name for name in names)
    assert not any(Path(name).suffix.lower() in {".elf", ".bin", ".exe", ".pyc", ".db", ".sqlite3"} for name in names)
    assert not any("__pycache__" in name or "/.git/" in name for name in names)
    with zipfile.ZipFile(wheel) as archive:
        entry_points, = [name for name in names if name.endswith('.dist-info/entry_points.txt')]
        assert 'firmavex-demo = firmavex.product.offline_demo:main' in archive.read(entry_points).decode('utf-8')
        assert 'firmavex-benchmark = firmavex.product.benchmark:main' in archive.read(entry_points).decode('utf-8')
        assert 'firmavex-replication = firmavex.product.benchmark_replication:main' in archive.read(entry_points).decode('utf-8')
        sample = archive.read('firmavex/backends/examples/offline_invalid_verdict.v')
    assert hashlib.sha256(sample).hexdigest() == 'c614e0a34dd67f2ac021d715158664448140f41da15c2bde3ac72d5f3baf691d'


@pytest.mark.parametrize("filename", [
    "pyelftools-LICENSE", "Construct-MIT.txt", "Qt-trial-notices.txt",
    "LGPL-3.0-only.txt", "GPL-3.0-only.txt",
])
def test_dependency_notices_survive_packaging(distributions, filename):
    _, wheel, source = distributions
    path = "packaging/licenses/" + filename
    expected = (REPOSITORY / path).read_bytes()
    assert expected.strip()
    if filename == "Construct-MIT.txt":
        # elftools/construct/LICENSE in the pyelftools 0.33 upstream source.
        assert hashlib.sha256(expected).hexdigest() == "f8d0c347a0dcc6ebe1671640dfae8d2411b6ded892e06a6764f8208b218b2af4"
    with zipfile.ZipFile(wheel) as archive:
        member, = [n for n in archive.namelist() if n.endswith(".dist-info/licenses/" + path)]
        assert archive.read(member) == expected
    with tarfile.open(source) as archive:
        member, = [m for m in archive.getmembers() if m.name.partition("/")[2] == path]
        assert member.isfile() and archive.extractfile(member).read() == expected


def test_sdist_contains_build_inputs_and_product_tests(distributions):
    _, _, source = distributions
    with tarfile.open(source) as archive:
        names = {"/".join(Path(name).parts[1:]) for name in archive.getnames()}
    assert "pyproject.toml" in names
    assert ".gitattributes" in names
    assert "docs/product/install.md" in names
    assert "docs/product/batch54-evidence-ledger.json" in names
    assert "docs/product/batch55-acceptance-ledger.json" in names
    assert "docs/security/execution-threat-model.md" in names
    assert "tools/isolation_feasibility.py" in names
    assert "packaging/linux-desktop-requirements.lock" in names
    assert "packaging/linux-essentials.lock" in names
    assert "tools/windows_candidate_closure.py" not in names
    assert "packaging/dependency-review.json" in names
    assert "tests/product/test_packaging.py" in names
    assert "firmavex/product/offline_demo.py" in names
    assert "firmavex/backends/examples/offline_invalid_verdict.v" in names
    assert "firmavex/product/resources/example/image.json" in names
    assert "firmavex/product/resources/example/main.c" in names
    assert "src/firmavex/strategies/guided.py" in names
    for name in ('protocol.json', 'context-start.json', 'result.json', 'measurements.jsonl', 'SHA256SUMS'):
        assert 'docs/product/benchmarks/batch53-linux-developer-host/' + name in names
    assert not any(name.startswith("tests/test_") for name in names)
    assert not any("ground_truth" in name for name in names)
    assert not any(Path(name).suffix.lower() in {".elf", ".bin", ".exe", ".pyc"} for name in names)


def test_installed_wheel_imports_resources_and_cli_outside_checkout(distributions):
    working, wheel, _ = distributions
    installed = working / "installed"
    _run([sys.executable, "-B", "-m", "pip", "install", "--no-deps", "--no-compile",
          "--target", str(installed), str(wheel)], cwd=working)
    script = """
import importlib, importlib.util, json, pathlib, sys
sys.path.insert(0, sys.argv[1])
import firmavex
from src.firmavex.evaluation.api import TrialInput, ExecutionSignature
from src.firmavex.evaluation import api
from src.firmavex.compiler.cortex_m import SUPPORT_DIR
from src.firmavex.evaluation.registry import BenchmarkRegistry
from src.firmavex.benchmarks.cortex_m import load_benchmarks
assert TrialInput is api.TrialInput
assert TrialInput is importlib.import_module('src.firmavex.evaluation.api').TrialInput
assert importlib.util.find_spec('firmavex.evaluation') is None
assert pathlib.Path(api.__file__).is_relative_to(sys.argv[1])
assert (SUPPORT_DIR / 'startup.c').is_file()
assert (SUPPORT_DIR / 'linker.ld').is_file()
assert len(load_benchmarks()) == 5
registry = BenchmarkRegistry()
assert len(registry.select('development')) == 6
assert len(registry.select('held_out')) == 2
assert (pathlib.Path(firmavex.__file__).parent / 'product/resources/example/main.c').is_file()
print(json.dumps({'version': firmavex.__version__, 'module': api.__name__}))
"""
    checked = _run([sys.executable, "-I", "-B", "-c", script, str(installed)], cwd=working)
    assert json.loads(checked.stdout) == {"version": "0.3.0.dev2", "module": "src.firmavex.evaluation.api"}
    help_script = "import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); runpy.run_module('firmavex',run_name='__main__')"
    help_result = _run([sys.executable, "-I", "-B", "-c", help_script, str(installed), "--help"], cwd=working)
    for command in ("doctor", "validate", "run", "reproduce", "export", "desktop"):
        assert command in help_result.stdout


def test_installed_entry_point_supervises_worker_outside_checkout(distributions):
    """A real install must let the child interpreter import the same wheel."""
    working, wheel, _ = distributions
    environment = working / "virtual environment"
    _run([sys.executable, "-B", "-m", "venv", "--system-site-packages", str(environment)], cwd=working)
    scripts = environment / ("Scripts" if os.name == "nt" else "bin")
    python = scripts / ("python.exe" if os.name == "nt" else "python")
    # Supply the already-installed pure-Python runtime dependency locally so
    # this regression never downloads packages during the test suite.
    purelib = Path(_run([str(python), "-I", "-B", "-c",
                        "import sysconfig; print(sysconfig.get_path('purelib'))"], cwd=working).stdout.strip())
    shutil.copytree(Path(elftools.__file__).parent, purelib / "elftools",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    _run([str(python), "-B", "-m", "pip", "install", "--no-deps", "--no-compile",
          "--ignore-installed", str(wheel)], cwd=working)
    # Inspecting a missing archive must return a service error, not fail to
    # import the child worker. This does not dispatch tools or firmware.
    result = _run([str(python), "-I", "-B", "-m", "firmavex", "inspect",
                   str(working / "missing run")], cwd=working, check=False)
    assert result.returncode == 1
    response = json.loads(result.stdout)
    assert response["success"] is False
    assert response["error"]["category"] not in {"worker_failure", "worker_interrupted", "worker_timeout"}
    assert "database" in response["error"]["message"].lower()
    entry_point = scripts / ("firmavex.exe" if os.name == "nt" else "firmavex")
    help_result = _run([str(entry_point), "--help"], cwd=working)
    assert "reproduce" in help_result.stdout
    desktop_entry = scripts / ("firmavex-desktop.exe" if os.name == "nt" else "firmavex-desktop")
    desktop_help = _run([str(desktop_entry), "--help"], cwd=working)
    assert "--project" in desktop_help.stdout and "--smoke-test" in desktop_help.stdout
    demo_entry = scripts / ("firmavex-demo.exe" if os.name == "nt" else "firmavex-demo")
    demo_help = _run([str(demo_entry), "--help"], cwd=working)
    assert all(command in demo_help.stdout for command in ('preflight', 'run', 'verify'))
    benchmark_entry = scripts / ("firmavex-benchmark.exe" if os.name == "nt" else "firmavex-benchmark")
    benchmark_help = _run([str(benchmark_entry), "--help"], cwd=working)
    assert all(command in benchmark_help.stdout for command in ('plan', 'run', 'verify'))
    benchmark_plan = json.loads(_run([str(benchmark_entry), 'plan'], cwd=working).stdout)
    assert benchmark_plan['id'] == 'trusted_cross_backend_v1' and benchmark_plan['repetitions'] == 3
    replication_entry = scripts / ('firmavex-replication.exe' if os.name == 'nt' else 'firmavex-replication')
    replication_help = _run([str(replication_entry), '--help'], cwd=working)
    assert all(command in replication_help.stdout for command in ('prepare', 'source-check', 'provenance', 'assess'))


def test_installed_offline_demo_resources_need_no_compiler_runtime_or_qt(distributions):
    """Preparation is static package I/O; no simulated execution is called real."""
    working, wheel, _ = distributions
    installed = working / 'demo resource installation'
    _run([sys.executable, '-B', '-m', 'pip', 'install', '--no-deps', '--no-compile',
          '--target', str(installed), str(wheel)], cwd=working)
    script = r'''
import hashlib, json, pathlib, socket, subprocess, sys
sys.path.insert(0, sys.argv[1])
def refused(*args, **kwargs):
    raise AssertionError('Static demo preparation must not dispatch tools or network')
subprocess.Popen = refused
socket.create_connection = refused
def audit(event, args):
    if event in {'subprocess.Popen', 'os.system', 'socket.connect', 'socket.getaddrinfo'}:
        refused()
sys.addaudithook(audit)
from importlib.resources import files
from firmavex.product import offline_demo
from firmavex.product.bundled_example import prepare_example
from firmavex.backends.bundled import prepare_builtin_riscv
root = pathlib.Path(sys.argv[2])
root.mkdir()
arm = prepare_example(root / 'ARM static preparation')
rv = prepare_builtin_riscv(root / 'RV static preparation')
assert arm['firmware_executed'] is False and arm['compiler_required'] is False
assert rv['firmware_executed'] is False and rv['compiler_required'] is False
resource = files('firmavex.backends').joinpath('examples')
normal = resource.joinpath('counter.v').read_bytes()
invalid = resource.joinpath('offline_invalid_verdict.v').read_bytes()
assert b'FIRMAVEX_TEST_RESULT=PASS' in normal
assert b'FIRMAVEX_TEST_RESULT=' not in invalid
assert b'$dumpfile("waveform.vcd")' in invalid
assert hashlib.sha256(invalid).hexdigest() == 'c614e0a34dd67f2ac021d715158664448140f41da15c2bde3ac72d5f3baf691d'
assert not any(name.startswith('PySide6') for name in sys.modules)
assert pathlib.Path(offline_demo.__file__).is_relative_to(sys.argv[1])
print(json.dumps({'static_preparation': 'passed', 'guest_executions': 0,
                  'qt_imported': False, 'compiler_required': False}))
'''
    completed = _run([sys.executable, '-I', '-B', '-c', script,
                      str(installed), str(working / 'compiler-free demo inputs')], cwd=working)
    assert json.loads(completed.stdout) == {'static_preparation': 'passed',
        'guest_executions': 0, 'qt_imported': False, 'compiler_required': False}


def test_demo_checker_accepts_real_distribution_names_and_checksum_order(distributions, tmp_path):
    """Local packaging compatibility only. No CI origin or install is inferred."""
    from tools.verify_linux_demo import verify

    _, wheel, source = distributions
    guide = REPOSITORY / 'docs/product/batch49-offline-linux-demo.md'
    path = tmp_path / 'local-demo.zip'
    checksums = []
    with zipfile.ZipFile(path, 'x', compression=zipfile.ZIP_DEFLATED) as package:
        for name, payload in ((wheel.name, wheel), (source.name, source), ('README.md', guide)):
            package.write(payload, name)
            checksums.append(f'{hashlib.sha256(payload.read_bytes()).hexdigest()}  {name}\n')
        package.writestr('SHA256SUMS', ''.join(checksums))
    result = verify(path, expected_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    assert result['status'] == 'integrity_matched', result


@pytest.mark.skipif(not shutil.which('dpkg-deb'), reason='Debian package metadata requires dpkg-deb')
def test_debian_package_declares_minimal_ubuntu_host_dependencies(tmp_path, monkeypatch):
    from tools.build_linux_deb import build

    monkeypatch.chdir(REPOSITORY)
    app = tmp_path / 'test-layout'
    app.mkdir()
    (app / 'FIRMAVEX-Desktop').write_text('metadata fixture only')
    package = tmp_path / 'trial.deb'
    build(app, package)
    depends = _run(['dpkg-deb', '-f', str(package), 'Depends'], cwd=tmp_path).stdout
    names = {name.strip() for name in depends.split(',')}
    assert {'libegl1', 'libgl1', 'libopengl0', 'libxkbcommon-x11-0', 'libxcb-cursor0',
            'libxcb-icccm4', 'libxcb-keysyms1', 'libxcb-shape0', 'libwayland-cursor0',
            'libdbus-1-3', 'libfontconfig1', 'libfreetype6', 'fonts-dejavu-core',
            'qemu-system-arm', 'qemu-system-misc', 'gdb-multiarch', 'iverilog'} <= names
    setup = (REPOSITORY / 'README.md').read_text(encoding='utf-8').split('sudo apt install ', 1)[1].split('```', 1)[0]
    assert names <= set(setup.split())
