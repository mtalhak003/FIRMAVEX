"""Check saved demo reports in two installed environments, outside the checkout.

Run with -I from the private CI trial directory. Export with Essentials only,
then read the results using the full Qt environment after removing the app.
"""
from pathlib import Path
import json
import sys

from PySide6.QtWidgets import QApplication


CASES = {
    'rv32-positive': ('triggered', 'riscv32-virt', 'real_firmware'),
    'rv32-negative': ('passed', 'riscv32-virt', 'real_firmware'),
    'hdl-pass': ('passed', 'verilog-icarus', 'real_simulation'),
    'hdl-invalid': ('invalid_output', 'verilog-icarus', 'real_simulation'),
}


def export(runs, output):
    from firmavex.backends.engine import inspect_run
    from firmavex.desktop.share_report import export_summary

    output.mkdir(mode=0o700)
    for case in CASES:
        run = runs / case
        record = inspect_run(run)
        for suffix in ('.html', '.pdf'):
            export_summary(record, run, output / (case + suffix))


def read(runs, output):
    from PySide6.QtPdf import QPdfDocument

    for case, (status, target, mode) in CASES.items():
        result = json.loads((runs / case / 'result.json').read_bytes())
        evidence = result['evidence']
        if (result['status'], evidence['backend'], evidence['measurement_mode']) != (status, target, mode):
            raise ValueError(f'Unexpected saved result for {case}')
        key = 'source' if mode == 'real_simulation' else 'firmware'
        digest = evidence[key]['sha256']
        html = (output / (case + '.html')).read_text(encoding='utf-8')
        reader = QPdfDocument()
        if reader.load(str(output / (case + '.pdf'))) != QPdfDocument.Error.None_:
            raise ValueError(f'Unreadable PDF for {case}')
        pdf = ''.join(reader.getAllText(i).text() for i in range(reader.pageCount()))
        reader.close()
        for text in (html, pdf):
            if any(term not in text for term in (status, target, mode)) or digest not in ''.join(text.split()):
                raise ValueError(f'Report differs from the saved result for {case}')
            if any(term in text for term in (str(runs), str(Path.cwd()), 'file://', 'stdout', 'stderr')):
                raise ValueError(f'Private diagnostic field in report for {case}')
        print(f'{case}: saved result matches HTML and PDF')


if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] not in ('export', 'read'):
        raise SystemExit('Expected export or read')
    app = QApplication([])
    action = export if sys.argv[1] == 'export' else read
    action(Path.cwd() / 'received' / 'runs', Path.cwd() / 'summaries')
