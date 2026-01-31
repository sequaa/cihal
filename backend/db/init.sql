-- CIHAL Database Schema
-- Combined schema for Spring Boot API + RAG Pipeline
-- Requires pgvector extension

CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================
-- YouTube RAG Pipeline Tables
-- ============================================

-- YouTube video metadata
CREATE TABLE IF NOT EXISTS youtube_videos (
    id SERIAL PRIMARY KEY,
    video_id VARCHAR(20) UNIQUE NOT NULL,
    title VARCHAR(500),
    channel_name VARCHAR(200),
    duration_seconds INTEGER,
    extraction_method VARCHAR(20) NOT NULL CHECK (extraction_method IN ('transcript', 'stt')),
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'completed', 'failed')),
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- YouTube content chunks with embeddings
CREATE TABLE IF NOT EXISTS youtube_chunks (
    id SERIAL PRIMARY KEY,
    video_id VARCHAR(20) NOT NULL REFERENCES youtube_videos(video_id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    content_type VARCHAR(20) NOT NULL CHECK (content_type IN ('raw', 'processed')),
    chunk_index INTEGER NOT NULL,
    start_time FLOAT,
    end_time FLOAT,
    embedding vector(1024),  -- BGE-M3 uses 1024 dimensions
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for efficient querying
CREATE INDEX IF NOT EXISTS idx_youtube_videos_status ON youtube_videos(status);
CREATE INDEX IF NOT EXISTS idx_youtube_chunks_video_id ON youtube_chunks(video_id);
CREATE INDEX IF NOT EXISTS idx_youtube_chunks_content_type ON youtube_chunks(content_type);

-- HNSW index for vector similarity search (faster than IVFFlat for < 1M rows)
CREATE INDEX IF NOT EXISTS idx_youtube_chunks_embedding ON youtube_chunks
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- Function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Trigger for youtube_videos updated_at
DROP TRIGGER IF EXISTS update_youtube_videos_updated_at ON youtube_videos;
CREATE TRIGGER update_youtube_videos_updated_at
    BEFORE UPDATE ON youtube_videos
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- ============================================
-- Spring Boot JPA Tables
-- Note: indexing_jobs table is auto-created by JPA ddl-auto
-- ============================================
