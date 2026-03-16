-- V1__init.sql

CREATE TABLE youtube_channels (
    id BIGSERIAL PRIMARY KEY,
    channel_id VARCHAR(255) NOT NULL UNIQUE,
    handle VARCHAR(255) NOT NULL,
    channel_name VARCHAR(255),
    last_sync_time TIMESTAMP,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE youtube_videos (
    id BIGSERIAL PRIMARY KEY,
    video_id VARCHAR(255) NOT NULL UNIQUE,
    youtube_url VARCHAR(255) NOT NULL,
    channel_id BIGINT REFERENCES youtube_channels(id),
    video_title VARCHAR(255),
    
    -- Metadata fields populated by Python AI Server
    topic_category VARCHAR(255),
    target_level VARCHAR(50),
    question_type VARCHAR(100),
    
    status VARCHAR(50) NOT NULL, -- PENDING, PROCESSING, COMPLETED, FAILED
    progress INTEGER DEFAULT 0,
    current_step VARCHAR(255),
    error_message TEXT,
    
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Indexing for fast search and job queue processing
CREATE INDEX idx_youtube_videos_status ON youtube_videos(status);
CREATE INDEX idx_youtube_videos_channel_id ON youtube_videos(channel_id);
