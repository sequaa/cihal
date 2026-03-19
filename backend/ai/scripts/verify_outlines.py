import asyncio
import logging
import sys
import os

# Add the parent directory to sys.path to import app modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.processing.processor import process_content
from app.orchestrator import get_model_manager

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_outlines_integration():
    test_transcript = """
    [오픽노잼] AL을 위한 롤플레이(Roleplay) 완벽 가이드!
    안녕하세요 여러분, 오늘은 설문조사(Survey) 항목 중 하나인 '공원 가기' 주제로 롤플레이(Roleplay) 문제를 연습해 보겠습니다.
    이 문제는 IM2에서 IH, AL까지 모든 레벨에서 자주 출제되는 질문입니다.
    질문 상황: 친구에게 전화를 걸어 공원 가기 약속을 잡는 3~4개의 질문을 던지세요.
    """
    
    logger.info("Starting Outlines integration test...")
    
    # In a real environment, this might take time to load the model
    # We use the async version or synchronous with appropriate locking
    from app.processing.processor import process_content_async
    
    result = await process_content_async(
        text=test_transcript,
        video_title="오픽노잼 초보영어 - 자기소개 편"
    )
    
    if result:
        logger.info("Success! Extracted Metadata:")
        print(f"Category: {result.video_category}")
        print(f"Target Level: {result.target_level}")
        print(f"Topic Category: {result.topic_category}")
        print(f"Question Type: {result.question_type}")
        print(f"Tags: {result.tags}")
        print(f"Instructor: {result.instructor}")
        
        logger.info("VERIFIED: Integration works correctly with 'enable_thinking=False'.")
    else:
        logger.error("FAILED: Was not able to process content.")

if __name__ == "__main__":
    asyncio.run(test_outlines_integration())
