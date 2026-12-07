"""Render a vertical short from a content JSON: TTS voiceover + stock/own clips + burned subtitles.

Usage: python make_video.py content/queue/2026-12-08.json [more.json ...]
Output: out/<name>.mp4 and out/<name>.json
"""
import asyncio, json, os, random, shutil, subprocess, sys
from pathlib import Path

import requests

W, H, FPS = 1080, 1920, 30
DEFAULT_VOICE = "hi-IN-MadhurNeural"
OWN_CLIPS = Path("assets/clips")
MUSIC = Path("assets/music")
OUT = Path("out")


def ff(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return float(r.stdout)


async def _tts(text, voice, mp3):
    import edge_tts
    words = []
    with open(mp3, "wb") as f:
        async for c in edge_tts.Communicate(text, voice, boundary="WordBoundary").stream():
            if c["type"] == "audio":
                f.write(c["data"])
            elif c["type"] == "WordBoundary":
                s = c["offset"] / 1e7  # 100ns units -> seconds
                words.append((s, s + c["duration"] / 1e7, c["text"]))
    return words


def tts(text, voice, mp3):
    """Returns [(start, end, word)]. Swapped out in self-test."""
    return asyncio.run(_tts(text, voice, mp3))


def stock_clip(query, dest):
    return pixabay_clip(query, dest) if os.environ.get("PIXABAY_API_KEY") else pexels_clip(query, dest)


def pixabay_clip(query, dest):
    r = requests.get("https://pixabay.com/api/videos/", timeout=30, params={
        "key": os.environ["PIXABAY_API_KEY"], "q": query, "per_page": 10, "safesearch": "true"})
    r.raise_for_status()
    hits = r.json()["hits"]
    if not hits:
        raise RuntimeError(f"No Pixabay result for '{query}'")
    v = random.choice(hits[:5])["videos"]
    url = next(v[s]["url"] for s in ("large", "medium", "small") if v.get(s, {}).get("url"))
    with requests.get(url, stream=True, timeout=120) as res, open(dest, "wb") as f:
        res.raise_for_status()
        shutil.copyfileobj(res.raw, f)
    return dest


def pexels_clip(query, dest):
    r = requests.get("https://api.pexels.com/videos/search",
                     params={"query": query, "orientation": "portrait", "per_page": 10},
                     headers={"Authorization": os.environ["PEXELS_API_KEY"]}, timeout=30)
    r.raise_for_status()
    videos = r.json()["videos"]
    if not videos:
        raise RuntimeError(f"No Pexels result for '{query}'")
    files = [f for f in random.choice(videos[:5])["video_files"]
             if f.get("height") and f["height"] >= f["width"] and f["height"] >= 1280]
    files = files or random.choice(videos)["video_files"]
    best = min(files, key=lambda f: abs((f.get("height") or 0) - H))
    with requests.get(best["link"], stream=True, timeout=120) as v, open(dest, "wb") as f:
        v.raise_for_status()
        shutil.copyfileobj(v.raw, f)
    return dest


def ass_time(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02}:{t % 60:05.2f}"


def write_ass(words, path, per_line=3):
    head = f"""[Script Info]
PlayResX: {W}
PlayResY: {H}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginV
Style: D,Noto Sans Devanagari,78,&H00FFFFFF,&H00000000,&H64000000,1,1,5,2,2,520

[Events]
Format: Layer, Start, End, Style, Text
"""
    lines = []
    for i in range(0, len(words), per_line):
        chunk = words[i:i + per_line]
        end = words[i + per_line][0] if i + per_line < len(words) else chunk[-1][1]
        text = " ".join(w for _, _, w in chunk).upper()
        lines.append(f"Dialogue: 0,{ass_time(chunk[0][0])},{ass_time(end)},D,{text}")
    Path(path).write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


def render(json_path):
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    name = Path(json_path).stem
    work = OUT / f"_{name}"
    work.mkdir(parents=True, exist_ok=True)
    voice = data.get("voice", DEFAULT_VOICE)

    all_words, t0, vlist, alist = [], 0.0, [], []
    for i, sc in enumerate(data["scenes"]):
        mp3 = work / f"a{i}.mp3"
        all_words += [(s + t0, e + t0, w) for s, e, w in tts(sc["text"], voice, mp3)]
        d = duration(mp3) + 0.25  # small breath between scenes
        src = OWN_CLIPS / sc["clip"] if sc.get("clip") else stock_clip(sc["query"], work / f"src{i}.mp4")
        clip = work / f"v{i}.mp4"
        ff("-stream_loop", "-1", "-i", str(src), "-t", f"{d:.3f}", "-an",
           "-vf", f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1",
           "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", str(clip))
        padded = work / f"p{i}.m4a"
        ff("-i", str(mp3), "-af", f"apad=whole_dur={d:.3f}", "-ar", "44100", "-ac", "2", "-c:a", "aac", str(padded))
        vlist.append(clip); alist.append(padded); t0 += d

    for lst, items in (("v.txt", vlist), ("a.txt", alist)):
        (work / lst).write_text("".join(f"file '{p.resolve()}'\n" for p in items))
    ff("-f", "concat", "-safe", "0", "-i", str(work / "v.txt"), "-c", "copy", str(work / "video.mp4"))
    ff("-f", "concat", "-safe", "0", "-i", str(work / "a.txt"), "-c", "copy", str(work / "voice.m4a"))
    write_ass(all_words, work / "subs.ass")

    out = OUT / f"{name}.mp4"
    music = sorted(MUSIC.glob("*.mp3"))
    args = ["-i", str(work / "video.mp4"), "-i", str(work / "voice.m4a")]
    if music:
        args += ["-stream_loop", "-1", "-i", str(random.choice(music)), "-filter_complex",
                 "[2:a]volume=0.12[m];[1:a][m]amix=inputs=2:duration=first[a]", "-map", "0:v", "-map", "[a]"]
    else:
        args += ["-map", "0:v", "-map", "1:a"]
    ff(*args, "-vf", f"subtitles={work / 'subs.ass'}", "-c:v", "libx264", "-preset", "veryfast",
       "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest",
       "-movflags", "+faststart", str(out))
    shutil.copy(json_path, OUT / f"{name}.json")
    shutil.rmtree(work)
    print(f"Rendered {out} ({duration(out):.1f}s)")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        render(p)
