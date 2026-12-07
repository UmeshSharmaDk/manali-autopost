# Manali auto-post

Every day a scheduled Claude task researches a Manali/Himachal topic, writes a Hindi script and pushes
`content/queue/YYYY-MM-DD.json`. That push starts a GitHub Action which:

1. **Renders** a 1080×1920 short: free Microsoft neural voice (edge-tts), your own clips or free Pixabay
   stock footage, burned-in Hindi subtitles and optional background music (FFmpeg).
2. **Publishes** it to YouTube Shorts, Facebook Reels and Instagram Reels through their official free APIs.

Every tool here is free. Rendering uses about 3–5 Actions minutes a day.

```
content/queue/   new scripts go here (one push = one video)
content/example.json   the format Claude writes
assets/clips/    your own footage: hotel, rooms, views (descriptive names like room-mountain-view.mp4)
assets/music/    royalty-free background music .mp3 (e.g. from Pixabay Music), picked at random
PROMPT.md        Claude's daily brief: edit it to change tone, language or topics
```

---

## Setup (about 1 hour, once)

### 1. Create the repo
Create a new GitHub repo (e.g. `manali-autopost`) and push these files.
**Public is recommended:** on GitHub's free plan the "approve before posting" step (step 6) only works on
public repos. Your keys live in GitHub Secrets and are never visible, even in a public repo.

### 2. Pixabay key (stock footage)
Sign up at pixabay.com (free) → open pixabay.com/api/docs/ while logged in → your key is shown under
**Parameters → key**. Repo → **Settings → Secrets and variables → Actions → New repository secret**:
`PIXABAY_API_KEY`. (A `PEXELS_API_KEY` also works if you have one; Pixabay is used when both are set.)

### 3. First test (no posting yet)
Copy `content/example.json` to `content/queue/test-1.json`, then commit and push.
Open the **Actions** tab, wait for **render** to finish, and download the `videos` artifact to watch the
video. The publish job will report every platform as "skipped" because no platform secrets are set yet.

### 4. YouTube
1. console.cloud.google.com → new project → **APIs & Services → Library** → enable **YouTube Data API v3**.
2. **OAuth consent screen**: set it to External, add the scope `.../auth/youtube.upload`, and add your own
   Google account as a test user. Then click **Publish app → In production**. You don't need verification
   for your own channel. If you skip this, the token stops working after 7 days.
3. **Credentials → Create OAuth client ID → Web application**, with the redirect URI
   `https://developers.google.com/oauthplayground`.
4. Open developers.google.com/oauthplayground → ⚙️ → tick **Use your own OAuth credentials** → paste your
   client ID and secret → in the scope box type `https://www.googleapis.com/auth/youtube.upload` →
   **Authorize** (sign in with the account that owns the channel; click through the "unverified app"
   warning) → **Exchange authorization code for tokens** → copy the **refresh token**.
5. Add these secrets: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
   For the first try, also add a **variable** (not a secret) `YT_PRIVACY` = `private`. Delete it once
   uploads work, so videos go public.

### 5. Facebook Page + Instagram
Requirements: your Instagram account is a **Professional** account (Business or Creator) and is linked to
your hotel's **Facebook Page**.
1. developers.facebook.com → **Create app** → type **Business** → add the products for managing Pages
   and Instagram content publishing. While you only post to your own accounts, the app can stay in
   development mode, so no app review is needed.
2. **Tools → Graph API Explorer** → choose your app → **User token** with these permissions:
   `pages_show_list, pages_read_engagement, pages_manage_posts, instagram_basic,
   instagram_content_publish, business_management` → Generate.
3. **Tools → Access Token Debugger** → paste the token → **Extend Access Token** → copy the long-lived token.
4. Back in Graph API Explorer, paste the long-lived token and run `GET me/accounts`.
   For your page, copy `id` into the secret `FB_PAGE_ID` and `access_token` into the secret
   `FB_PAGE_TOKEN`. A page token made from a long-lived token does not expire.
5. Run `GET <FB_PAGE_ID>?fields=instagram_business_account` and copy its `id` into the secret `IG_USER_ID`.

### 6. Approve before posting (recommended for the first weeks)
Repo **Settings → Environments → New environment** named `publish` → **Required reviewers** → add yourself.
After each render, GitHub notifies you (email or the GitHub mobile app). Watch the video in the artifact,
then tap **Approve** to post or **Reject** to skip it. For fully automatic posting, remove the reviewer.

### 7. Your own footage and music
- Put short vertical or horizontal `.mp4` clips in `assets/clips/` with names that describe them
  (`hotel-exterior.mp4`, `room-snow-view.mp4`, `breakfast-terrace.mp4`). Claude uses them when they fit
  the script. Your own footage does much better than stock and keeps YouTube from treating the channel as
  mass-produced.
- Put royalty-free `.mp3` files in `assets/music/`. Leave the folder empty for voice only.

### 8. Fill in the hotel details in `PROMPT.md`, then the daily Claude task is switched on.

---

## Re-run or fix a video
Edit the JSON, then go to **Actions → Render and publish → Run workflow** and enter the file path.
To change the voice, set `"voice"` in the JSON: `hi-IN-MadhurNeural` (male), `hi-IN-SwaraNeural`
(female), or `en-IN-PrabhatNeural` / `en-IN-NeerjaNeural` for English.

## Offline check
`python test_render.py` renders a dummy video without network or TTS (only FFmpeg is needed).
