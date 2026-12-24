# ראיו, מלך הגיימינג

Satirical gamer-kid vlog, 42.9 s, 30 fps, 1920x1080 and 1080x1920. Cut-out puppet animation built from the character art in `src/`.

- `work/timeline.py`: shots, dialogue clips, word timings, subtitles (change timing or text here)
- `work/engine.py`: puppet rig (mouth, blink, gaze, head, hands), `work/film.py`: shots for both formats
- `work/audio.py`: voices (ElevenLabs takes a1-a3.mp3), synthesized music and SFX

Build, from `work/`. Needs numpy, scipy, opencv, skia-python, onnxruntime, python-bidi, torch (2.8 for the LaMa steps), and the
RealESRGAN_x4plus_anime_6B, isnet-anime and big-lama weights from their GitHub releases:
`prep2.py`, `prep3.py 0`, `prep3.py 1`, `masks.py`, `plate2.py`, `sprites.py`, `fixA.py`, `mouths.py`, `mouths2.py`, then
`python3 -c "import cv2,numpy as np;np.save('A_kid.npy',cv2.imread('F_desk.png',0)>60)"`, `audio.py`, `render.sh`.
Check frames with `python3 film.py h|v sheet [frames]`.

## Version 2: lip sync and camera angles
- `work/visemes.py`: Hebrew words -> phonemes -> mouth shapes, blended, with a moving jaw
- `src/angles.png`: side, low, high and behind-the-back drawings (generated with ElevenLabs from `src/desk.jpg` and `src/throw.jpg`); `angles.py`, `angles2.py`, `angles3.py` upscale and cut them (they read the sheet from `../dl/ang.png`), `layers.py back` prepares the phone shot
- `work/cutouts/`: final hand-corrected masks (`F_*.png`) for those four angles; copy them next to the scripts after `angles3.py`
- `C_side`, `C_low`, `C_high` (mouth-free patches) are in `work/cutouts/` too
