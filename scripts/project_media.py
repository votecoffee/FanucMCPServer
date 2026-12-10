"""Capture the real offline GUI and render reproducible project artwork."""
import argparse
import base64
import io
import json
import os
from pathlib import Path
import shutil
import sys

ROOT = Path(sys._MEIPASS) if getattr(sys, 'frozen', False) else Path(__file__).resolve().parents[1]
if not getattr(sys, 'frozen', False):
    sys.path.insert(0, str(ROOT))


def application(work):
    """Use stock widgets/services with isolated settings and no external plugins."""
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PySide6.QtWidgets import QApplication
    from PySide6.QtGui import QFont, QFontDatabase
    from fanuc_workbench.core.settings import SettingsStore
    from fanuc_workbench.ui import main_window
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)

    class IsolatedSettings(SettingsStore):
        def __init__(self):
            self.path = work / 'profiles.json'
            self.preferences_path = work / 'desktop.json'
            self.legacy_path = work / 'absent-legacy-profiles.json'

    main_window.SettingsStore = IsolatedSettings
    app = QApplication.instance() or QApplication(['FanucMCPServer demo'])
    app.setApplicationName('FanucMCPServer')
    app.setOrganizationName('FanucMCPServerDemo')
    # The offscreen platform does not discover Windows system fonts itself.
    font_directory = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    for filename in ('segoeui.ttf', 'segoeuib.ttf', 'consola.ttf', 'consolab.ttf', 'arial.ttf'):
        path = font_directory / filename
        if path.is_file():
            QFontDatabase.addApplicationFont(str(path))
    if 'Segoe UI' not in QFontDatabase.families():
        raise RuntimeError('Windows Segoe UI fonts are required for readable demo capture')
    app.setFont(QFont('Segoe UI', 10))
    # External user plugins are not part of the stock distribution screenshot.
    original = main_window.MainWindow._load_external_plugins
    try:
        main_window.MainWindow._load_external_plugins = lambda self: None
        window = main_window.MainWindow()
    finally:
        main_window.MainWindow._load_external_plugins = original
    window.resize(1440, 900)
    window.show()
    app.processEvents()
    return app, window


def pipeline(app, window):
    """Execute ordinary view handlers; never populate results with invented rows."""
    from PySide6.QtGui import QFont
    from PySide6.QtWidgets import QTabWidget, QSplitter
    from PIL import Image
    from PySide6.QtCore import QBuffer, QIODevice

    # Relative paths keep public media independent of machine/user directories.
    previous_cwd = Path.cwd()
    fixture_root = window.settings.path.parent / 'workspace'
    for revision in ('baseline', 'current'):
        destination = fixture_root / 'examples/demo' / revision
        destination.mkdir(parents=True, exist_ok=True)
        for source in (ROOT / 'examples/demo' / revision).glob('*.LS'):
            shutil.copy2(source, destination / source.name)
    os.chdir(fixture_root)
    captures = []

    def capture(title, seconds):
        window.statusBar().showMessage('Synthetic saved backup  |  Offline analysis  |  No controller connection')
        app.processEvents()
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        assert window.grab().save(buffer, 'PNG')
        captures.append((title, seconds, Image.open(io.BytesIO(bytes(buffer.data()))).convert('RGB')))

    try:
        visible = {'Programs', 'Search / Analysis', 'Compare / Restore', 'Backup / History', 'Documentation'}
        for index in range(window.tabs.count()):
            window.tabs.setTabVisible(index, window.tabs.tabText(index) in visible)
        window.workspace = Path('examples/demo/current')
        window.refresh_workspace()
        assert window.programs.program.count() == 3
        assert len(window.search.refs) >= 15

        window.tabs.setCurrentWidget(window.programs)
        window.programs.program.setCurrentText('CELL_MAIN')
        window.programs.editor.setFont(QFont('Consolas', 11))
        assert '/PROG CELL_MAIN' in window.programs.editor.toPlainText()
        capture('01  OPEN A SAVED BACKUP  /  Inspect the LS program', 4)

        window.tabs.setCurrentWidget(window.search)
        sub = window.search.findChild(QTabWidget)
        sub.setCurrentIndex(0)
        for col, width in enumerate((125, 95, 145, 65, 165, 620)):
            window.search.search_table.setColumnWidth(col, width)
        capture('02  TRACE THE LOGIC  /  See real I/O and register references', 5)

        window.search.q.setText('DI[12]')
        assert window.search.search_table.rowCount() >= 2
        assert all(window.search.search_table.item(row, 1).text() == 'Read'
                   for row in range(window.search.search_table.rowCount()))
        capture('03  FIND SIGNAL DEPENDENCIES  /  Search the part-ready input', 4)

        sub.setCurrentIndex(1)
        window.search.dep_tree.expandAll()
        assert window.search.dep_tree.topLevelItemCount() >= 1
        capture('04  FOLLOW THE CALLS  /  CELL_MAIN to PICK_PART and PLACE_PART', 4)

        window.tabs.setCurrentWidget(window.compare_restore)
        window.compare_restore.old.setText('examples/demo/baseline')
        window.compare_restore.new.setText('examples/demo/current')
        window.compare_restore.run_compare()
        assert len(window.compare_restore.changes) == 2
        window.compare_restore.table.selectRow(0)
        window.compare_restore.show_detail(0)
        window.compare_restore.detail.setFont(QFont('Consolas', 11))
        split = window.compare_restore.detail.parentWidget()
        if isinstance(split, QSplitter):
            split.setSizes([140, 540])
        assert 'DI[12' in window.compare_restore.detail.toPlainText()
        capture('05  COMPARE REVISIONS  /  Review the changed part-ready condition', 4)
        window.compare_restore.table.selectRow(1)
        window.compare_restore.show_detail(1)
        assert 'CNT50' in window.compare_restore.detail.toPlainText()
        capture('06  REVIEW MOTION CHANGES  /  Check speed and termination settings', 3)
        return captures, {'programs': window.programs.program.count(),
                          'references': len(window.search.refs),
                          'part_ready_references': window.search.search_table.rowCount(),
                          'changed_files': len(window.compare_restore.changes),
                          'modified_ls_files': sum(c.status == 'Modified' for c in window.compare_restore.changes),
                          'metadata_only_files': sum(c.semantic for c in window.compare_restore.changes),
                          'duration_seconds': sum(seconds for _, seconds, _ in captures),
                          'data': 'Synthetic examples/demo; actual GUI/service results',
                          'controller_connections': 0}
    finally:
        os.chdir(previous_cwd)


def verify_package(destination):
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    try:
        from fanuc_workbench import __version__
        app, window = application(destination / 'settings')
        captures, report = pipeline(app, window)
        captures[1][2].save(destination / 'application.png')
        report.update(version=__version__, frozen=bool(getattr(sys, 'frozen', False)), status='passed')
        (destination / 'verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        window.close()
        app.processEvents()
        return 0
    except Exception:
        import traceback
        (destination / 'failure.txt').write_text(traceback.format_exc(), encoding='utf-8')
        return 1


def svg_png(source, destination, width, height):
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtCore import Qt
    renderer = QSvgRenderer(source.encode('utf-8'))
    if not renderer.isValid():
        raise ValueError('Invalid SVG composition')
    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    renderer.render(painter)
    painter.end()
    assert image.save(str(destination), 'PNG')


def brand(media, brand_dir):
    brand_dir.mkdir(parents=True, exist_ok=True)
    icon = base64.b64encode((ROOT / 'fanuc_workbench/resources/fanuc_mcp_server.png').read_bytes()).decode('ascii')
    screenshot = base64.b64encode((media / 'application.png').read_bytes()).decode('ascii')
    head = '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
    logo = head + f''' width="1000" height="180" viewBox="0 0 1000 180">
<rect width="1000" height="180" rx="20" fill="#ffffff"/>
<image x="18" y="8" width="164" height="164" xlink:href="data:image/png;base64,{icon}"/>
<text x="205" y="92" font-family="Segoe UI,Arial,sans-serif" font-size="66" font-weight="700" fill="#152432">FanucMCPServer</text>
<rect x="208" y="111" width="66" height="5" rx="2" fill="#ffca05"/>
<text x="294" y="126" font-family="Segoe UI,Arial,sans-serif" font-size="22" fill="#4b6070">ROBOT FILES · LOGIC · DIAGNOSTICS</text></svg>'''
    (brand_dir / 'logo.svg').write_text(logo + '\n', encoding='utf-8')
    svg_png(logo, brand_dir / 'logo.png', 1000, 180)
    preview = head + f''' width="1280" height="640" viewBox="0 0 1280 640">
<rect width="1280" height="640" fill="#111f2c"/>
<path d="M0 0H1280V8H0Z" fill="#ffca05"/>
<text x="64" y="76" font-family="Segoe UI,Arial,sans-serif" font-size="19" letter-spacing="3" fill="#ffca05">OPEN-SOURCE ROBOT ENGINEERING</text>
<text x="60" y="170" font-family="Segoe UI,Arial,sans-serif" font-size="76" font-weight="700" fill="#ffffff">FanucMCPServer</text>
<text x="64" y="230" font-family="Segoe UI,Arial,sans-serif" font-size="32" fill="#c4d3de">Turn saved robot files into answers.</text>
<rect x="1042" y="47" width="174" height="174" rx="20" fill="#ffffff"/>
<image x="1047" y="52" width="164" height="164" xlink:href="data:image/png;base64,{icon}"/>
<text x="64" y="329" font-family="Segoe UI,Arial,sans-serif" font-size="28" font-weight="700" fill="#ffffff">Files. Logic. Diagnostics.</text>
<text x="64" y="377" font-family="Segoe UI,Arial,sans-serif" font-size="23" fill="#c4d3de">Windows desktop + MCP services</text>
<text x="64" y="416" font-family="Segoe UI,Arial,sans-serif" font-size="23" fill="#c4d3de">Trace dependencies. Compare changes.</text>
<text x="64" y="465" font-family="Segoe UI,Arial,sans-serif" font-size="19" fill="#89a4b8">Independent project · MIT license</text>
<rect x="704" y="283" width="512" height="320" rx="10" fill="#324758"/>
<image x="712" y="291" width="496" height="310" preserveAspectRatio="xMidYMin meet" xlink:href="data:image/png;base64,{screenshot}"/>
<path d="M64 530H626" stroke="#365065" stroke-width="2"/>
<text x="64" y="575" font-family="Segoe UI,Arial,sans-serif" font-size="20" fill="#ffca05">BACKUP</text>
<text x="200" y="575" font-family="Segoe UI,Arial,sans-serif" font-size="22" fill="#7694aa">→</text>
<text x="246" y="575" font-family="Segoe UI,Arial,sans-serif" font-size="20" fill="#ffca05">TRACE</text>
<text x="365" y="575" font-family="Segoe UI,Arial,sans-serif" font-size="22" fill="#7694aa">→</text>
<text x="411" y="575" font-family="Segoe UI,Arial,sans-serif" font-size="20" fill="#ffca05">COMPARE</text></svg>'''
    (brand_dir / 'social-preview.svg').write_text(preview + '\n', encoding='utf-8')
    svg_png(preview, brand_dir / 'social-preview.png', 1280, 640)
    assert (brand_dir / 'social-preview.png').stat().st_size < 1_000_000


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--media', type=Path, default=ROOT / 'docs/media')
    parser.add_argument('--brand', type=Path, default=ROOT / 'docs/brand')
    parser.add_argument('--work', required=True, type=Path, help='Isolated settings directory')
    args = parser.parse_args()
    from PIL import Image, ImageDraw, ImageFont
    app, window = application(args.work)
    captures, report = pipeline(app, window)
    args.media.mkdir(parents=True, exist_ok=True)
    captures[1][2].save(args.media / 'application.png', optimize=True)
    frames = []
    font = ImageFont.truetype('segoeuib.ttf', 22)
    small = ImageFont.truetype('segoeui.ttf', 16)
    width = 1200
    total_frames = report['duration_seconds'] * 4
    frame_number = 0
    for title, seconds, capture in captures:
        screenshot = capture.resize((width, 750), Image.Resampling.LANCZOS)
        for _ in range(seconds * 4):
            frame = Image.new('RGB', (width, 840), '#111f2c')
            draw = ImageDraw.Draw(frame)
            draw.text((26, 12), title, fill='white', font=font)
            draw.text((26, 46), 'FanucMCPServer  ·  Synthetic saved-backup demo  ·  Offline', fill='#bdd0df', font=small)
            frame.paste(screenshot, (0, 90))
            frame_number += 1
            draw.rectangle((0, 83, int(width * frame_number / total_frames), 89), fill='#ffca05')
            frames.append(frame.quantize(colors=192, dither=Image.Dither.NONE))
    frames[0].save(args.media / 'offline-pipeline.gif', save_all=True, append_images=frames[1:],
                   duration=250, loop=0, optimize=True, disposal=1)
    brand(args.media, args.brand)
    (args.work / 'media-verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    window.close()
    app.processEvents()
    print(json.dumps(report))


if __name__ == '__main__':
    main()
