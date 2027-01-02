"""Offline onboarding tests. No example, tool or hardware is executed."""

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QScrollArea, QWizard

from tests.desktop.test_setup_wizard import setup


@pytest.mark.parametrize('profile,expected', [
    ('cortex-m3-mps2', ('Check existing runtime', 'Observe this input once',
                        'configured failure observed', 'Export report & evidence')),
    ('riscv32-virt', ('Check runtime readiness', 'RV32', 'triggered', 'Open selected')),
    ('verilog-icarus', ('Prepare independent example', 'Verilog', 'invalid_output', 'Open selected')),
])
def test_first_test_walkthrough_is_optional_and_read_only(setup, qtbot, profile, expected):
    window, wizard, controller = setup
    wizard.backend_combo.setCurrentIndex(wizard.backend_combo.findData(profile))
    guide = wizard.guide
    assert guide.start.isVisible() and not guide.panel.isVisible()
    qtbot.mouseClick(guide.start, Qt.LeftButton)
    assert guide.panel.isVisible() and not guide.back.isEnabled()
    assert guide.tip.textFormat() == Qt.PlainText
    for number, phrase in enumerate(expected, 1):
        assert wizard.currentId() == wizard.startId()
        assert phrase in guide.tip.text()
        assert f'{number} of 4' in guide.tip.text()
        assert guide.tip.text() == guide.advance.accessibleDescription()
        qtbot.keyClick(guide.advance, Qt.Key_Space)
    assert guide.start.isVisible() and not guide.panel.isVisible()
    assert wizard.currentId() == wizard.startId()
    assert wizard.selected_profile == profile
    assert controller.calls == [] and window._universal_window is None
    assert not (window.data_root / 'first-launch.json').exists()
    assert not wizard.ready and not wizard.runtime.consent.isChecked()
    qtbot.mouseClick(wizard.button(QWizard.NextButton), Qt.LeftButton)
    assert wizard.currentPage() == wizard.runtime
    assert wizard.runtime.isComplete() == (profile != 'cortex-m3-mps2')
    assert controller.calls == []


def test_back_skip_replay_and_switch_methods_reset_the_visible_guide(setup, qtbot):
    window, wizard, controller = setup
    guide = wizard.guide
    qtbot.mouseClick(guide.start, Qt.LeftButton)
    first = guide.tip.text()
    qtbot.mouseClick(guide.advance, Qt.LeftButton)
    assert 'Testing & progress' in guide.tip.text() and '2, 1' in guide.tip.text()
    assert 'Observe this input once' in wizard.final_label.text()
    assert 'Start testing' not in wizard.final_label.text()
    qtbot.mouseClick(guide.back, Qt.LeftButton)
    assert guide.tip.text() == first
    qtbot.mouseClick(guide.advance, Qt.LeftButton)
    qtbot.mouseClick(guide.skip, Qt.LeftButton)
    assert not guide.panel.isVisible()
    qtbot.mouseClick(guide.start, Qt.LeftButton)
    assert guide.tip.text() == first
    qtbot.mouseClick(guide.advance, Qt.LeftButton)
    wizard.backend_combo.setCurrentIndex(wizard.backend_combo.findData('verilog-icarus'))
    assert '1 of 4' in guide.tip.text() and 'Check runtime readiness' in guide.tip.text()
    qtbot.mouseClick(guide.advance, Qt.LeftButton)
    assert 'Verilog' in guide.tip.text()
    wizard.backend_combo.setCurrentIndex(-1)
    assert not guide.panel.isVisible() and not guide.start.isEnabled()
    assert not wizard.runtime.isComplete()
    assert controller.calls == [] and not (window.data_root / 'first-launch.json').exists()


def test_replay_from_welcome_keeps_existing_review_unchanged(setup, qtbot):
    window, wizard, controller = setup
    wizard.check()
    controller.finish({'success': True, 'native_execution': 'experimental'})
    wizard.example.setChecked(False)
    wizard.accept()
    marker = window.data_root / 'first-launch.json'
    original = marker.read_bytes()
    window.show()
    qtbot.mouseClick(window.setup_button, Qt.LeftButton)
    reopened = window._setup_wizard
    qtbot.mouseClick(reopened.guide.start, Qt.LeftButton)
    assert '1 of 4' in reopened.guide.tip.text() and not reopened.ready
    qtbot.mouseClick(reopened.guide.skip, Qt.LeftButton)
    reopened.reject()
    assert marker.read_bytes() == original
    assert [command for command, _ in controller.calls] == ['doctor']


def test_large_text_guide_keeps_compatibility_warnings_readable(setup, qtbot):
    _, wizard, _ = setup
    font = wizard.font()
    font.setPointSize(16)
    wizard.setFont(font)
    wizard.resize(720, 650)
    wizard.backend_combo.setCurrentIndex(wizard.backend_combo.findData('verilog-icarus'))
    guide = wizard.guide
    qtbot.mouseClick(guide.start, Qt.LeftButton)
    qtbot.mouseClick(guide.advance, Qt.LeftButton)
    qtbot.mouseClick(guide.advance, Qt.LeftButton)
    scroll = wizard.currentPage().findChild(QScrollArea)
    labels = scroll.widget().findChildren(QLabel)
    assert guide.tip in labels and any('physical hardware' in label.text() for label in labels)
    qtbot.waitUntil(lambda: all(label.height() >= label.heightForWidth(label.width())
                                for label in labels))
    assert scroll.widget().height() <= scroll.viewport().height() + scroll.verticalScrollBar().maximum()
