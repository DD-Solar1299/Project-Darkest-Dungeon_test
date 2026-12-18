"""Verify the built wheel in a clean environment outside the source checkout."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import venv


def main():
    dist = Path(sys.argv[1]).resolve()
    wheels = sorted(dist.glob("dd_viewer-*.whl"))
    if len(wheels) != 1:
        raise RuntimeError(f"expected exactly one dd_viewer wheel, got {len(wheels)}")
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    with tempfile.TemporaryDirectory(prefix="dd-wheel-") as temp:
        target = Path(temp)
        venv.EnvBuilder(with_pip=True).create(target / "venv")
        python = target / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        subprocess.run(
            [str(python), "-I", "-m", "pip", "install", "--no-index", "--no-deps", str(wheels[0])],
            check=True, cwd=target, env=env,
        )
        script = (
            "from pathlib import Path; import sys; "
            "import dd_viewer.shared.models as m; "
            "import dd_viewer.shared.contracts as c; "
            "from dd_viewer.shared.errors import ErrorInfo; "
            "assert Path(m.__file__).is_relative_to(Path(sys.prefix)); "
            "assert Path(c.__file__).is_relative_to(Path(sys.prefix)); "
            "assert m.HeroData(data_id='crusader').data_id == 'crusader'; "
            "assert c.Result(c.ResultStatus.OK, []).data == (); "
            "assert not any(n.split('.')[0] in {'backend','PySide6','PyQt6','sqlite3'} for n in sys.modules); "
            "print('Installed wheel model/contract imports and pure DTO smoke PASS'); "
            "from dd_viewer.backend.services.common.source import SourceService; "
            "from dd_viewer.backend.services.common.scanner import ScannerService; "
            "from dd_viewer.backend.services.common.parser import ParserService; "
            "from dd_viewer.backend.services.common.index import IndexService; "
            "from dd_viewer.backend.services.common.localization import LocalizationService; "
            "from dd_viewer.backend.services.common.relations import RelationService; "
            "from dd_viewer.backend.services.common.resources import ResourceService; "
            "print('Installed wheel data pipeline adapter imports PASS')"
        )
        subprocess.run([str(python), "-I", "-c", script], check=True, cwd=target, env=env)
        # Execute product feature smoke as text with -I outside the source checkout.
        # The smoke module itself imports only installed dd_viewer, not pytest or Qt.
        smoke = Path(__file__).with_name("installed_data_smoke.py").read_text(encoding="utf-8")
        subprocess.run([str(python), "-I", "-c", smoke], check=True, cwd=target, env=env)


if __name__ == "__main__":
    main()
