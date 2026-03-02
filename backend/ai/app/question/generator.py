"""OPIc question generator using LLM."""

import json
import logging
import re
from typing import Any

from app.orchestrator import get_model_manager
from app.question.models import (
    DifficultyLevel,
    GeneratedQuestion,
    QuestionType,
    TopicCategory,
)
from app.question.prompts import (
    BATCH_GENERATION_PROMPT,
    LEVEL_GUIDELINES,
    QUESTION_GENERATION_PROMPT,
)

logger = logging.getLogger(__name__)


def _extract_json(response: str) -> str:
    """
    Extract JSON from LLM response, removing thinking tags and extra text.

    Handles Qwen3's <think>...</think> tags and finds JSON content.
    """
    # Remove <think>...</think> blocks
    cleaned = re.sub(r"<think>.*?</think>", "", response, flags=re.DOTALL)

    # If </think> exists without opening tag, take content after it
    if "</think>" in cleaned:
        cleaned = cleaned.split("</think>")[-1]

    # Remove markdown code blocks
    cleaned = re.sub(r"```json\s*", "", cleaned)
    cleaned = re.sub(r"```\s*", "", cleaned)

    # Find positions of first { and [
    obj_pos = cleaned.find("{")
    arr_pos = cleaned.find("[")

    # Determine which comes first (or if only one exists)
    if obj_pos == -1 and arr_pos == -1:
        return cleaned.strip()

    # Extract based on which delimiter comes first
    if arr_pos == -1 or (obj_pos != -1 and obj_pos < arr_pos):
        # Extract JSON object
        start = obj_pos
        brace_count = 0
        for i, char in enumerate(cleaned[start:], start):
            if char == "{":
                brace_count += 1
            elif char == "}":
                brace_count -= 1
                if brace_count == 0:
                    return cleaned[start : i + 1]
    else:
        # Extract JSON array
        start = arr_pos
        bracket_count = 0
        for i, char in enumerate(cleaned[start:], start):
            if char == "[":
                bracket_count += 1
            elif char == "]":
                bracket_count -= 1
                if bracket_count == 0:
                    return cleaned[start : i + 1]

    return cleaned.strip()


def _create_fallback_question(
    topic: str,
    topic_category: TopicCategory,
    question_type: QuestionType,
    difficulty_level: DifficultyLevel,
) -> GeneratedQuestion:
    """Create a fallback question when JSON parsing fails."""
    fallback_questions = {
        QuestionType.SELF_INTRODUCTION: (
            f"Tell me about yourself and your interest in {topic}.",
            f"자기소개와 {topic}에 대한 관심에 대해 말해주세요.",
        ),
        QuestionType.DESCRIPTION: (
            f"Can you describe your favorite place related to {topic}?",
            f"{topic}와 관련된 좋아하는 장소를 설명해주시겠어요?",
        ),
        QuestionType.HABIT_ROUTINE: (
            f"What is your typical routine when it comes to {topic}?",
            f"{topic}에 관한 당신의 일반적인 루틴은 무엇인가요?",
        ),
        QuestionType.PAST_EXPERIENCE: (
            f"Tell me about a memorable experience you had with {topic}.",
            f"{topic}와 관련된 기억에 남는 경험에 대해 말해주세요.",
        ),
        QuestionType.COMPARISON: (
            f"How has your experience with {topic} changed over time?",
            f"{topic}에 대한 경험이 시간이 지나면서 어떻게 변했나요?",
        ),
        QuestionType.ROLEPLAY: (
            f"Imagine you need to help a friend with {topic}. What would you say?",
            f"친구를 {topic}에 대해 도와줘야 한다고 상상해보세요. 뭐라고 말하시겠어요?",
        ),
    }

    if topic_category == TopicCategory.UNEXPECTED:
        en_text = f"What would you do if something unexpected happened related to {topic}?"
        ko_text = f"{topic}와 관련해서 예상치 못한 일이 생기면 어떻게 하시겠어요?"
    else:
        en_text, ko_text = fallback_questions.get(
            question_type,
            (
                f"Tell me about your experience with {topic}.",
                f"{topic}에 대한 경험을 말해주세요.",
            ),
        )

    return GeneratedQuestion(
        question_text=en_text,
        question_text_ko=ko_text,
        topic_category=topic_category,
        topic=topic,
        question_type=question_type,
        difficulty_level=difficulty_level,
        follow_up_questions=["Can you tell me more about that?"],
        sample_answer_outline="1) Introduction 2) Details 3) Conclusion",
        key_expressions=["I would like to talk about...", "In my experience..."],
    )


class QuestionGenerator:
    """
    Generates OPIc questions using LLM.

    Uses prompt engineering with Qwen3-14B to create authentic
    OPIc-style questions without RAG dependency.
    """

    def __init__(
        self,
        max_tokens: int = 1024,
        temperature: float = 0.8,
    ):
        """
        Initialize question generator.

        Args:
            max_tokens: Maximum tokens for LLM response
            temperature: Sampling temperature (higher = more creative)
        """
        self.max_tokens = max_tokens
        self.temperature = temperature

    def generate(
        self,
        topic: str,
        topic_category: TopicCategory,
        question_type: QuestionType,
        difficulty_level: DifficultyLevel,
    ) -> GeneratedQuestion:
        """
        Generate a single OPIc question.

        Args:
            topic: Question topic (e.g., "여행", "음악")
            question_type: Type of question to generate
            difficulty_level: Target difficulty level

        Returns:
            GeneratedQuestion with all fields populated
        """
        manager = get_model_manager()

        prompt = QUESTION_GENERATION_PROMPT.format(
            topic=topic,
            topic_category=topic_category.value,
            question_type=question_type.value,
            difficulty_level=difficulty_level.value,
        )

        logger.info(
            f"Generating question: topic={topic}, "
            f"category={topic_category.value}, type={question_type.value}, level={difficulty_level.value}"
        )

        raw_response = manager.generate(
            prompt=prompt,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )

        return self._parse_response(
            raw_response, topic, topic_category, question_type, difficulty_level
        )

    def generate_batch(
        self,
        topic: str,
        difficulty_level: DifficultyLevel,
        count: int = 3,
    ) -> list[GeneratedQuestion]:
        """
        Generate multiple diverse OPIc questions.

        Args:
            topic: Question topic
            difficulty_level: Target difficulty level
            count: Number of questions to generate (1-7)

        Returns:
            List of GeneratedQuestion objects
        """
        count = max(1, min(7, count))  # Clamp between 1 and 7
        manager = get_model_manager()

        prompt = BATCH_GENERATION_PROMPT.format(
            topic=topic,
            difficulty_level=difficulty_level.value,
            count=count,
            level_guidelines=LEVEL_GUIDELINES.get(difficulty_level.value, ""),
        )

        logger.info(
            f"Generating batch: topic={topic}, "
            f"level={difficulty_level.value}, count={count}"
        )

        raw_response = manager.generate(
            prompt=prompt,
            max_tokens=self.max_tokens * count,
            temperature=self.temperature,
        )

        return self._parse_batch_response(
            raw_response, topic, difficulty_level, count
        )

    def _parse_response(
        self,
        raw_response: str,
        topic: str,
        topic_category: TopicCategory,
        question_type: QuestionType,
        difficulty_level: DifficultyLevel,
    ) -> GeneratedQuestion:
        """Parse LLM response into GeneratedQuestion."""
        try:
            json_str = _extract_json(raw_response)
            data = json.loads(json_str)

            # Handle case where LLM returns array instead of object
            if isinstance(data, list) and len(data) > 0:
                data = data[0]

            return GeneratedQuestion(
                question_text=data.get("question_text", ""),
                question_text_ko=data.get("question_text_ko", ""),
                topic_category=topic_category,
                topic=topic,
                question_type=question_type,
                difficulty_level=difficulty_level,
                follow_up_questions=data.get("follow_up_questions", []),
                sample_answer_outline=data.get("sample_answer_outline", ""),
                key_expressions=data.get("key_expressions", []),
            )
        except (json.JSONDecodeError, KeyError, AttributeError) as e:
            logger.warning(f"Failed to parse LLM response: {e}")
            logger.debug(f"Raw response: {raw_response[:500]}")
            return _create_fallback_question(topic, topic_category, question_type, difficulty_level)

    def _parse_batch_response(
        self,
        raw_response: str,
        topic: str,
        difficulty_level: DifficultyLevel,
        expected_count: int,
    ) -> list[GeneratedQuestion]:
        """Parse batch LLM response into list of GeneratedQuestion."""
        questions = []

        try:
            json_str = _extract_json(raw_response)
            data = json.loads(json_str)

            if not isinstance(data, list):
                data = [data]

            for item in data:
                q_type_str = item.get("question_type", "past_experience")
                try:
                    q_type = QuestionType(q_type_str)
                except ValueError:
                    q_type = QuestionType.PAST_EXPERIENCE
                    
                t_cat_str = item.get("topic_category", "survey")
                try:
                    t_cat = TopicCategory(t_cat_str)
                except ValueError:
                    t_cat = TopicCategory.SURVEY

                questions.append(
                    GeneratedQuestion(
                        question_text=item.get("question_text", ""),
                        question_text_ko=item.get("question_text_ko", ""),
                        topic_category=t_cat,
                        topic=topic,
                        question_type=q_type,
                        difficulty_level=difficulty_level,
                        follow_up_questions=item.get("follow_up_questions", []),
                        sample_answer_outline=item.get("sample_answer_outline", ""),
                        key_expressions=item.get("key_expressions", []),
                    )
                )
        except (json.JSONDecodeError, KeyError) as e:
            logger.warning(f"Failed to parse batch response: {e}")
            logger.warning(f"Raw response: {raw_response[:1000]}")

        # Fill remaining with fallback questions if needed
        question_types = list(QuestionType)
        while len(questions) < expected_count:
            q_type = question_types[len(questions) % len(question_types)]
            t_cat = TopicCategory.UNEXPECTED if len(questions) % 3 == 0 else TopicCategory.SURVEY
            questions.append(
                _create_fallback_question(topic, t_cat, q_type, difficulty_level)
            )

        return questions[:expected_count]


# Singleton instance
_generator: QuestionGenerator | None = None


def get_question_generator() -> QuestionGenerator:
    """Get or create singleton QuestionGenerator instance."""
    global _generator
    if _generator is None:
        _generator = QuestionGenerator()
    return _generator


def generate_question(
    topic: str,
    topic_category: TopicCategory,
    question_type: QuestionType,
    difficulty_level: DifficultyLevel,
) -> GeneratedQuestion:
    """Convenience function for single question generation."""
    generator = get_question_generator()
    return generator.generate(topic, topic_category, question_type, difficulty_level)


def generate_questions(
    topic: str,
    difficulty_level: DifficultyLevel,
    count: int = 3,
) -> list[GeneratedQuestion]:
    """Convenience function for batch question generation."""
    generator = get_question_generator()
    return generator.generate_batch(topic, difficulty_level, count)
