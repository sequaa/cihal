"""Model Manager with GPU resource management using Mutex pattern."""

import asyncio
import gc
import logging
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any

import psutil

from app.config import get_settings

logger = logging.getLogger(__name__)


class ModelType(Enum):
    """Types of models managed."""

    LLM = "llm"
    WHISPER = "whisper"
    EMBEDDINGS = "embeddings"


@dataclass
class MemoryStats:
    """Memory usage statistics."""

    process_gb: float
    system_used_gb: float
    system_total_gb: float
    system_available_gb: float

    @property
    def is_critical(self) -> bool:
        """Check if memory is critically low."""
        settings = get_settings()
        return self.process_gb > settings.memory_threshold_gb


import contextvars
import uuid

# Global context variable for lock ownership
_lock_owner_cv = contextvars.ContextVar("_lock_owner_cv", default=None)


class AsyncRLock:
    """
    Reentrant Async Lock using contextvars.
    
    Allows the same execution context (including child tasks) 
    to acquire the lock multiple times without deadlocking.
    """
    def __init__(self):
        self._lock = asyncio.Lock()
        self._owner_token: str | None = None
        self._count = 0

    async def acquire(self) -> bool:
        curr_task = asyncio.current_task()
        task_info = f"{curr_task.get_name() if curr_task else 'None'}({id(curr_task)})"
        
        # Check if this context (or child tasks) already holds the lock
        current_token = _lock_owner_cv.get()
        if current_token is not None and self._owner_token == current_token:
            self._count += 1
            logger.debug(f"[AsyncRLock] Context reentrant acquire: task={task_info}, token={current_token[:6]}, count={self._count}")
            return True
        
        # If not, we must wait
        if self._lock.locked():
            logger.info(f"[AsyncRLock] Waiting for lock: task={task_info}, owner_token={str(self._owner_token)[:6]}")
            
        await self._lock.acquire()
        
        # Success! Create a new token for this ownership chain
        new_token = str(uuid.uuid4())
        self._owner_token = new_token
        _lock_owner_cv.set(new_token)
        self._count = 1
        logger.debug(f"[AsyncRLock] New ownership chain: task={task_info}, token={new_token[:6]}")
        return True

    def release(self):
        curr_task = asyncio.current_task()
        task_info = f"{curr_task.get_name() if curr_task else 'None'}({id(curr_task)})"
        
        current_token = _lock_owner_cv.get()
        if current_token is None or self._owner_token != current_token:
            owner_token_str = str(self._owner_token)[:6] if self._owner_token else "None"
            context_token_str = str(current_token)[:6] if current_token else "None"
            logger.error(f"[AsyncRLock] Release error: task={task_info}, ctx_token={context_token_str}, owner_token={owner_token_str}")
            # Fallback to normal release if forced, but usually this is an error
            raise RuntimeError("Cannot release a lock not owned by this context")
        
        self._count -= 1
        if self._count == 0:
            self._owner_token = None
            _lock_owner_cv.set(None)
            self._lock.release()
            logger.debug(f"[AsyncRLock] Final release: task={task_info}")
        else:
            logger.debug(f"[AsyncRLock] Partial release: task={task_info}, count={self._count}")

    async def __aenter__(self):
        await self.acquire()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.release()

    def locked(self) -> bool:
        return self._lock.locked()


class ModelManager:
    """
    Manages AI model lifecycle with GPU resource locking.

    Uses Mutex pattern to ensure only one heavy model operation
    runs at a time, preventing OOM on 32GB systems.
    """

    def __init__(self):
        self._llm_model = None
        self._llm_tokenizer = None
        self._embed_model = None
        self._whisper_loaded = False

        self._gpu_lock = AsyncRLock()
        self._last_activity = time.time()

        self._settings = get_settings()
        logger.info("ModelManager initialized")

    @property
    def gpu_lock(self) -> AsyncRLock:
        """Get the GPU lock for external use."""
        return self._gpu_lock

    def _touch(self):
        """Update last activity timestamp."""
        self._last_activity = time.time()

    def get_memory_stats(self) -> MemoryStats:
        """Get current memory usage."""
        process = psutil.Process()
        vm = psutil.virtual_memory()

        return MemoryStats(
            process_gb=process.memory_info().rss / (1024**3),
            system_used_gb=vm.used / (1024**3),
            system_total_gb=vm.total / (1024**3),
            system_available_gb=vm.available / (1024**3),
        )

    def _clear_metal_cache(self):
        """Clear Metal GPU cache if available."""
        try:
            import mlx.core as mx

            mx.clear_cache()
            logger.debug("Metal cache cleared")
        except (ImportError, AttributeError):
            pass

    def _force_gc(self):
        """Force garbage collection and clear Metal cache."""
        gc.collect()
        self._clear_metal_cache()

    # ==================== LLM (Qwen3.5-9B) ====================

    def load_llm(self) -> tuple[Any, Any]:
        """
        Load LLM model and tokenizer.

        Returns:
            Tuple of (model, tokenizer)
        """
        if self._llm_model is not None:
            logger.debug("LLM already loaded")
            return self._llm_model, self._llm_tokenizer

        logger.info(f"Loading LLM: {self._settings.llm_model}")
        start = time.time()

        from mlx_lm import load

        self._llm_model, self._llm_tokenizer = load(self._settings.llm_model)

        elapsed = time.time() - start
        mem = self.get_memory_stats()
        logger.info(
            f"LLM loaded in {elapsed:.1f}s, "
            f"process memory: {mem.process_gb:.1f}GB"
        )

        self._touch()
        return self._llm_model, self._llm_tokenizer

    def unload_llm(self):
        """Unload LLM model and free memory."""
        if self._llm_model is None:
            return

        logger.info("Unloading LLM")
        del self._llm_model
        del self._llm_tokenizer
        self._llm_model = None
        self._llm_tokenizer = None

        self._force_gc()

        mem = self.get_memory_stats()
        logger.info(f"LLM unloaded, process memory: {mem.process_gb:.1f}GB")

    def generate(
        self,
        prompt: str,
        max_tokens: int | None = None,
        temperature: float | None = None,
        system_prompt: str | None = None,
    ) -> str:
        """
        Generate text using LLM.
        """
        model, tokenizer = self.load_llm()

        from mlx_lm import generate
        from mlx_lm.sample_utils import make_sampler

        # Use Chat Template for Instruct models if possible
        if hasattr(tokenizer, "apply_chat_template"):
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            
            # Use specific markers for Qwen to encourage immediate JSON and discourage yapping
            formatted_prompt = tokenizer.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
        else:
            formatted_prompt = prompt

        temp = temperature if temperature is not None else self._settings.llm_temperature
        # Temperature 0.0 for maximum consistency in extraction tasks
        sampler = make_sampler(temp=temp)

        self._touch()
        return generate(
            model,
            tokenizer,
            prompt=formatted_prompt,
            max_tokens=max_tokens or self._settings.llm_max_tokens,
            sampler=sampler,
        )

    @property
    def llm_loaded(self) -> bool:
        """Check if LLM is loaded."""
        return self._llm_model is not None

    def get_outlines_model(self) -> Any:
        """
        Get outlines wrapper for the MLX model.
        """
        model, tokenizer = self.load_llm()
        
        import outlines
        return outlines.models.from_mlxlm(model, tokenizer)

    # ==================== Whisper (STT) ====================

    def transcribe(self, audio_path: str) -> dict:
        """
        Transcribe audio using MLX Whisper.

        Args:
            audio_path: Path to audio file

        Returns:
            Dict with 'text' and optional 'segments'
        """
        logger.info(f"Transcribing: {audio_path}")
        start = time.time()

        import mlx_whisper

        result = mlx_whisper.transcribe(
            audio_path,
            path_or_hf_repo=f"mlx-community/whisper-{self._settings.whisper_model}",
        )

        elapsed = time.time() - start
        logger.info(f"Transcription completed in {elapsed:.1f}s")

        self._touch()
        self._whisper_loaded = True
        return result

    def unload_whisper(self):
        """
        Signal that whisper transcription is done.
        MLX Whisper doesn't keep model in memory between calls,
        but we clear cache to free GPU memory.
        """
        if self._whisper_loaded:
            self._force_gc()
            self._whisper_loaded = False
            logger.debug("Whisper cache cleared")

    # ==================== Embeddings (BGE-M3) ====================

    # Instruction prefixes for BGE-M3 (improves retrieval quality)
    QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "
    DOCUMENT_INSTRUCTION = ""  # BGE-M3 documents don't need instruction

    def load_embeddings(self):
        """Load embedding model."""
        if self._embed_model is not None:
            logger.debug("Embedding model already loaded")
            return self._embed_model

        logger.info(f"Loading embeddings: {self._settings.embedding_model}")
        start = time.time()

        from sentence_transformers import SentenceTransformer

        self._embed_model = SentenceTransformer(self._settings.embedding_model)

        elapsed = time.time() - start
        mem = self.get_memory_stats()
        logger.info(
            f"Embeddings loaded in {elapsed:.1f}s, "
            f"process memory: {mem.process_gb:.1f}GB"
        )

        self._touch()
        return self._embed_model

    def unload_embeddings(self):
        """Unload embedding model."""
        if self._embed_model is None:
            return

        logger.info("Unloading embeddings")
        del self._embed_model
        self._embed_model = None

        self._force_gc()

        mem = self.get_memory_stats()
        logger.info(f"Embeddings unloaded, process memory: {mem.process_gb:.1f}GB")

    def embed(self, texts: str | list[str]) -> list[list[float]]:
        """
        Generate embeddings for document text(s).

        Uses L2 normalization for cosine similarity compatibility.

        Args:
            texts: Single text or list of texts

        Returns:
            List of embedding vectors (1024 dimensions for BGE-M3)
        """
        model = self.load_embeddings()

        if isinstance(texts, str):
            texts = [texts]

        # Add document instruction prefix if configured
        if self.DOCUMENT_INSTRUCTION:
            texts = [self.DOCUMENT_INSTRUCTION + t for t in texts]

        self._touch()
        # normalize_embeddings=True applies L2 normalization
        embeddings = model.encode(
            texts, convert_to_numpy=True, normalize_embeddings=True
        )
        return embeddings.tolist()

    def embed_query(self, text: str) -> list[float]:
        """
        Embed a single query text with instruction prefix.

        Uses L2 normalization and query-specific instruction for better retrieval.
        """
        model = self.load_embeddings()

        # Add query instruction prefix
        query_text = self.QUERY_INSTRUCTION + text

        self._touch()
        # normalize_embeddings=True applies L2 normalization
        embedding = model.encode(
            query_text, convert_to_numpy=True, normalize_embeddings=True
        )
        return embedding.tolist()

    @property
    def embeddings_loaded(self) -> bool:
        """Check if embeddings model is loaded."""
        return self._embed_model is not None

    # ==================== Lifecycle Management ====================

    def unload_all(self):
        """Unload all models and free memory."""
        logger.info("Unloading all models")
        self.unload_llm()
        self.unload_embeddings()
        self.unload_whisper()

        mem = self.get_memory_stats()
        logger.info(f"All models unloaded, process memory: {mem.process_gb:.1f}GB")

    def check_idle_timeout(self) -> bool:
        """
        Check if models should be unloaded due to idle timeout.

        Returns:
            True if models were unloaded
        """
        idle_seconds = time.time() - self._last_activity
        if idle_seconds > self._settings.idle_timeout_seconds:
            logger.info(f"Idle timeout ({idle_seconds:.0f}s), unloading models")
            self.unload_all()
            return True
        return False

    def get_status(self) -> dict:
        """Get current status of all models."""
        mem = self.get_memory_stats()
        return {
            "llm_loaded": self.llm_loaded,
            "llm_model": self._settings.llm_model if self.llm_loaded else None,
            "embeddings_loaded": self.embeddings_loaded,
            "embedding_model": (
                self._settings.embedding_model if self.embeddings_loaded else None
            ),
            "memory": {
                "process_gb": round(mem.process_gb, 2),
                "system_available_gb": round(mem.system_available_gb, 2),
                "is_critical": mem.is_critical,
            },
            "idle_seconds": round(time.time() - self._last_activity, 0),
        }


# Singleton instance
_manager: ModelManager | None = None


def get_model_manager() -> ModelManager:
    """Get or create the singleton ModelManager instance."""
    global _manager
    if _manager is None:
        _manager = ModelManager()
    return _manager
