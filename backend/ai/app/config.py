"""Application configuration using pydantic-settings."""

from functools import lru_cache
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "cihal"
    db_user: str = "cihal"
    db_password: str = "cihal123"

    # Processing
    chunk_size: int = 500
    chunk_overlap: int = 50
    max_video_duration: int = 7200  # 2 hours in seconds

    # Temp directories
    temp_video_dir: str = "/tmp/youtube_videos"

    # MLX LLM (Qwen3.5-9B)
    llm_model: str = "mlx-community/Qwen3.5-9B-MLX-4bit"
    llm_temperature: float = 0.3
    llm_max_tokens: int = 8192  # Increased for longer responses
    llm_context_window: int = 32768  # Soft limit for RAG context (Native 262K)

    # MLX Whisper (STT)
    whisper_model: str = "large-v3-turbo"

    # Embedding (BGE-M3)
    embedding_model: str = "BAAI/bge-m3"
    embedding_dimension: int = 1024

    # Memory Management
    memory_threshold_gb: float = 24.0  # Trigger cleanup when exceeding this
    idle_timeout_seconds: int = 300  # Unload models after 5 min idle

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def db_connection_string(self) -> str:
        """PostgreSQL connection string for SQLAlchemy."""
        return f"postgresql+psycopg://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"

    @property
    def async_db_connection_string(self) -> str:
        """Async PostgreSQL connection string."""
        return f"postgresql+asyncpg://{self.db_user}:{self.db_password}@{self.db_host}:{self.db_port}/{self.db_name}"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
