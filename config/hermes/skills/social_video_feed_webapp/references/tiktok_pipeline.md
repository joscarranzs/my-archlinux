# TikTok pipeline notes

Concrete values for the generic workflow in SKILL.md. Platform behaviour changes; re-check the commands before trusting a field name.

## Playback paths, in order of preference

| Path | Endpoint | Result |
| --- | --- | --- |
| oEmbed | `https://www.tiktok.com/oembed?url=<encoded>` | 200, but only `html` (iframe), `provider_*`; no title/thumbnail/author |
| Embed player | `https://www.tiktok.com/player/v1/<id>` | works for some videos, "Video currently unavailable" for others (the player's own `/player/api/v1/items` call is rejected with 403, errorCode 2001) |
| Embed v2 | `https://www.tiktok.com/embed/v2/<id>` | same failure mode as above |
| Extractor | `yt-dlp -J --no-playlist <url>` | full metadata; direct URLs expire (~2 days, `expire=` query) |
| Server fetch | `yt-dlp -f "b[ext=mp4][vcodec!*=h265]/b[ext=mp4]" <url>` | downloads the MP4; re-fetching the direct URL with urllib (cookies + Referer included) returns 403 |

Embed test recipe: serve a local page with `<iframe src="https://www.tiktok.com/player/v1/<id>?autoplay=1&muted=1" width=260 height=460>`, open it in the browser, then for each frame target read `document.body.innerText`; `video` present and no "currently unavailable" means embeddable.

## yt-dlp metadata fields used by the UI

`id`, `webpage_url`, `uploader`, `title` (caption), `duration`, `thumbnail` (cover), `view_count`, `like_count`, `comment_count`, `repost_count`, `track`, `artist`, `width`, `height`.

TikTok formats look like `bytevc1_1080p_...` (h265), `bytevc1_720p_...` (h265), `h264_720p_...` (h264), `download` (watermarked h264) and `audio`. Filter for h264 → `b[ext=mp4][vcodec!*=h265]` picks `h264_720p_*` when present.

## Download + normalize

```bash
.venv/bin/yt-dlp -f "b[ext=mp4][vcodec!*=h265]/b[ext=mp4]" \
  -o "data/videos/<id>.%(ext)s" "https://www.tiktok.com/@user/video/<id>"
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name -of csv=p=0 data/videos/<id>.mp4
ffmpeg -y -v error -i data/videos/<id>.mp4 -c copy -movflags +faststart data/videos/<id>.tmp.mp4
# only when codec_name != h264:
ffmpeg -y -v error -i data/videos/<id>.mp4 -c:v libx264 -preset veryfast -crf 23 \
  -vf "scale=-2:'min(1280,ih)'" -c:a aac -b:a 128k -movflags +faststart data/videos/<id>.tmp.mp4
mv data/videos/<id>.tmp.mp4 data/videos/<id>.mp4
```

TikTok audio is often HE-AACv2; the libx264 transcode path re-encodes it to AAC-LC.

## Server shape (stdlib)

- `Handler.protocol_version = "HTTP/1.1"`; JSON endpoints set `Content-Length`.
- `/api/video?url=` or `?id=`: normalize link (`tiktok.com/@user/video/<id>`, short `vm.tiktok.com` via redirect, bare 19-digit id), per-id lock, return cached metadata (`data/cache/<id>.json`) + media path or run download + `-J`.
- `/media/<id>.mp4`: parse `Range: bytes=a-b`, answer 206 with `Content-Range`, `Accept-Ranges: bytes`, `Content-Length`, `video/mp4`; copy in 64 KB chunks; ignore BrokenPipe.
- `/api/resolve?url=`: link validation without network (except short-link redirect); used by the add-video dialog.
- Seed metadata: keep `data/seed.json` with pre-resolved metadata (`id`, `author`, `url`, `tag`, `title`, `duration`, `cover`, `stats`, `music`, `artist`) so cards render instantly; a `tools/build_seed.py` with a thread pool (~5 workers) resolves 20 URLs in ~20 s and drops the unavailable ones.

## Browser automation notes

- TikTok pages fetched with curl return a JS shell; collect real video links by opening tag pages (`/tag/<tag>`) in the browser and reading `a[href*="/video/"]` after scrolling.
- `pkill -f` with a pattern that also appears in the command line kills the invoking shell; bracket one character (`ttw-chrom[e]`).
- Screenshot the real desktop session with `grim`; a Chromium launched with `--app=` shows the page without browser chrome.
