"""Console-free entry point; logging starts before Qt or application imports."""
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import sys


def app_data_root():
    if sys.platform == 'win32':
        base = os.environ.get('LOCALAPPDATA')
        if not base or not Path(base).is_absolute():
            raise OSError('LOCALAPPDATA is unavailable')
        return Path(base) / 'DDViewer'
    if sys.platform == 'darwin':
        return Path.home() / 'Library' / 'Application Support' / 'DDViewer'
    return Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share'))) / 'DDViewer'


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
    elif sys.stderr is not None:
        print(message, file=sys.stderr)


def main():
    logger = handler = None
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
