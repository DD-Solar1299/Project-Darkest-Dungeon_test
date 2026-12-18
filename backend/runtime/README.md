# Runtime notes (Phase 1)

- Target Spine versions: **2.1.25 / 2.1.27**
- Prefer reuse of DDTools WebGL renderer path (`web/renderer.js`) via QWebEngineView if packaging allows
- Backend provides `SpineResourceSet` (paths + animation_names + version)
- Pose evaluation / bone world transforms for overlay come from Runtime, not from inventing vector data
- Playback is **time-based** (Play/Pause/Stop/Reset/Loop/Speed/Seek/Flip)
- Previous/Next frame only when fixed Δt or keyframe times exist

## [NEEDED]

- Real `.skel` load test on installed game data
- PySide6 + QWebEngineView size / license confirmation (Notion remaining verification)

## [OUT]

- Arbitrary Vector Overlay without DD1 evidence
