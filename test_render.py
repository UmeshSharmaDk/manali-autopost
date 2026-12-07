"""Offline self-check of the render pipeline (no network, no TTS): python test_render.py"""
import json
from pathlib import Path

import make_video as mv


def fake_tts(text, voice, mp3):
    words = text.split()
    mv.ff("-f", "lavfi", "-i", "sine=frequency=440", "-t", str(len(words) * 0.4), str(mp3))
    return [(i * 0.4, i * 0.4 + 0.35, w) for i, w in enumerate(words)]


mv.tts = fake_tts
mv.OWN_CLIPS = Path("out/_testclips"); mv.OWN_CLIPS.mkdir(parents=True, exist_ok=True)
mv.ff("-f", "lavfi", "-i", "testsrc=size=1920x1080:rate=30", "-t", "2", str(mv.OWN_CLIPS / "land.mp4"))
spec = Path("_test.json")
spec.write_text(json.dumps({"scenes": [
    {"text": "मनाली में बर्फ़ देखने का सबसे अच्छा समय", "clip": "land.mp4"},
    {"text": "Solang valley jaldi pahuncho", "clip": "land.mp4"}]}, ensure_ascii=False), encoding="utf-8")
mv.render(spec)
d = mv.duration("out/_test.mp4")
assert 5 < d < 6, d  # 12 words x 0.4s + 2 pauses
spec.unlink(); print("OK", d)
