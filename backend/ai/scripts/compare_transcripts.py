import asyncio
import logging
import tempfile
from pathlib import Path
import sys
import os
import requests

# Ensure the 'app' module can be imported
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yt_dlp
from langchain_core.messages import HumanMessage
from app.youtube.stt import transcribe_with_timestamps
from app.youtube.transcript import get_any_transcript
from app.orchestrator.model_manager import ModelManager
from app.config import get_settings

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("compare_transcripts")

async def correct_transcript_with_llm(raw_transcript: str) -> str:
    """Use the local Qwen LLM to correct the auto-generated transcript."""
    settings = get_settings()
    manager = ModelManager()
    model_name = settings.llm_model
    
    logger.info(f"Loading LLM {model_name} for transcript correction...")
    
    prompt = f"""You are an expert Korean editor and an OPIc (Oral Proficiency Interview - computer) specialist.
The following text is an auto-generated transcript from a YouTube video about OPIc.
Because it's auto-generated, it contains many typos, awkward line breaks, and incorrect English-Korean mix-ups (e.g., 'office텔' instead of '오피스텔', '에바' misspelled, etc.).

Please read the transcript and rewrite it into a clean, well-formatted, and grammatically correct Korean document.
Keep the original meaning entirely intact, but fix the transcription errors based on context.

[Auto-Generated Transcript]
{raw_transcript}

[Corrected Transcript]
"""
    
    logger.info("Sending prompt to LLM...")
    response = await asyncio.to_thread(manager.generate, prompt)
    return response

def download_audio(video_url: str) -> str | None:
    """Download audio using yt-dlp WITHOUT cookies to bypass 403."""
    output_dir = Path(tempfile.gettempdir()) / "youtube_test"
    output_dir.mkdir(parents=True, exist_ok=True)
    video_id = video_url.split("v=")[1] if "v=" in video_url else video_url.split("/")[-1]
    audio_path = output_dir / f"{video_id}.mp3"
    
    logger.info(f"Attempting to download audio for {video_id} WITHOUT cookies...")
    
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": str(output_dir / f"{video_id}.%(ext)s"),
        "quiet": False,
        "noprogress": True,
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "128",
        }],
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([video_url])
        return str(audio_path)
    except Exception as e:
        logger.error(f"Failed to download audio: {e}")
        return None

def download_audio_with_cobalt(video_url: str) -> str | None:
    """Download audio using the free Cobalt.tools API to bypass YouTube 403."""
    output_dir = Path(tempfile.gettempdir()) / "youtube_test"
    output_dir.mkdir(parents=True, exist_ok=True)
    video_id = video_url.split("v=")[1] if "v=" in video_url else video_url.split("/")[-1]
    audio_path = output_dir / f"{video_id}_cobalt.mp3"
    
    logger.info(f"Attempting to download audio for {video_id} using Cobalt API...")
    
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": "Cihal/1.0"
    }
    payload = {
        "url": video_url,
        "isAudioOnly": True,
        "aFormat": "mp3"
    }
    
    # Using a common public instance (or the official api.cobalt.tools)
    api_url = "https://co.wuk.sh/api/json" # primary reliable public instance
    
    try:
        response = requests.post(api_url, json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()
        
        if data.get("status") in ["error", "rate-limit"]:
            logger.error(f"Cobalt API Error: {data.get('text')}")
            return None
            
        download_url = data.get("url")
        if download_url:
            logger.info("Successfully received download URL from Cobalt. Downloading file...")
            audio_res = requests.get(download_url)
            audio_res.raise_for_status()
            
            with open(audio_path, "wb") as f:
                f.write(audio_res.content)
            return str(audio_path)
        else:
            logger.error("Cobalt API returned success but no URL.")
            return None
            
    except Exception as e:
        logger.error(f"Failed to download via Cobalt: {e}")
        return None

async def run_comparison(url: str):
    logger.info(f"Starting comparison test for URL: {url}")
    video_id = url.split("v=")[1] if "v=" in url else url.split("/")[-1]
    
    # 1. Fetch YouTube API Auto-generated Transcript
    logger.info("\n=== Method 1: YouTube Auto-Generated Transcript ===")
    auto_transcript_res = get_any_transcript(video_id, ["en", "ko"])
    auto_text = auto_transcript_res.full_text if auto_transcript_res else "FAILED"
    logger.info(f"Auto-generated length: {len(auto_text)} chars")
    
    # 2. Extract local STT
    logger.info("\n=== Method 2: Local STT (Whisper/Gemini) with yt-dlp (No Cookies) ===")
    audio_file = download_audio(url)
    if audio_file and Path(audio_file).exists():
        logger.info(f"✅ Audio successfully downloaded via yt-dlp to: {audio_file}. Running STT...")
        stt_result = transcribe_with_timestamps(audio_file)
        stt_text = stt_result.text if stt_result else "FAILED"
    else:
        stt_text = "DOWNLOAD FAILED (403 Forbidden)"
    logger.info(f"Local STT length: {len(stt_text)} chars")
    
    # 3. Correct the Auto-generated Transcript via LLM (Commented out)
    logger.info("\n=== Method 3: LLM-Corrected Auto Transcript (SKIPPED) ===")
    llm_corrected_text = "SKIPPED for download test"
    
    # 4. Extract local STT via Cobalt API Bypass (Commented out STT)
    logger.info("\n=== Method 4: Cobalt API Bypass + Local STT ===")
    audio_file_cobalt = download_audio_with_cobalt(url)
    if audio_file_cobalt and Path(audio_file_cobalt).exists() and os.path.getsize(audio_file_cobalt) > 0:
        logger.info(f"✅ Audio successfully downloaded via Cobalt to: {audio_file_cobalt}")
        stt_text_cobalt = f"SUCCESS (Audio size: {os.path.getsize(audio_file_cobalt)} bytes)"
    else:
        stt_text_cobalt = "COBALT DOWNLOAD FAILED"
    
    logger.info(f"Cobalt Status: {stt_text_cobalt}")

    # 5. Save to files for review
    out_dir = Path(os.path.dirname(os.path.abspath(__file__))) / "compare_results"
    out_dir.mkdir(exist_ok=True)
    
    f1 = out_dir / "1_auto_generated.txt"
    f2 = out_dir / "2_local_stt_no_cookies.txt"
    f3 = out_dir / "3_llm_corrected_auto.txt"
    f4 = out_dir / "4_cobalt_stt.txt"
    
    f1.write_text(auto_text)
    f2.write_text(stt_text)
    f3.write_text(llm_corrected_text)
    f4.write_text(stt_text_cobalt)
    
    logger.info(f"\nAll results successfully saved to directory: {out_dir}")
    logger.info("TEST COMPLETED. Please review the output files.")

if __name__ == "__main__":
    test_url = "https://www.youtube.com/watch?v=yT99smeHg24"
    asyncio.run(run_comparison(test_url))
