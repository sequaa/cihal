"""Channel scraper using yt-dlp to extract video IDs without API keys."""

import datetime
import logging
import yt_dlp
from typing import List

logger = logging.getLogger(__name__)

def get_channel_video_ids(
    channel_url_or_handle: str,
    dateafter: datetime.datetime | None = None
) -> List[str]:
    """
    Extracts video IDs from a YouTube channel using yt-dlp flat extraction.
    This does NOT download videos, only their metadata/IDs.
    
    Args:
        channel_url_or_handle: Full URL or channel handle (e.g. '@OpicNojam')
        dateafter: If provided, only returns videos uploaded on or after this date.
    
    Returns:
        List of 11-character YouTube video IDs.
    """
    # Ensure URL format if only handle is provided
    if channel_url_or_handle.startswith("@"):
        url = f"https://www.youtube.com/{channel_url_or_handle}/videos"
    else:
        url = channel_url_or_handle

    video_ids = []
    
    ydl_opts = {
        'extract_flat': 'in_playlist',
        'quiet': True,
        'no_warnings': True,
        'ignoreerrors': True, # Skip individual errors if a video is private/deleted
    }
    
    # yt-dlp --dateafter format: YYYYMMDD
    if dateafter:
        date_str = dateafter.strftime("%Y%m%d")
        ydl_opts['daterange'] = yt_dlp.utils.DateRange(date_str, '99991231')
        logger.info(f"Extracting videos from {url} uploaded after {date_str}")
    else:
        logger.info(f"Extracting all videos from {url}")

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            if not info or 'entries' not in info:
                logger.warning(f"No entries found for {url}")
                return video_ids
                
            for entry in info['entries']:
                if entry and entry.get('id'):
                    video_ids.append(entry.get('id'))
                    
        logger.info(f"Successfully extracted {len(video_ids)} video IDs from {url}")
    except Exception as e:
        logger.error(f"Error scraping channel {url}: {e}")
        
    return video_ids
