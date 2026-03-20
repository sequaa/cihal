-- V4__remove_difficulty_from_questions.sql
-- Remove difficulty_level from questions table since OPIc exam difficulty is determined by test composition, not individual questions.

ALTER TABLE questions DROP COLUMN IF EXISTS difficulty_level;
