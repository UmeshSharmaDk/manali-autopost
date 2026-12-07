"""Upload every out/*.mp4 (with its .json) to YouTube Shorts, Facebook Reels and Instagram Reels.

Platforms are skipped if their secrets are not set, so you can enable them one at a time.
"""
import json, os, sys, time
from pathlib import Path

import requests

GRAPH = "https://graph.facebook.com/v25.0"
env = os.environ.get


def youtube(video, d):
    tok = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": env("YT_CLIENT_ID"), "client_secret": env("YT_CLIENT_SECRET"),
        "refresh_token": env("YT_REFRESH_TOKEN"), "grant_type": "refresh_token"}, timeout=30)
    tok.raise_for_status()
    auth = {"Authorization": f"Bearer {tok.json()['access_token']}"}
    yt = d["youtube"]
    meta = {"snippet": {"title": yt["title"][:100], "description": yt["description"],
                        "tags": yt.get("tags", []), "categoryId": "19"},  # 19 = Travel & Events
            "status": {"privacyStatus": env("YT_PRIVACY", "public"), "selfDeclaredMadeForKids": False}}
    start = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        headers={**auth, "X-Upload-Content-Type": "video/mp4",
                 "X-Upload-Content-Length": str(video.stat().st_size)}, json=meta, timeout=30)
    start.raise_for_status()
    r = requests.put(start.headers["Location"], headers={**auth, "Content-Type": "video/mp4"},
                     data=video.read_bytes(), timeout=600)
    r.raise_for_status()
    return f"https://youtube.com/shorts/{r.json()['id']}"


def facebook(video, d):
    page, tok = env("FB_PAGE_ID"), env("FB_PAGE_TOKEN")
    s = requests.post(f"{GRAPH}/{page}/video_reels", data={"upload_phase": "start", "access_token": tok}, timeout=30)
    s.raise_for_status()
    vid = s.json()["video_id"]
    requests.post(s.json()["upload_url"], data=video.read_bytes(), timeout=600, headers={
        "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(video.stat().st_size)}).raise_for_status()
    requests.post(f"{GRAPH}/{page}/video_reels", timeout=60, data={
        "upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
        "description": d["caption"], "access_token": tok}).raise_for_status()
    return f"https://facebook.com/reel/{vid}"


def instagram(video, d):
    ig, tok = env("IG_USER_ID"), env("FB_PAGE_TOKEN")
    c = requests.post(f"{GRAPH}/{ig}/media", timeout=30, data={
        "media_type": "REELS", "upload_type": "resumable", "caption": d["caption"][:2200],
        "share_to_feed": "true", "access_token": tok})
    c.raise_for_status()
    cid = c.json()["id"]
    requests.post(c.json()["uri"], data=video.read_bytes(), timeout=600, headers={
        "Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(video.stat().st_size)}).raise_for_status()
    for _ in range(60):  # Meta processes the video before it can be published
        st = requests.get(f"{GRAPH}/{cid}", params={"fields": "status_code", "access_token": tok}, timeout=30).json()
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram processing failed: {st}")
        time.sleep(10)
    else:
        raise TimeoutError("Instagram took >10 min to process the video")
    p = requests.post(f"{GRAPH}/{ig}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60)
    p.raise_for_status()
    return f"instagram media {p.json()['id']}"


PLATFORMS = [("YouTube", youtube, "YT_REFRESH_TOKEN"), ("Facebook", facebook, "FB_PAGE_ID"),
             ("Instagram", instagram, "IG_USER_ID")]

if __name__ == "__main__":
    failed = False
    for video in sorted(Path("out").glob("*.mp4")):
        d = json.loads(video.with_suffix(".json").read_text(encoding="utf-8"))
        for name, fn, key in PLATFORMS:
            if not env(key):
                print(f"- {name}: skipped (no {key} secret)")
                continue
            try:  # one platform failing must not stop the others
                print(f"✓ {name}: {fn(video, d)}")
            except Exception as e:
                failed = True
                body = getattr(getattr(e, "response", None), "text", "")
                print(f"✗ {name}: {e} {body}")
    sys.exit(1 if failed else 0)
