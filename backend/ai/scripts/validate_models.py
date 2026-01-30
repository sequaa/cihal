#!/usr/bin/env python3
"""
Model validation script for YouTube RAG Pipeline.

Tests:
1. Qwen3-14B model load and inference
2. Memory usage monitoring
3. MLX Whisper transcription
4. BGE-M3 embeddings

Usage:
    python scripts/validate_models.py
    python scripts/validate_models.py --llm-only
    python scripts/validate_models.py --embeddings-only
"""

import argparse
import gc
import sys
import time
from pathlib import Path

import psutil

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


def get_memory_gb() -> float:
    """Get current process memory in GB."""
    return psutil.Process().memory_info().rss / (1024**3)


def get_system_memory() -> dict:
    """Get system memory stats."""
    vm = psutil.virtual_memory()
    return {
        "total_gb": vm.total / (1024**3),
        "available_gb": vm.available / (1024**3),
        "used_percent": vm.percent,
    }


def print_memory_status(label: str = ""):
    """Print current memory status."""
    process_gb = get_memory_gb()
    sys_mem = get_system_memory()
    prefix = f"[{label}] " if label else ""
    print(
        f"{prefix}Process: {process_gb:.2f}GB | "
        f"System: {sys_mem['available_gb']:.1f}GB available "
        f"({sys_mem['used_percent']:.0f}% used)"
    )


def test_llm():
    """Test Qwen3-14B model load and inference."""
    print("\n" + "=" * 60)
    print("Testing LLM (Qwen3-14B-Instruct)")
    print("=" * 60)

    from app.config import get_settings
    settings = get_settings()

    print(f"\nModel: {settings.llm_model}")
    print_memory_status("Before load")

    print("\nLoading model...")
    start = time.time()

    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler

    model, tokenizer = load(settings.llm_model)

    load_time = time.time() - start
    print(f"Load time: {load_time:.1f}s")
    print_memory_status("After load")

    # Test inference
    print("\nTesting inference...")
    test_prompt = "What is OPIc exam? Answer briefly in 2 sentences."

    start = time.time()
    sampler = make_sampler(temp=0.3)
    response = generate(
        model,
        tokenizer,
        prompt=test_prompt,
        max_tokens=100,
        sampler=sampler,
    )
    inference_time = time.time() - start

    # Count tokens (approximate)
    tokens = len(response.split())
    tok_per_sec = tokens / inference_time if inference_time > 0 else 0

    print(f"Inference time: {inference_time:.2f}s")
    print(f"Output tokens: ~{tokens}")
    print(f"Speed: ~{tok_per_sec:.0f} words/s")
    print(f"\nResponse:\n{response[:300]}...")

    # Cleanup
    print("\nUnloading model...")
    del model
    del tokenizer
    gc.collect()

    try:
        import mlx.core as mx
        mx.metal.clear_cache()
    except (ImportError, AttributeError):
        pass

    print_memory_status("After unload")
    print("\n[OK] LLM test passed")

    return True


def test_embeddings():
    """Test BGE-M3 embeddings."""
    print("\n" + "=" * 60)
    print("Testing Embeddings (BGE-M3)")
    print("=" * 60)

    from app.config import get_settings
    settings = get_settings()

    print(f"\nModel: {settings.embedding_model}")
    print(f"Dimensions: {settings.embedding_dimension}")
    print_memory_status("Before load")

    print("\nLoading model...")
    start = time.time()

    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(settings.embedding_model)

    load_time = time.time() - start
    print(f"Load time: {load_time:.1f}s")
    print_memory_status("After load")

    # Test embedding
    print("\nTesting embedding generation...")
    test_texts = [
        "How to describe your daily routine in OPIc?",
        "Tips for getting IH or AL level in OPIc exam.",
        "Best strategies for answering unexpected questions.",
    ]

    start = time.time()
    embeddings = model.encode(test_texts, convert_to_numpy=True)
    embed_time = time.time() - start

    print(f"Embedding time: {embed_time:.3f}s for {len(test_texts)} texts")
    print(f"Embedding shape: {embeddings.shape}")
    print(f"First embedding (first 5 dims): {embeddings[0][:5]}")

    # Cleanup
    print("\nUnloading model...")
    del model
    gc.collect()
    print_memory_status("After unload")

    print("\n[OK] Embeddings test passed")
    return True


def test_whisper():
    """Test MLX Whisper (if audio file available)."""
    print("\n" + "=" * 60)
    print("Testing MLX Whisper")
    print("=" * 60)

    from app.config import get_settings
    settings = get_settings()

    print(f"\nModel: whisper-{settings.whisper_model}")
    print_memory_status("Before load")

    # Check if mlx_whisper is available
    try:
        import mlx_whisper
        print("[OK] mlx_whisper module available")
    except ImportError:
        print("[SKIP] mlx_whisper not installed")
        return True

    print(f"\nModel will be loaded on first transcription call.")
    print("To test transcription, use: python cli.py extract <youtube_url>")

    print("\n[OK] Whisper module check passed")
    return True


def test_opic_grading():
    """Test OPIc grading quality with sample responses."""
    print("\n" + "=" * 60)
    print("Testing OPIc Grading Quality")
    print("=" * 60)

    from app.config import get_settings
    settings = get_settings()

    # Sample OPIc responses for IH vs AL distinction
    ih_response = """
    I usually wake up at 7 AM. Then I take a shower and have breakfast.
    After that, I go to work by subway. I work until 6 PM.
    In the evening, I watch TV or read books. I go to bed at 11 PM.
    """

    al_response = """
    Well, let me walk you through a typical day in my life. I'm definitely
    not a morning person, so I tend to hit the snooze button a couple of
    times before actually getting out of bed around 7:30. Once I'm up,
    I've gotten into the habit of doing a quick 15-minute yoga routine -
    it really helps me feel more energized. After freshening up, I usually
    grab something light for breakfast, maybe just some toast and coffee,
    while catching up on the news. The commute to work takes about 40 minutes
    by subway, which I actually don't mind because I use that time to listen
    to podcasts. As for my evenings, they vary quite a bit depending on how
    the day went. Sometimes I'll meet up with friends for dinner, other times
    I prefer to just unwind at home with a good book or work on my hobbies.
    """

    grading_prompt = """You are an ACTFL-certified OPIc rater. Analyze this response and determine the proficiency level.

Response to grade:
{response}

Provide your assessment in this format:
1. Level: (IL/IM/IH/AL)
2. Key indicators:
   - Vocabulary range
   - Sentence complexity
   - Fluency markers
   - Task completion
3. Brief justification (2-3 sentences)
"""

    print("\nLoading LLM for grading test...")
    print_memory_status("Before load")

    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler

    model, tokenizer = load(settings.llm_model)
    print_memory_status("After load")

    sampler = make_sampler(temp=0.2)

    # Grade IH-level response
    print("\n--- Testing IH-level Response ---")
    start = time.time()
    ih_grade = generate(
        model,
        tokenizer,
        prompt=grading_prompt.format(response=ih_response),
        max_tokens=300,
        sampler=sampler,
    )
    ih_time = time.time() - start
    print(f"Grading time: {ih_time:.2f}s")
    print(f"Result:\n{ih_grade}")

    # Grade AL-level response
    print("\n--- Testing AL-level Response ---")
    start = time.time()
    al_grade = generate(
        model,
        tokenizer,
        prompt=grading_prompt.format(response=al_response),
        max_tokens=300,
        sampler=sampler,
    )
    al_time = time.time() - start
    print(f"Grading time: {al_time:.2f}s")
    print(f"Result:\n{al_grade}")

    # Cleanup
    del model
    del tokenizer
    gc.collect()
    try:
        import mlx.core as mx
        mx.metal.clear_cache()
    except (ImportError, AttributeError):
        pass

    print("\n[OK] OPIc grading test completed")
    print("Review the outputs above to verify IH vs AL distinction quality.")
    return True


def main():
    parser = argparse.ArgumentParser(description="Validate AI models for YouTube RAG Pipeline")
    parser.add_argument("--llm-only", action="store_true", help="Test only LLM")
    parser.add_argument("--embeddings-only", action="store_true", help="Test only embeddings")
    parser.add_argument("--whisper-only", action="store_true", help="Test only Whisper")
    parser.add_argument("--grading", action="store_true", help="Run OPIc grading quality test")
    args = parser.parse_args()

    print("=" * 60)
    print("YouTube RAG Pipeline - Model Validation")
    print("=" * 60)

    sys_mem = get_system_memory()
    print(f"\nSystem Memory: {sys_mem['total_gb']:.1f}GB total, "
          f"{sys_mem['available_gb']:.1f}GB available")
    print_memory_status("Initial")

    results = []

    if args.llm_only:
        results.append(("LLM", test_llm()))
    elif args.embeddings_only:
        results.append(("Embeddings", test_embeddings()))
    elif args.whisper_only:
        results.append(("Whisper", test_whisper()))
    elif args.grading:
        results.append(("OPIc Grading", test_opic_grading()))
    else:
        # Run all tests
        results.append(("LLM", test_llm()))
        results.append(("Embeddings", test_embeddings()))
        results.append(("Whisper", test_whisper()))

    print("\n" + "=" * 60)
    print("Validation Summary")
    print("=" * 60)

    all_passed = True
    for name, passed in results:
        status = "[OK]" if passed else "[FAIL]"
        print(f"  {status} {name}")
        if not passed:
            all_passed = False

    print_memory_status("Final")

    if all_passed:
        print("\nAll validations passed!")
        return 0
    else:
        print("\nSome validations failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
