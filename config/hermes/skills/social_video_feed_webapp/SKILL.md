---
name: social_video_feed_webapp
description: Use when building a self-hosted social video feed app.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    category: software-development
    tags: [Webapp, Video, yt-dlp, TikTok, Local]
    related_skills: [layout_and_component_craft, design_foundations_and_tokens]
---

# Social video feed web app

Builds a local web app that fetches third-party social video (TikTok and any yt-dlp site) and plays it in a feed the user owns: stdlib HTTP backend, static frontend, per-video local cache. No developer panel, OAuth client or API key.

## When to Use

- "hazme una app web de TikTok / Instagram / Reels", "no tengo el panel de desarrolladores", "quiero un feed tipo TikTok".
- A platform embed or public API is unavailable, rate-limited or shows "video currently unavailable".
- A local app must play remote video reliably in the user's desktop browser.

Don't use for: choosing visual tokens (`design_foundations_and_tokens`); laying out the screens (`layout_and_component_craft`).

## Procedure

1. Pick the playback path by testing it, not by assumption. Load one real video URL into a local page `<iframe>` from the platform embed endpoint and read the iframe body text. If it says "Video currently unavailable", or the embed's own API request is rejected (HTTP 403 / errorCode 2001), stop: use yt-dlp. Never ship a UI around an embed that has not passed that check.
2. Resolve and cache with yt-dlp inside the project: `uv venv .venv && uv pip install --python .venv/bin/python yt-dlp`. One endpoint `GET /api/video?url=` returns metadata plus `media: "/media/<id>.mp4"`; metadata lives in `data/cache/<id>.json`, files in `data/videos/<id>.mp4`.
3. Download H.264, not the best codec: `yt-dlp -f "b[ext=mp4][vcodec!*=h265]/b[ext=mp4]" -o "data/videos/<id>.%(ext)s" <url>`. HEVC (bytevc1/h265) stalls Chromium at readyState 0 even when the browser reports avc1 support. Then probe with `ffprobe ... codec_name`; if not h264 transcode (`-c:v libx264 -preset veryfast -crf 23 -vf scale=-2:'min(1280,ih)' -c:a aac`), and in both cases remux `-c copy -movflags +faststart` so playback starts before the full download.
4. Serve media from disk, not from the CDN. The direct URL yt-dlp returns answers 403 when re-fetched with plain urllib, cookies included; let yt-dlp do the download and stream the local file. The media handler needs `protocol_version = "HTTP/1.1"`, `Accept-Ranges: bytes` and real 206 responses (Content-Range + Content-Length) or the browser loader stalls.
5. Frontend: vertical `scroll-snap-type: y mandatory` feed, one hydrated card at a time. `<video muted playsinline loop preload="metadata">` with `object-fit: contain`, poster from the metadata cover. Hydrate the nearest card by geometry and prefetch the next card's `/api/video`; pause the rest, release far cards (`removeAttribute('src')` + `load()`). Do not gate hydration only on IntersectionObserver: when the page is not actively painting (headless, background tab) the first callback never arrives and the feed stays on skeletons.
6. Mirror the real product's structure: measure the live site before laying out (rail width, whether a top bar exists, the snap container, the video column, the info column beside the video, the action rail over the video) and copy the regions; fill gaps with `layout_and_component_craft`.
7. Keep user state client-side (`localStorage`): likes, saves, follows, comments, theme, added links. The backend cache holds media and metadata only.
8. Verify with the real browser and a screenshot; see Verification.

## Pitfalls

- The CSS state class must sit on the element the selector names: `card.classList.add('is-ready')` needs `.card.is-ready .frame-skeleton`, not `.frame.is-ready ...`, or the spinner stays painted over a playing video.
- TikTok's oEmbed now returns only the iframe HTML (no title, thumbnail or author); read every metadata field from `yt-dlp -J`: uploader, title, duration, thumbnail, view_count, like_count, comment_count, track, artist.
- Never invent sample video URLs or counts. Collect real links (tag or profile pages via the browser), filter them through the extractor because some are deleted or blocked, and store the extractor's real stats.
- `pkill -f "<pattern>"` kills the shell running it when the pattern appears in that command line; use the bracket trick (`pkill -f "ttw-chrom[e]"`) or kill by PID. Free a busy port with `fuser -k PORT/tcp`.
- Terminal background wrappers (`nohup ... &`, `disown`, `setsid`) are rejected: start servers with `terminal(background=true)` and test readiness with a separate `curl /api/health`.
- First playback of a video is a download (seconds): show a skeleton with the poster, prefetch the next card, cache aggressively so later loads are instant.
- Embeds and CDN links are fragile by nature: keep them behind one `resolve_video` function and one `/api/video` endpoint so a platform change touches one place.

## Verification

- API: `curl -s localhost:PORT/api/health` returns ok; `curl -s "localhost:PORT/api/video?url=..."` returns `media`; `curl -s -r 0-1023 -o /dev/null -w "%{http_code}" localhost:PORT/media/<id>.mp4` returns 206.
- Playback: launch a real window on the desktop (`chromium --app="http://127.0.0.1:PORT/" --user-data-dir=/tmp/<profile>`), wait ~10 s, capture with `grim /tmp/shot.png` and inspect it. In-page `<video>` in a headless/automation browser often stays at readyState 0 even for known-good remote MP4s, so a headless stall is not evidence the app is broken. When the state is unclear, add a `?debug` flag that records playback events (`loadedmetadata`, `canplay`, `playing`, `error`, `readyState`) to a server log endpoint and confirm `playing rs=4` in the real browser.
- Interactions (like, save, follow, comments, search, add-by-link, theme) can be tested with DOM clicks in the automation browser; only media decoding needs the real window.

See `references/tiktok_pipeline.md` for TikTok endpoints, fields and format strings.
