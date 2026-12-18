# ENV-12 — Initial environment verification

2026-12-03. Historical CI run 47115652789 at d46445b passed initial widget smoke and 9 tests. Superseded by actual entrypoint verification below.

CI run 47119387217, tested head 936775531dbfef56f1720684f8e1335adab07042: SUCCESS; 9 tests passed (0.04s), pip check, imports, compile, python -m dd_viewer --smoke and wheel build passed.

Windows x64 Python 3.14.10, PySide6 6.11.3, pytest 9.2.0, SQLite 3.50.4. Codex recorded clean local installation from 10-pin Windows lock and 9 tests passed. ENV-11 Figma Page 2: 12 sections, 27 frames, Home v1 detailed design placeholder, 05–09 sidebar-only; Page 1 preserved. No detailed UI implemented.

Deferred: selective legacy migration, original-data protection acceptance tests, Codex automatic instruction discovery (manual reference required), isolated build backend/action pins, GUI dependency packaging and Windows EXE. DD1 technical and license gates remain; no actual feature acceptance.

User approved environment closeout and squash merge after PR-R01–06 corrections and latest CI. Final CI and merge evidence in PR #1; do not infer success before actual result. Environment baseline is not product acceptance.
