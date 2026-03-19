-- V3__create_application_tables.sql

-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    firebase_uid VARCHAR(255) NOT NULL UNIQUE,
    email VARCHAR(255),
    display_name VARCHAR(255),
    profile_image_url VARCHAR(255),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. User Surveys Table
CREATE TABLE IF NOT EXISTS user_surveys (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    job_type VARCHAR(50) NOT NULL,
    student BOOLEAN NOT NULL DEFAULT FALSE,
    recent_lecture_type VARCHAR(50),
    living_type VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 3. Survey Detail Tables (ElementCollections)
CREATE TABLE IF NOT EXISTS user_leisure_activities (
    survey_id BIGINT NOT NULL REFERENCES user_surveys(id) ON DELETE CASCADE,
    leisure_type VARCHAR(50) NOT NULL,
    PRIMARY KEY (survey_id, leisure_type)
);

CREATE TABLE IF NOT EXISTS user_hobbies (
    survey_id BIGINT NOT NULL REFERENCES user_surveys(id) ON DELETE CASCADE,
    hobby_type VARCHAR(50) NOT NULL,
    PRIMARY KEY (survey_id, hobby_type)
);

CREATE TABLE IF NOT EXISTS user_sports (
    survey_id BIGINT NOT NULL REFERENCES user_surveys(id) ON DELETE CASCADE,
    sports_type VARCHAR(50) NOT NULL,
    PRIMARY KEY (survey_id, sports_type)
);

CREATE TABLE IF NOT EXISTS user_travel_preferences (
    survey_id BIGINT NOT NULL REFERENCES user_surveys(id) ON DELETE CASCADE,
    travel_type VARCHAR(50) NOT NULL,
    PRIMARY KEY (survey_id, travel_type)
);

-- 4. Questions Table
CREATE TABLE IF NOT EXISTS questions (
    id BIGSERIAL PRIMARY KEY,
    question_text TEXT NOT NULL,
    question_text_ko TEXT,
    topic VARCHAR(50) NOT NULL,
    topic_category VARCHAR(20) NOT NULL,
    question_type VARCHAR(30) NOT NULL,
    difficulty_level VARCHAR(10) NOT NULL,
    sample_answer_outline TEXT,
    used BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS question_follow_ups (
    question_id BIGINT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    follow_up TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS question_key_expressions (
    question_id BIGINT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    expression TEXT NOT NULL,
    PRIMARY KEY (question_id, expression)
);

-- 5. Exam Sets Table
CREATE TABLE IF NOT EXISTS exam_sets (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    difficulty_level VARCHAR(50) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'IN_PROGRESS',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS exam_set_questions (
    exam_set_id BIGINT NOT NULL REFERENCES exam_sets(id) ON DELETE CASCADE,
    question_id BIGINT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    question_order INTEGER NOT NULL,
    PRIMARY KEY (exam_set_id, question_order)
);

-- 6. Answers and Evaluations
CREATE TABLE IF NOT EXISTS answers (
    id BIGSERIAL PRIMARY KEY,
    exam_set_id BIGINT NOT NULL REFERENCES exam_sets(id) ON DELETE CASCADE,
    question_id BIGINT NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    answer_type VARCHAR(10) NOT NULL,
    text_content TEXT,
    audio_file_url VARCHAR(500),
    audio_duration FLOAT,
    status VARCHAR(20) NOT NULL DEFAULT 'SUBMITTED',
    submitted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    analyzed_at TIMESTAMP,
    evaluation_job_id VARCHAR(100),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS evaluation_results (
    id BIGSERIAL PRIMARY KEY,
    answer_id BIGINT NOT NULL UNIQUE REFERENCES answers(id) ON DELETE CASCADE,
    transcript TEXT,
    predicted_grade VARCHAR(5),
    confidence FLOAT,
    pronunciation_score FLOAT,
    fluency_score FLOAT,
    intonation_score FLOAT,
    grammar_score FLOAT,
    vocabulary_score FLOAT,
    coherence_score FLOAT,
    weighted_average FLOAT,
    wpm FLOAT,
    pause_count INTEGER,
    filler_count INTEGER,
    feedback TEXT,
    strengths TEXT,
    weaknesses TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 7. Learning and Scripts
CREATE TABLE IF NOT EXISTS scripts (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    topic_category VARCHAR(50) NOT NULL,
    topic VARCHAR(255) NOT NULL,
    question_type VARCHAR(50) NOT NULL,
    source_answer_id BIGINT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Seed Data for Dev Mode
INSERT INTO users (firebase_uid, email, display_name) 
VALUES ('dev-user-id', 'dev@cihal.com', 'Dev Admin')
ON CONFLICT (firebase_uid) DO NOTHING;
