# Motion libraries (studio)

Browser animation engines for seek(t) film pages. Which one to use for which shot: the `explainer-video` skill,
`references/motion-libraries.md`.

| Library | Version | Demo |
|---|---|---|
| anime.js | 4.5.0 | demos/anime.html |
| Motion | 14.14.0 | demos/motion.html |
| three.js | 0.187.0 | demos/three.html |
| lottie-web | 5.13.0 | demos/lottie.html |
| Konva | 10.11.0 | demos/konva.html |
| two.js | 0.8.24 | demos/two.html |
| Proton | 7.1.5 | demos/proton.html |
| gifenc | 1.0.3 | encoded in test.mjs (konva, proton) |

Install (terminal panel): `cd tools/motion-libs && npm install`
Test (terminal panel): `source tools/env.sh && node tools/motion-libs/test.mjs`

Last test, 29 Nov 2026: all 9 PASS (frame-exact on re-seek, frames move); gifenc 24 frames at 540 px in about 0.4 s.

## Manim (Python, in the studio venv)
Manim 0.22.1, installed 29 Nov 2026 after `brew install cairo pango pkg-config` (Homebrew); PyAV stayed at 15.1.0,
so faster-whisper still works. Test scene: `manim/test_scene.py` (bars grow, a counter, an equation), 6 s at 720p in
about 2 s. It runs inside Claude's sandbox.

```bash
source tools/env.sh
tools/venv/bin/python -W ignore -m manim -qm --disable_caching --media_dir tools/motion-libs/out/manim tools/motion-libs/manim/test_scene.py StudioTest
```
`-qm` = 720p30, `-qh` = 1080p60, `-qk` = 4K. Output: `out/manim/videos/<file>/<quality>/<Scene>.mp4`; last test copy
in `out/manim-test.mp4`. No LaTeX on this Mac: `MathTex`, `Tex`, `DecimalNumber` and `Integer` crash with
"No such file or directory: 'latex'". Use `Text` for equations and counters (see the test scene), or install MacTeX
(about 5 GB, ask first).
