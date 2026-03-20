"""Data models for OPIc question generation."""

from dataclasses import dataclass, field
from enum import Enum


class QuestionType(str, Enum):
    """OPIc question types."""

    SELF_INTRODUCTION = "self_introduction"  # 자기소개
    DESCRIPTION = "description"  # 묘사
    HABIT_ROUTINE = "habit_routine"  # 습관/루틴
    PAST_EXPERIENCE = "past_experience"  # 과거 경험
    COMPARISON = "comparison"  # 비교
    ROLEPLAY = "roleplay"  # 롤플레이
    ADVANCED = "advanced"  # 심화/사회적 이슈


class TopicCategory(str, Enum):
    """OPIc topic categories."""

    SURVEY = "survey"  # 선택형 주제
    UNEXPECTED = "unexpected"  # 돌발형 주제


from pydantic import BaseModel, Field


class ExtractedQuestion(BaseModel):
    """A question extracted from a mock exam transcript."""

    rationale: str = Field(..., description="Brief reason why this was identified as a question from the transcript")
    question_text: str = Field(..., description="Original English question text")
    question_text_ko: str = Field(..., description="Natural Korean translation")
    topic: str = Field(..., description="Inferred OPIc topic (e.g., Housing, Music, Travel)")
    question_type: QuestionType = Field(..., description="Categorized OPIc question format")


class GeneratedQuestionModel(BaseModel):
    """A synthesized OPIc question with supporting materials."""

    question_text: str
    question_text_ko: str
    topic: str
    question_type: QuestionType
    follow_up_questions: list[str] = Field(default_factory=list)
    sample_answer_outline: str = ""
    key_expressions: list[str] = Field(default_factory=list)




# Available topics for question generation
AVAILABLE_TOPICS = [
    "여행",
    "음악",
    "영화",
    "운동/헬스",
    "요리",
    "쇼핑",
    "기술/인터넷",
    "집/주거",
    "직장/학교",
    "취미",
    "휴가",
    "카페/레스토랑",
    "공원",
    "교통",
    "날씨",
    "건강",
    "패션",
    "반려동물",
    "친구/가족",
    "독서",
]
