"""Desktop checks require the explicit GUI test extra, never fake Qt widgets."""
import importlib.util
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('PYTEST_QT_API','pyside6')

# Windows offscreen Qt uses the basic font database instead of the native
# platform plugin. Point it at system fonts before QApplication is created.
if os.name == 'nt' and os.environ['QT_QPA_PLATFORM'] == 'offscreen':
    os.environ.setdefault('QT_QPA_FONTDIR', os.path.join(os.environ['SystemRoot'], 'Fonts'))

# A CLI-only installation can still run the unchanged research/product suites.
# Explicit GUI validation installs .[gui-test]; missing Qt is never called a
# passing GUI test or substituted with a dummy implementation.
collect_ignore_glob = ['test_*.py'] if importlib.util.find_spec('PySide6') is None or importlib.util.find_spec('pytestqt') is None else []
