-- Add metadata columns for OPIc-specific analysis
ALTER TABLE youtube_videos 
ADD COLUMN IF NOT EXISTS video_category VARCHAR(50),
ADD COLUMN IF NOT EXISTS tags TEXT[], -- Array of strings for skills/hashtags
ADD COLUMN IF NOT EXISTS instructor VARCHAR(100);

COMMENT ON COLUMN youtube_videos.video_category IS 'STRATEGY, MOCK_EXAM, MODEL_ANSWER, etc';
COMMENT ON COLUMN youtube_videos.tags IS 'OPIc skills like 발음, 억양, 템플릿';
COMMENT ON COLUMN youtube_videos.instructor IS 'Name of the teacher/instructor';
