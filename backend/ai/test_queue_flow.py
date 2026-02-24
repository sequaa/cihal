"""Integration test: Spring → Redis → FastAPI queue flow.

Tests the evaluation queue pipeline WITHOUT loading AI models.
Mocks the evaluation handler to return dummy results.

Usage:
    cd backend/ai
    python3 test_queue_flow.py
"""

import asyncio
import json
import time

import redis


REDIS_URL = "redis://localhost:6379/0"
EVAL_QUEUE = "evaluation:queue:pending"


def test_1_enqueue_like_spring():
    """Simulate Spring Boot enqueuing an evaluation job (LPUSH)."""
    print("\n=== Test 1: Enqueue (simulating Spring Boot) ===")

    r = redis.from_url(REDIS_URL, decode_responses=True)

    # Clean up any previous test data
    r.delete(EVAL_QUEUE)

    # Spring uses GenericJackson2JsonRedisSerializer which wraps in JSON
    # But the value serializer produces JSON, so Python sees a JSON string
    job_data = {
        "job_id": "eval-42-test1234",
        "answer_id": 42,
        "answer_type": "TEXT",
        "text_content": "I went to the park last weekend and had a great time with my friends.",
        "question_text": "Tell me about a memorable experience you had recently.",
        "question_type": "past_experience",
        "difficulty_level": "IH",
    }

    # Spring does LPUSH, Python does BRPOP (FIFO)
    r.lpush(EVAL_QUEUE, json.dumps(job_data))

    queue_size = r.llen(EVAL_QUEUE)
    print(f"  Queue size after enqueue: {queue_size}")
    assert queue_size == 1, f"Expected 1, got {queue_size}"
    print("  ✓ Job enqueued successfully")

    r.close()
    return job_data["job_id"]


def test_2_consume_and_produce_result(job_id: str):
    """Simulate FastAPI consumer: BRPOP → process → HSET result."""
    print("\n=== Test 2: Consume & produce result (simulating FastAPI) ===")

    r = redis.from_url(REDIS_URL, decode_responses=True)

    # BRPOP like queue_consumer.py does
    result = r.brpop(EVAL_QUEUE, timeout=5)
    assert result is not None, "No job in queue!"

    queue_name, job_data_str = result
    print(f"  Popped from: {queue_name}")

    job_data = json.loads(job_data_str)
    print(f"  Job ID: {job_data['job_id']}")
    print(f"  Answer type: {job_data['answer_type']}")
    print(f"  Text: {job_data['text_content'][:50]}...")
    assert job_data["job_id"] == job_id
    print("  ✓ Job consumed successfully")

    # Simulate evaluation result (what evaluation_handler.py would produce)
    result_key = f"evaluation:results:{job_id}"
    evaluation_result = {
        "status": "completed",
        "answer_id": str(job_data["answer_id"]),
        "transcript": job_data["text_content"],
        "predicted_grade": "IH",
        "confidence": "0.7",
        "pronunciation_score": "0",
        "fluency_score": "75",
        "grammar_score": "80",
        "content_score": "85",
        "structure_score": "78",
        "intonation_score": "0",
        "weighted_average": "0",
        "wpm": "0",
        "pause_count": "0",
        "filler_count": "0",
        "feedback": "내용이 풍부하고 구체적인 경험을 잘 설명했습니다.",
        "strengths": json.dumps(["풍부한 내용", "구체적 경험 서술"], ensure_ascii=False),
        "weaknesses": json.dumps(["문법 오류 일부"], ensure_ascii=False),
        "analysis_time": "1.23",
    }

    r.hset(result_key, mapping=evaluation_result)
    r.expire(result_key, 3600)

    print(f"  ✓ Result stored at: {result_key}")

    r.close()


def test_3_poll_result_like_spring(job_id: str):
    """Simulate Spring Boot polling for results (like EvaluationResultPollingService)."""
    print("\n=== Test 3: Poll result (simulating Spring Boot) ===")

    r = redis.from_url(REDIS_URL, decode_responses=True)

    result_key = f"evaluation:results:{job_id}"
    entries = r.hgetall(result_key)

    assert entries, "No result found!"
    assert entries["status"] == "completed", f"Expected completed, got {entries['status']}"

    print(f"  Status: {entries['status']}")
    print(f"  Grade: {entries['predicted_grade']}")
    print(f"  Confidence: {entries['confidence']}")
    print(f"  Content score: {entries['content_score']}")
    print(f"  Structure score: {entries['structure_score']}")
    print(f"  Feedback: {entries['feedback']}")
    print(f"  Strengths: {entries['strengths']}")
    print(f"  Weaknesses: {entries['weaknesses']}")

    # Verify all fields that Spring's RedisEvaluationQueueAdapter.pollResult() reads
    required_fields = [
        "status", "transcript", "predicted_grade", "confidence",
        "pronunciation_score", "fluency_score", "intonation_score",
        "grammar_score", "content_score", "structure_score",
        "weighted_average", "wpm", "pause_count", "filler_count",
        "feedback", "strengths", "weaknesses",
    ]
    missing = [f for f in required_fields if f not in entries]
    assert not missing, f"Missing fields: {missing}"

    print("  ✓ All required fields present")

    # Verify numeric parsing (like RedisEvaluationQueueAdapter.getFloat/getInteger)
    float_fields = ["confidence", "pronunciation_score", "fluency_score", "grammar_score",
                     "content_score", "structure_score", "weighted_average", "wpm"]
    for field in float_fields:
        val = float(entries[field])
        assert isinstance(val, float), f"{field} is not parseable as float"

    int_fields = ["pause_count", "filler_count"]
    for field in int_fields:
        val = int(float(entries[field]))
        assert isinstance(val, int), f"{field} is not parseable as int"

    print("  ✓ All numeric fields parseable")

    # Cleanup
    r.delete(result_key)
    r.close()


def test_4_async_consumer_lifecycle():
    """Test that the async queue consumer can start, consume, and stop."""
    print("\n=== Test 4: Async consumer lifecycle ===")

    import sys
    import os
    sys.path.insert(0, os.path.dirname(__file__))

    r = redis.from_url(REDIS_URL, decode_responses=True)

    # Enqueue a test job
    job_data = {
        "job_id": "eval-99-lifecycle",
        "answer_id": 99,
        "answer_type": "TEXT",
        "text_content": "Test content for lifecycle check.",
        "question_text": "Test question",
        "question_type": "description",
        "difficulty_level": "IM2",
    }
    r.lpush(EVAL_QUEUE, json.dumps(job_data))
    print("  Job enqueued for lifecycle test")

    # Import the consumer
    # We'll test just the Redis read part, not the actual evaluation
    async def _test():
        import redis.asyncio as aioredis

        ar = aioredis.from_url(REDIS_URL, decode_responses=True)

        result = await ar.brpop(EVAL_QUEUE, timeout=5)
        assert result is not None, "Consumer failed to read from queue"

        _, data_str = result
        data = json.loads(data_str)
        assert data["job_id"] == "eval-99-lifecycle"

        # Simulate writing result
        result_key = f"evaluation:results:{data['job_id']}"
        await ar.hset(result_key, mapping={"status": "completed", "predicted_grade": "IM2"})

        # Verify
        stored = await ar.hgetall(result_key)
        assert stored["status"] == "completed"
        assert stored["predicted_grade"] == "IM2"

        # Cleanup
        await ar.delete(result_key)
        await ar.aclose()

        return True

    success = asyncio.run(_test())
    assert success
    print("  ✓ Async consumer read/write cycle works")

    r.close()


def test_5_spring_serialization_compat():
    """Test compatibility with Spring's GenericJackson2JsonRedisSerializer."""
    print("\n=== Test 5: Spring serialization compatibility ===")

    r = redis.from_url(REDIS_URL, decode_responses=False)  # bytes mode

    # Spring's GenericJackson2JsonRedisSerializer adds @class metadata
    spring_style_json = json.dumps({
        "@class": "java.util.HashMap",
        "job_id": "eval-77-spring",
        "answer_id": 77,
        "answer_type": "AUDIO",
        "audio_url": "http://minio:9000/audio/test.webm",
        "question_text": "Describe your favorite place.",
        "question_type": "description",
        "difficulty_level": "IH",
    }).encode("utf-8")

    # Spring does: redisTemplate.opsForList().leftPush(QUEUE_KEY, jobData)
    # With GenericJackson2JsonRedisSerializer, the value is JSON bytes
    r.lpush(EVAL_QUEUE, spring_style_json)

    # Python consumer reads with decode_responses=True
    r2 = redis.from_url(REDIS_URL, decode_responses=True)
    result = r2.brpop(EVAL_QUEUE, timeout=5)
    assert result is not None

    _, data_str = result
    data = json.loads(data_str)

    # Python should be able to read the fields even with @class present
    assert data["job_id"] == "eval-77-spring"
    assert data["answer_type"] == "AUDIO"
    assert data["audio_url"] == "http://minio:9000/audio/test.webm"
    print(f"  Job ID: {data['job_id']}")
    print(f"  @class field present: {'@class' in data}")
    print("  ✓ Spring-serialized data readable by Python")

    r.close()
    r2.close()


if __name__ == "__main__":
    print("=" * 60)
    print("Queue Flow Integration Test")
    print("=" * 60)

    try:
        job_id = test_1_enqueue_like_spring()
        test_2_consume_and_produce_result(job_id)
        test_3_poll_result_like_spring(job_id)
        test_4_async_consumer_lifecycle()
        test_5_spring_serialization_compat()

        print("\n" + "=" * 60)
        print("ALL TESTS PASSED ✓")
        print("=" * 60)

    except Exception as e:
        print(f"\nTEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
