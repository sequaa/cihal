import asyncio
import logging
import sys
import os

# Add the parent directory to sys.path so we can import 'app'
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.ingestion.graph import build_ingestion_graph
from app.config import get_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("test_ingestion")

async def test_url(url: str):
    logger.info(f"Starting LangGraph Ingestion for: {url}")
    
    settings = get_settings()
    logger.info(f"Using LLM: {settings.llm_model}")
    
    # We will build the graph but monkeypatch the vector store node to skip DB since postgres is off
    from app.ingestion.graph import build_ingestion_graph
    def dummy_save(state):
        return {"success": True}
    import app.ingestion.graph
    app.ingestion.graph.save_to_vector_store_node = dummy_save
    
    graph = build_ingestion_graph()
    
    # Run graph with actual video URL
    initial_state = {
        "video_url": url,
        "retry_count": 0,
        "validation_errors": [],
        "success": True
    }
    
    logger.info("--- Execution Started ---")
    try:
        # Run the full pipeline including fetch_transcript_node
        final_state = await asyncio.to_thread(graph.invoke, initial_state)
        
        logger.info(f"--- Execution Completed for {url} ---")
        logger.info(f"Success: {final_state.get('success')}")
        logger.info(f"Retry Count: {final_state.get('retry_count')}")
        
        metadata = final_state.get('extracted_metadata', {})
        if metadata:
            logger.info("\n=== Extracted Metadata ===")
            logger.info(f"Category: {metadata.get('video_category')}")
            logger.info(f"Level: {metadata.get('target_level')}")
            logger.info(f"Topic: {metadata.get('topic_category')}")
            logger.info(f"Question: {metadata.get('question_type')}")
            logger.info(f"Tags: {metadata.get('tags')}")
            logger.info("==========================")
        else:
            logger.error("No metadata extracted.")
            logger.error(f"Errors: {final_state.get('validation_errors')}")
            
    except Exception as e:
        logger.error(f"Graph execution failed for {url}: {e}")

if __name__ == "__main__":
    test_cases = [
        {
            "url": "https://www.youtube.com/watch?v=FFp62rG0TOE&t=45s",
            "expected_category": "STRATEGY",
            "description": "strategy test"
        },
        {
            "url": "https://www.youtube.com/watch?v=4AoQmIh4opg",
            "expected_category": "MODEL_ANSWER",
            "description": "model_answer test"
        },
        {
            "url": "https://www.youtube.com/watch?v=-kapDJVUUD0&list=PLQqxXrxA9EGj_XIfyp1zC8ADRxjamZVut",
            "expected_category": "MOCK_EXAM",
            "description": "mock_exam test"
        },
        {
            "url": "https://www.youtube.com/watch?v=SRpycVkeVE0&t=1s",
            "expected_category": "SCORING_CRITERIA",
            "description": "scoring_criteria test"
        }
    ]

    for i, case in enumerate(test_cases):
        logger.info(f"\n\n==================================================")
        logger.info(f"TEST {i+1}: expected {case['expected_category']}")
        logger.info(f"URL: {case['url']}")
        logger.info(f"==================================================")
        asyncio.run(test_url(case['url']))

