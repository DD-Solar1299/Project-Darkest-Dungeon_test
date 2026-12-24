"""Console-free entry point; logging starts before Qt or application imports."""
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys
import threading


def app_data_root():
    if sys.platform == 'win32':
        base = os.environ.get('LOCALAPPDATA')
        if not base or not Path(base).is_absolute():
            raise OSError('LOCALAPPDATA is unavailable')
        return Path(base) / 'DDViewer'
    if sys.platform == 'darwin':
        base = Path.home() / 'Library' / 'Application Support'
    else:
        base = Path(os.environ.get('XDG_DATA_HOME') or '')
        if not base.is_absolute():       # the XDG rules say to ignore a relative path
            base = Path.home() / '.local/share'
    return Path(os.path.realpath(base / 'DDViewer'))     # a home folder may be reached through a link


def configure_logging(root):
    folder = root / 'logs'
    folder.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(folder / 'dd-viewer.log', maxBytes=2*1024*1024,
                                  backupCount=3, encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
    logger = logging.getLogger('dd_viewer')
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    return logger, handler


def show_error(message):
    if sys.platform == 'win32':
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, message, 'DD Viewer — 실행 오류 / Error', 0x10)
        return
    if sys.stderr is not None:
        print(message, file=sys.stderr)
    # Started from a menu or the Finder there is no terminal to read; tests and --smoke must not wait for a click.
    if (getattr(sys, 'frozen', False) and '--smoke' not in sys.argv
            and threading.current_thread() is threading.main_thread()):
        try:
            from PySide6.QtWidgets import QApplication, QMessageBox
            app = QApplication.instance() or QApplication(sys.argv[:1])  # noqa: F841  keeps it alive for the box
            QMessageBox.critical(None, 'DD Viewer — 실행 오류 / Error', message)
        except Exception:
            pass


def restore_library_path():
    """The Linux package points LD_LIBRARY_PATH at its own libraries. The browser, the file manager and other
    programs opened from here need the value from before."""
    if getattr(sys, 'frozen', False) and sys.platform.startswith('linux'):
        before = os.environ.pop('LD_LIBRARY_PATH_ORIG', None)
        if before is None:
            os.environ.pop('LD_LIBRARY_PATH', None)
        else:
            os.environ['LD_LIBRARY_PATH'] = before


def main():
    logger = handler = None
    restore_library_path()
    try:
        root = app_data_root()
        logger, handler = configure_logging(root)
        logger.info('Application starting; Python %s', sys.version.split()[0])
        from dd_viewer.bootstrap import main as run
        previous_hook = sys.excepthook
        def report(kind, value, traceback):
            logger.error('Unhandled application exception', exc_info=(kind, value, traceback))
            show_error('작업 중 오류가 발생했습니다. 로그를 확인한 뒤 다시 실행해 주세요.\n'
                       'Something went wrong. Check the log, then start the program again.\n'
                       + str(root / 'logs' / 'dd-viewer.log'))
        sys.excepthook = report
        try:
            return run(app_root=root)
        finally:
            sys.excepthook = previous_hook
    except Exception as exc:
        if logger:
            logger.exception('Application initialization failed')
        show_error('DD Viewer를 시작하지 못했습니다. / DD Viewer could not start.\n' + str(exc) +
                   '\n설치 파일로 복구하거나 로그를 확인해 주세요.\n'
                   'Repair it with the installer, or check the log.\n' +
                   (str(root / 'logs' / 'dd-viewer.log') if logger else '로그 폴더를 만들 수 없습니다. / The log folder could not be made.'))
        return 1
    finally:
        if logger:
            logger.info('Application stopped')
            logger.removeHandler(handler)
            handler.close()


if __name__ == '__main__':
    raise SystemExit(main())
