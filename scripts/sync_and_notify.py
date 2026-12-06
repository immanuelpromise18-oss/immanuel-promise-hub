#!/usr/bin/env python3
"""
Official YouTube RSS Sync & Opt-In Subscriber Broadcaster for IMMANUEL Promise.

- Polls YouTube's official public Atom/RSS feed for new uploads (zero API quota needed).
- Updates data/videos.json so the GitHub Pages Creator Hub automatically shows the newest videos.
- Broadcasts brand-new uploads to opted-in subscribers via:
  1. Official Telegram Bot API (TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID)
  2. Optional Brevo Email API (BREVO_API_KEY + BREVO_RECIPIENT_EMAILS or BREVO_LIST_ID)
  3. Writes data/latest_announcement.txt ready to paste into your Official WhatsApp Channel / Facebook Page.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "data" / "config.json"
VIDEOS_PATH = ROOT / "data" / "videos.json"
ANNOUNCEMENT_PATH = ROOT / "data" / "latest_announcement.txt"

ATOM_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
        f.write("\n")


def fetch_rss_xml(channel_id: str, xml_file: Path | None = None) -> bytes:
    if xml_file is not None:
        return xml_file.read_bytes()
    feed_url = f"https://www.youtube.com/feeds/videos.xml?channel_id={urllib.parse.quote(channel_id)}"
    req = urllib.request.Request(
        feed_url,
        headers={"User-Agent": "ImmanuelPromiseHubRSS/1.0 (+https://github.com)"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read()


def parse_youtube_feed(xml_bytes: bytes, max_items: int = 8) -> tuple[str, list[dict]]:
    root = ET.fromstring(xml_bytes)
    channel_title = (root.findtext("atom:title", default="IMMANUEL Promise", namespaces=ATOM_NS) or "").strip()
    videos: list[dict] = []

    for entry in root.findall("atom:entry", ATOM_NS)[:max_items]:
        vid_id = (entry.findtext("yt:videoId", default="", namespaces=ATOM_NS) or "").strip()
        if not vid_id:
            continue
        title = (entry.findtext("atom:title", default="New Video", namespaces=ATOM_NS) or "").strip()
        published = (entry.findtext("atom:published", default="", namespaces=ATOM_NS) or "").strip()

        link_el = entry.find("atom:link[@rel='alternate']", ATOM_NS)
        url = link_el.attrib.get("href") if link_el is not None else f"https://www.youtube.com/watch?v={vid_id}"

        media_group = entry.find("media:group", ATOM_NS)
        desc = ""
        thumb = f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg"
        if media_group is not None:
            raw_desc = media_group.findtext("media:description", default="", namespaces=ATOM_NS) or ""
            first_para = next((line.strip() for line in raw_desc.splitlines() if line.strip()), "")
            desc = first_para[:220] + ("..." if len(first_para) > 220 else "")
            thumb_el = media_group.find("media:thumbnail", ATOM_NS)
            if thumb_el is not None and thumb_el.attrib.get("url"):
                thumb = thumb_el.attrib["url"]

        videos.append(
            {
                "id": vid_id,
                "title": title,
                "url": url,
                "thumbnail": thumb,
                "publishedAt": published,
                "summary": desc,
            }
        )
    return channel_title, videos


def format_announcement(video: dict, hub_url: str = "") -> str:
    lines = [
        f"🔥 NEW VIDEO OUT NOW — {video['title']}",
        "",
        video.get("summary") or "Watch the brand-new message and worship update on IMMANUEL Promise!",
        "",
        f"▶️ Watch on YouTube: {video['url']}",
    ]
    if hub_url:
        lines.append(f"🌐 Ministry & Music Hub: {hub_url}")
    lines.append("#ImmanuelPromise #BibleMysteries #GhanaGospel")
    return "\n".join(lines)


def send_telegram_broadcast(bot_token: str, chat_id: str, video: dict, hub_url: str = "") -> bool:
    caption = (
        f"🔥 <b>NEW ON IMMANUEL PROMISE</b>\n\n"
        f"<b>{video['title']}</b>\n\n"
        f"{video.get('summary', '')}\n\n"
        f"▶️ <a href=\"{video['url']}\">Watch Now on YouTube</a>"
    )
    if hub_url:
        caption += f"\n🌐 <a href=\"{hub_url}\">Official Fan Hub</a>"

    reply_markup = {
        "inline_keyboard": [
            [{"text": "▶️ Watch on YouTube", "url": video["url"]}],
        ]
    }
    payload = json.dumps(
        {
            "chat_id": chat_id,
            "photo": video["thumbnail"],
            "caption": caption[:1024],
            "parse_mode": "HTML",
            "reply_markup": reply_markup,
        }
    ).encode("utf-8")

    api_url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
    req = urllib.request.Request(api_url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        return bool(result.get("ok"))


def send_brevo_email_broadcast(api_key: str, sender_email: str, recipients_csv: str, video: dict) -> bool:
    recipients = [{"email": e.strip()} for e in recipients_csv.split(",") if e.strip()]
    if not recipients or not sender_email:
        return False

    html_content = (
        f"<div style='font-family:Georgia,serif;max-width:560px;margin:auto;background:#0d1017;color:#f5efe2;padding:28px;border-radius:14px;'>"
        f"<p style='color:#f5c451;letter-spacing:0.12em;font-size:12px;text-transform:uppercase;'>IMMANUEL Promise · New Release</p>"
        f"<h2 style='margin:8px 0 16px;color:#ffffff;'>{video['title']}</h2>"
        f"<img src='{video['thumbnail']}' alt='Thumbnail' style='width:100%;border-radius:10px;margin-bottom:16px;'/>"
        f"<p style='line-height:1.6;color:#d6d0c4;'>{video.get('summary', '')}</p>"
        f"<p style='margin-top:22px;'><a href='{video['url']}' style='background:#f5c451;color:#0d1017;padding:12px 22px;border-radius:8px;text-decoration:none;font-weight:bold;'>Watch on YouTube</a></p>"
        f"</div>"
    )
    payload = json.dumps(
        {
            "sender": {"name": "Immanuel Promise", "email": sender_email},
            "to": recipients,
            "subject": f"New Video: {video['title']}",
            "htmlContent": html_content,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=payload,
        headers={"Content-Type": "application/json", "api-key": api_key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return 200 <= resp.status < 300


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync IMMANUEL Promise YouTube RSS & notify opt-in subscribers.")
    parser.add_argument("--xml-file", type=Path, help="Optional local Atom XML file for offline testing.")
    parser.add_argument("--dry-run", action="store_true", help="Parse and update local preview without calling APIs.")
    args = parser.parse_args()

    config = load_json(CONFIG_PATH)
    state = load_json(VIDEOS_PATH) if VIDEOS_PATH.exists() else {"notifiedVideoIds": [], "videos": []}
    channel_id = os.environ.get("YOUTUBE_CHANNEL_ID") or config["youtubeChannelId"]
    hub_url = os.environ.get("HUB_PUBLIC_URL", "").strip()

    try:
        xml_bytes = fetch_rss_xml(channel_id, args.xml_file)
    except urllib.error.URLError as exc:
        print(f"[WARN] Could not reach YouTube RSS feed ({exc}). Keeping existing videos.json.")
        return 0

    channel_title, videos = parse_youtube_feed(xml_bytes)
    if not videos:
        print("[INFO] Feed returned 0 videos; nothing to update.")
        return 0

    notified_ids = list(state.get("notifiedVideoIds", []))
    # Newest last so chronological broadcasts go out in order
    new_videos = [v for v in reversed(videos) if v["id"] not in notified_ids]

    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    tg_chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    brevo_key = os.environ.get("BREVO_API_KEY", "").strip()
    brevo_sender = os.environ.get("BREVO_SENDER_EMAIL", "").strip()
    brevo_recipients = os.environ.get("BREVO_RECIPIENT_EMAILS", "").strip()

    for video in new_videos:
        print(f"[NEW] Detected new upload: {video['title']} ({video['url']})")
        ANNOUNCEMENT_PATH.write_text(format_announcement(video, hub_url) + "\n", encoding="utf-8")

        if not args.dry_run:
            if tg_token and tg_chat:
                try:
                    ok = send_telegram_broadcast(tg_token, tg_chat, video, hub_url)
                    print(f"  -> Telegram broadcast sent: {ok}")
                except Exception as err:
                    print(f"  -> [WARN] Telegram broadcast failed: {err}", file=sys.stderr)

            if brevo_key and brevo_sender and brevo_recipients:
                try:
                    ok = send_brevo_email_broadcast(brevo_key, brevo_sender, brevo_recipients, video)
                    print(f"  -> Brevo email broadcast sent: {ok}")
                except Exception as err:
                    print(f"  -> [WARN] Brevo email broadcast failed: {err}", file=sys.stderr)

        notified_ids.append(video["id"])

    # Only write & trigger a git commit when the video list or notified IDs actually changed
    prev_videos = state.get("videos", [])
    prev_notified = state.get("notifiedVideoIds", [])
    trimmed_notified = notified_ids[-200:]

    if videos == prev_videos and trimmed_notified == prev_notified:
        print(f"[OK] Up to date ({len(videos)} videos, no changes).")
        return 0

    updated_state = {
        "channelId": channel_id,
        "channelTitle": channel_title or "IMMANUEL Promise",
        "lastSyncedAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "notifiedVideoIds": trimmed_notified,
        "videos": videos,
    }
    save_json(VIDEOS_PATH, updated_state)
    print(f"[OK] Synced {len(videos)} videos ({len(new_videos)} newly announced).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
