#!/usr/bin/env python3
"""
Generate an M3U8 playlist from a list of YouTube Live channels using yt-dlp.

Reads channels from channels.txt (format: Name|tvg-id|Group|URL) and writes
playlist.m3u containing a single master/ABR stream URL (when available) for
each channel that is currently live. Offline channels are skipped.

Intended for public/free YouTube channels (e.g., FTA news broadcasts).
Do not use for paid or DRM-protected streams.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

CHANNELS_FILE = Path("channels.txt")
OUTPUT_FILE = Path("playlist.m3u")
COOKIES_FILE = Path("cookies.txt")
YT_DLP_TIMEOUT_SECONDS = 30
REQUEST_DELAY_SECONDS = 5  # delay between channels to avoid bot-like traffic
MAX_RETRIES = 2
RETRY_DELAY_SECONDS = 10  # delay before retrying a failed channel
FALLBACK_TO_BEST_FORMAT = True  # if no master manifest URL exists, use best URL


def resolve_master_stream_url(youtube_url: str) -> Optional[str]:
    """Use yt-dlp JSON output to get a master/ABR manifest URL when exposed."""
    cmd = ["yt-dlp", "-J", "--no-warnings"]
    if COOKIES_FILE.exists():
        cmd += ["--cookies", str(COOKIES_FILE)]
    cmd.append(youtube_url)

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=YT_DLP_TIMEOUT_SECONDS,
            check=True,
        )
        info = json.loads(result.stdout)

        # Prefer master/multivariant HLS manifest URL if present
        for key in ("manifest_url", "hls_manifest_url"):
            url = info.get(key)
            if isinstance(url, str) and url.strip():
                return url.strip()

        if FALLBACK_TO_BEST_FORMAT:
            formats = info.get("formats") or []
            for fmt in reversed(formats):
                url = fmt.get("url")
                if isinstance(url, str) and url.strip():
                    return url.strip()

        return None
    except subprocess.CalledProcessError as e:
        stderr = (e.stderr or "").strip() or "(no details)"
        print(f"  [!] Failed to resolve {youtube_url}:", file=sys.stderr)
        for line in stderr.splitlines():
            print(f"      {line}", file=sys.stderr)
        return None
    except subprocess.TimeoutExpired:
        print(f"  [!] Timed out resolving {youtube_url}", file=sys.stderr)
        return None
    except json.JSONDecodeError as e:
        print(f"  [!] Invalid JSON from yt-dlp for {youtube_url}: {e}", file=sys.stderr)
        return None


def load_channels() -> list[tuple[str, str, str, str]]:
    if not CHANNELS_FILE.exists():
        print(f"File {CHANNELS_FILE} not found.", file=sys.stderr)
        sys.exit(1)

    channels: list[tuple[str, str, str, str]] = []
    for lineno, raw_line in enumerate(
        CHANNELS_FILE.read_text(encoding="utf-8").splitlines(), start=1
    ):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 4:
            print(
                f"  [!] Invalid line {lineno} (expected Name|tvg-id|Group|URL): {line}",
                file=sys.stderr,
            )
            continue
        name, tvg_id, group, url = parts
        channels.append((name, tvg_id, group, url))
    return channels


def build_m3u(entries: list[str]) -> str:
    body = "\n".join(entries)
    return f"#EXTM3U\n{body}\n" if entries else "#EXTM3U\n"


def resolve_with_retry(youtube_url: str) -> Optional[str]:
    """Retry resolving a few times to ride out transient bot/rate-limit errors."""
    for attempt in range(1, MAX_RETRIES + 2):
        stream_url = resolve_master_stream_url(youtube_url)
        if stream_url:
            return stream_url
        if attempt <= MAX_RETRIES:
            print(f"  [retry {attempt}/{MAX_RETRIES}] waiting {RETRY_DELAY_SECONDS}s...")
            time.sleep(RETRY_DELAY_SECONDS)
    return None


def main() -> None:
    channels = load_channels()
    entries: list[str] = []

    print(f"Processing {len(channels)} channels...")
    for i, (name, tvg_id, group, url) in enumerate(channels):
        if i > 0:
            time.sleep(REQUEST_DELAY_SECONDS)
        print(f"- {name} ({url})")
        stream_url = resolve_with_retry(url)
        if stream_url:
            entries.append(
                f'#EXTINF:-1 tvg-id="{tvg_id}" group-title="{group}",{name}\n{stream_url}'
            )
            print("  [ok] resolved")
        else:
            print("  [skip] offline or failed to resolve")

    OUTPUT_FILE.write_text(build_m3u(entries), encoding="utf-8")
    print(f"\nDone. {len(entries)}/{len(channels)} channels written to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
