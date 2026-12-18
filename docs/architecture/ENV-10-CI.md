# ENV-10 — CI policy (approved)

Windows x64 PR checks for main and environment integration branch; manual dispatch configured. No push trigger; path filters exclude unrelated paths, but cumulative PR diffs may trigger docs-only commits. Concurrency cancels superseded runs; read-only token; 15-minute timeout. Install requirements-windows.lock, fail on pip check error, verify imports/versions, compile, pytest, actual offscreen entrypoint smoke and wheel build.

CI run 47119387217, tested head 936775531dbfef56f1720684f8e1335adab07042: SUCCESS; 9 tests passed (0.04s), pip check, imports, compile, python -m dd_viewer --smoke and wheel build passed.

Final closeout revision requires fresh CI before merge. Existing tests include stubs, not feature acceptance. Legacy backend not packaged; no EXE, release or artifact upload. Isolated setuptools range and action SHA pins remain provisional. Manual dispatch may require workflow on default branch. Do not make path-filtered workflow an unconditional required check without handling skipped runs.
