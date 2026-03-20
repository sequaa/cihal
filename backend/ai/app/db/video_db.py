"""Database utility functions for YouTube batch ingestion."""

import logging
import datetime
from typing import List, Any

from sqlalchemy import text
from app.db.session import get_db_session

logger = logging.getLogger(__name__)

async def filter_existing_video_ids(video_ids: List[str]) -> List[str]:
    """
    Filter out video IDs that already exist in the database.
    Direct DB query to ensure strong Idempotency.
    
    Args:
        video_ids: List of extracted YouTube video IDs
        
    Returns:
        List of video IDs that are NOT in the database (new videos only)
    """
    if not video_ids:
        return []

    async with get_db_session() as session:
        # Use IN query for fast bulk checking.
        # Only consider videos that are successfully processed, currently running, or permanently skipped.
        # Allow PENDING, FAILED, or PARTIAL videos to be retried.
        query = text(
            "SELECT video_id FROM youtube_videos "
            "WHERE video_id = ANY(:video_ids) "
            "AND status IN ('COMPLETED', 'RUNNING', 'SKIPPED')"
        )
        result = await session.execute(query, {"video_ids": video_ids})
        existing_ids = {row[0] for row in result.fetchall()}
        
    new_ids = [vid for vid in video_ids if vid not in existing_ids]
    logger.info(f"Filtered {len(existing_ids)} completed/running/skipped videos. {len(new_ids)} videos to process (new or retry).")
    return new_ids

async def create_pending_video(video_id: str, channel_id: int) -> int | None:
    """Create a new video record with PENDING status.
    
    Uses ON CONFLICT DO NOTHING to safely handle race conditions
    where multiple scraping cycles overlap.
    
    Returns:
        The new row ID, or None if the video already existed.
    """
    youtube_url = f"https://www.youtube.com/watch?v={video_id}"
    
    async with get_db_session() as session:
        query = text("""
            INSERT INTO youtube_videos (video_id, youtube_url, channel_id, status, progress, created_at, updated_at)
            VALUES (:video_id, :youtube_url, :channel_id, 'PENDING', 0, NOW(), NOW())
            ON CONFLICT (video_id) DO NOTHING
            RETURNING id
        """)
        result = await session.execute(
            query, 
            {
                "video_id": video_id, 
                "youtube_url": youtube_url,
                "channel_id": channel_id
            }
        )
        return result.scalar()  # None if ON CONFLICT triggered

async def update_video_metadata(
    video_id: str,
    status: str,
    title: str = None,
    video_category: str = None,
    topic_category: str = None,
    target_level: str = None,
    question_type: str = None,
    tags: str = None,
    instructor: str = None,
    error_message: str = None
):
    """Update video status and extracted metadata upon completion or failure."""
    async with get_db_session() as session:
        params = {
            "video_id": video_id,
            "status": status,
            "title": title,
            "video_category": video_category,
            "topic_category": topic_category,
            "target_level": target_level,
            "question_type": question_type,
            "tags": tags,
            "instructor": instructor,
            "error_message": error_message
        }
        
        # Build dynamic query for non-None values
        set_clauses = ["status = :status", "updated_at = NOW()"]
        
        if status == "RUNNING":
            set_clauses.append("started_at = NOW()")
        elif status in ("COMPLETED", "FAILED"):
            set_clauses.append("completed_at = NOW()")
            if status == "COMPLETED":
                set_clauses.append("progress = 100")
                
        if title is not None:
            set_clauses.append("video_title = :title")
        if video_category is not None:
            set_clauses.append("video_category = :video_category")
        if topic_category is not None:
            set_clauses.append("topic_category = :topic_category")
        if target_level is not None:
            set_clauses.append("target_level = :target_level")
        if question_type is not None:
            set_clauses.append("question_type = :question_type")
        if tags is not None:
            set_clauses.append("tags = :tags")
        if instructor is not None:
            set_clauses.append("instructor = :instructor")
        if error_message is not None:
            set_clauses.append("error_message = :error_message")

        query = text(f"""
            UPDATE youtube_videos 
            SET {', '.join(set_clauses)}
            WHERE video_id = :video_id
        """)
        
        await session.execute(query, params)
        logger.debug(f"Updated metadata for video {video_id} (Status: {status})")

async def update_channel_sync_time(channel_id: int):
    """
    Update the last_sync_time of a channel to NOW().
    This should ONLY be called when ALL scraped videos are successfully COMPLETED,
    ensuring Eventual Consistency.
    """
    async with get_db_session() as session:
        query = text("""
            UPDATE youtube_channels
            SET last_sync_time = NOW(), updated_at = NOW()
            WHERE id = :channel_id
        """)
        await session.execute(query, {"channel_id": channel_id})
        logger.info(f"Updated last_sync_time for channel ID {channel_id}")

async def save_extracted_questions(questions: List[Any], video_id: str):
    """
    Save multiple extracted questions from a mock exam video.
    Aligns with ExtractedQuestion model from generator.py.
    """
    if not questions:
        return

    async with get_db_session() as session:
        for q in questions:
            # We assume difficulty_level is being removed or can be empty string
            query = text("""
                INSERT INTO questions (
                    question_text, question_text_ko, topic, topic_category, question_type, 
                    sample_answer_outline, created_at
                )
                VALUES (
                    :question_text, :question_text_ko, :topic, :topic_category, :question_type, 
                    :sample_answer_outline, NOW()
                )
                ON CONFLICT DO NOTHING
            """)
            
            # Map Extraction rationale into sample_answer_outline or ignore
            # For extraction, we set topic_category to 'survey' by default unless it's a roleplay
            t_cat = "unexpected" if q.question_type == "roleplay" else "survey"
            
            await session.execute(query, {
                "question_text": q.question_text,
                "question_text_ko": q.question_text_ko,
                "topic": q.topic,
                "topic_category": t_cat,
                "question_type": q.question_type.value,
                "sample_answer_outline": f"Rationale: {q.rationale}"
            })
        await session.commit()
    logger.info(f"Saved {len(questions)} extracted questions for video {video_id}")


async def save_generated_questions(questions: List[Any]):
    """
    Save multiple synthesized questions.
    Aligns with GeneratedQuestionModel from generator.py.
    """
    if not questions:
        return

    async with get_db_session() as session:
        for q in questions:
            query = text("""
                INSERT INTO questions (
                    question_text, question_text_ko, topic, topic_category, question_type, 
                    sample_answer_outline, created_at
                )
                VALUES (
                    :question_text, :question_text_ko, :topic, :topic_category, :question_type, 
                    :sample_answer_outline, NOW()
                )
                RETURNING id
            """)
            
            t_cat = "survey" # Default for synthesized
            
            result = await session.execute(query, {
                "question_text": q.question_text,
                "question_text_ko": q.question_text_ko,
                "topic": q.topic,
                "topic_category": t_cat,
                "question_type": q.question_type.value,
                "sample_answer_outline": q.sample_answer_outline
            })
            question_id = result.scalar()
            
            # Save follow-ups and expressions if they exist
            if question_id:
                if hasattr(q, 'follow_up_questions') and q.follow_up_questions:
                    for fu in q.follow_up_questions:
                        await session.execute(
                            text("INSERT INTO question_follow_ups (question_id, follow_up) VALUES (:qid, :fu)"),
                            {"qid": question_id, "fu": fu}
                        )
                
                if hasattr(q, 'key_expressions') and q.key_expressions:
                    for expr in q.key_expressions:
                        await session.execute(
                            text("INSERT INTO question_key_expressions (question_id, expression) VALUES (:qid, :expr)"),
                            {"qid": question_id, "expr": expr}
                        )
        await session.commit()
    logger.info(f"Saved {len(questions)} synthesized questions to DB")
