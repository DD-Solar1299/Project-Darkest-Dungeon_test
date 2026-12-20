"""FA08 process restart and launcher-failure evidence, synthetic app data only."""
import json
from pathlib import Path
import subprocess
import sys


def test_current_installed_preferences_survive_separate_python_processes(tmp_path):
    # -I ensures the installed wheel, not PYTHONPATH, provides the product.
    writer = r'''
import json,sys
from dataclasses import replace
from uuid import UUID
from dd_viewer.backend.settings.app_preferences import AppPreferencesStorage
from dd_viewer.backend.services.common.favorites import FavoriteService
from dd_viewer.shared.models.preferences import SettingsSnapshot,FavoriteTarget,FavoriteKind,Pin
from dd_viewer.shared.models.identity import RecordRef,SourceType
s=AppPreferencesStorage(sys.argv[1],SettingsSnapshot())
old=s.settings();s.replace_settings(old,replace(old,revision=1,theme='light',ui_language='koreana',game_language='koreana',search_mode='enter',history_enabled=False))
f=FavoriteService(s,menu_routes=('home',))
r=RecordRef('hero_class',UUID(int=10),'synthetic',SourceType.LOCAL_MOD,UUID(int=11),record_revision=2)
assert f.add(FavoriteTarget(FavoriteKind.RECORD,record_ref=r),expected_revision=0).data.revision==1
assert f.set_pin(Pin('hero.list',r),True,expected_revision=1).data.revision==2
for getter,setter in ((s.build_library,s.replace_build_library),(s.registered_relations,s.replace_registered_relations),(s.comic_library,s.replace_comic_library)):
 old=getter();setter(old,replace(old,revision=1))
print('WRITTEN')
'''
    reader = r'''
import json,sys
from dd_viewer.backend.settings.app_preferences import AppPreferencesStorage
from dd_viewer.shared.models.preferences import SettingsSnapshot
s=AppPreferencesStorage(sys.argv[1],SettingsSnapshot());v=s.settings();f=s.favorites()
assert (v.theme,v.ui_language,v.game_language,v.search_mode,v.history_enabled)==('light','koreana','koreana','enter',False)
assert f.entries[0].target.record_ref==f.pins[0].record_ref
assert f.pins[0].record_ref.record_id.int==10 and f.pins[0].record_ref.source_id.int==11
assert f.pins[0].record_ref.record_revision==2
assert (s.build_library().revision,s.registered_relations().revision,s.comic_library().revision)==(1,1,1)
assert s.history()==()
print(json.dumps({'revision':v.revision,'favorites':len(f.entries),'pins':len(f.pins)}))
'''
    root = tmp_path / '한글 앱 설정'
    written = subprocess.run([sys.executable, '-I', '-c', writer, str(root)],
                             cwd=tmp_path, check=True, capture_output=True, text=True)
    assert written.stdout.strip() == 'WRITTEN'
    read = subprocess.run([sys.executable, '-I', '-c', reader, str(root)],
                          cwd=tmp_path, check=True, capture_output=True, text=True)
    assert json.loads(read.stdout) == {'revision': 1, 'favorites': 1, 'pins': 1}


def test_launcher_initialization_failure_logs_and_explains_recovery(tmp_path, monkeypatch):
    import dd_viewer.launcher as launcher
    import dd_viewer.bootstrap as bootstrap
    messages = []
    previous = sys.excepthook
    monkeypatch.setattr(launcher, 'app_data_root', lambda: tmp_path / '앱')
    monkeypatch.setattr(launcher, 'show_error', messages.append)

    def initialization_failure(**kwargs):
        assert kwargs['app_root'] == tmp_path / '앱'
        raise RuntimeError('synthetic initialization failure')

    monkeypatch.setattr(bootstrap, 'main', initialization_failure)
    assert launcher.main() == 1
    assert sys.excepthook is previous
    path = tmp_path / '앱' / 'logs' / 'dd-viewer.log'
    log = path.read_text(encoding='utf-8')
    assert 'Application starting' in log and 'Application stopped' in log
    assert 'Application initialization failed' in log and 'synthetic initialization failure' in log
    assert len(messages) == 1 and str(path) in messages[0] and '복구' in messages[0]
