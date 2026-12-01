"""Background worker for automatic clip generation from events."""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from sqlalchemy import select

from ..core.config import settings
from ..database.connection import SessionLocal
from ..database.models import ClipAsset, ClipTag, EventTag, MatchEvent, Video
from ..services.clip_generator import generate_clip

logger = logging.getLogger(__name__)

PRE_SECONDS = {"pass_candidate": 3.0, "possession_change": 3.0, "shot_candidate": 5.0}
POST_SECONDS = {"pass_candidate": 2.0, "possession_change": 2.0, "shot_candidate": 5.0}
DEFAULT_PRE = 4.0
DEFAULT_POST = 4.0


def process_clips(video_id: str, event_ids: list[str] | None = None) -> dict:
    database = SessionLocal()
    try:
        video = database.get(Video, video_id)
        if not video:
            raise ValueError("Video not found.")
        video_path = Path(video.file_path)
        if not video_path.is_file():
            raise ValueError("Video file no longer available.")

        q = select(MatchEvent).where(MatchEvent.video_id == video_id)
        if event_ids:
            q = q.where(MatchEvent.id.in_(event_ids))
        events = database.scalars(q).all()

        out_dir = settings.storage_path / "clips" / video_id
        out_dir.mkdir(parents=True, exist_ok=True)

        created = 0
        failed = 0
        for ev in events:
            pre = PRE_SECONDS.get(ev.event_type, DEFAULT_PRE)
            post = POST_SECONDS.get(ev.event_type, DEFAULT_POST)
            start = max(0.0, ev.start_time - pre)
            end = ev.end_time + post
            # clamp to duration
            if video.duration_seconds:
                end = min(end, video.duration_seconds)
            if end <= start:
                end = start + 1.0
            clip_path = out_dir / f"clip_{ev.id}.mp4"
            # avoid overwrite: if exists, append counter
            if clip_path.exists():
                i = 1
                while (out_dir / f"clip_{ev.id}_{i}.mp4").exists():
                    i += 1
                clip_path = out_dir / f"clip_{ev.id}_{i}.mp4"

            ca = ClipAsset(video_id=video_id, event_id=ev.id, clip_path=str(clip_path),
                           start_time=start, end_time=end, pre_event_seconds=pre,
                           post_event_seconds=post, status="processing")
            database.add(ca)
            database.flush()

            ok, err, dur, method = generate_clip(video_path, clip_path, start, end)
            if ok:
                ca.status = "completed"
                ca.duration_seconds = dur
                ca.error_message = None
                # associate tags from event
                tags = database.scalars(select(EventTag).where(EventTag.event_id == ev.id)).all()
                for t in tags:
                    database.add(ClipTag(clip_id=ca.id, tag_category=t.tag_category, tag_name=t.tag_name))
                created += 1
            else:
                ca.status = "failed"
                ca.error_message = err
                failed += 1
            database.commit()

        return {"video_id": video_id, "clips_created": created, "clips_failed": failed, "total_events": len(events)}
    except Exception as exc:
        logger.exception("Clip generation failed for video %s", video_id)
        database.rollback()
        raise
    finally:
        database.close()
