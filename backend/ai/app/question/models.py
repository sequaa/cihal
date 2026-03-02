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


class TopicCategory(str, Enum):
    """OPIc topic categories."""

    SURVEY = "survey"  # 선택형 주제
    UNEXPECTED = "unexpected"  # 돌발형 주제


class DifficultyLevel(str, Enum):
    """OPIc difficulty levels."""

    IM1 = "IM1"  # Intermediate Mid 1
    IM2 = "IM2"  # Intermediate Mid 2
    IM3 = "IM3"  # Intermediate Mid 3
    IH = "IH"  # Intermediate High
    AL = "AL"  # Advanced Low


@dataclass
class GeneratedQuestion:
    """A generated OPIc question with supporting materials."""

    question_text: str  # English question
    question_text_ko: str  # Korean translation
    topic_category: TopicCategory
    topic: str
    question_type: QuestionType
    difficulty_level: DifficultyLevel
    follow_up_questions: list[str] = field(default_factory=list)
    sample_answer_outline: str = ""
    key_expressions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON response."""
        return {
            "question_text": self.question_text,
            "question_text_ko": self.question_text_ko,
            "topic_category": self.topic_category.value,
            "topic": self.topic,
            "question_type": self.question_type.value,
            "difficulty_level": self.difficulty_level.value,
            "follow_up_questions": self.follow_up_questions,
            "sample_answer_outline": self.sample_answer_outline,
            "key_expressions": self.key_expressions,
        }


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
