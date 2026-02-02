"""LLM-based feedback generation with rubric injection."""

import logging
from dataclasses import dataclass

from app.evaluation.scorer import GradeResult, NormalizedScores
from app.orchestrator import get_model_manager

logger = logging.getLogger(__name__)

# Feedback prompt with rubric injection
FEEDBACK_PROMPT_TEMPLATE = """You are an expert OPIc (Oral Proficiency Interview - Computer) tutor providing feedback on a student's speaking practice.

## Scoring Results
- Pronunciation Score: {pronunciation}/100
- Fluency Score: {fluency}/100
- Intonation Score: {intonation}/100
- Predicted Grade: {grade}
- Grade Description: {grade_description}

## Student's Response
Question: {question}
Target Level: {target_level}

Transcript:
{transcript}

## Reference Materials (from learning resources)
{rag_context}

## Rubric Guidelines
- AL (Advanced Low): Near-native fluency, minimal errors, varied vocabulary
- IH (Intermediate High): Confident with complex topics, minor hesitations
- IM3 (Intermediate Mid 3): Good flow with occasional pauses, clear ideas
- IM2 (Intermediate Mid 2): Adequate communication, some grammatical errors
- IM1 (Intermediate Mid 1): Basic communication, frequent pauses

## Task
Based on the scoring results and student's response, provide constructive feedback in the following format:

1. **Overall Assessment** (2-3 sentences explaining the grade)
2. **Strengths** (What the student did well)
3. **Areas for Improvement** (Specific, actionable suggestions)
4. **Example Phrases** (2-3 phrases the student can practice)

Keep the feedback encouraging but specific. Focus on actionable improvements.
Answer in the same language as the question (Korean if Korean, English if English).

## Feedback:"""

# Few-shot examples for consistent feedback style
FEW_SHOT_EXAMPLES = [
    {
        "grade": "IM2",
        "feedback": """1. **Overall Assessment**
You're at the IM2 level, showing adequate communication skills with room for improvement. Your ideas are clear but delivery could be more natural.

2. **Strengths**
- Good vocabulary for the topic
- Completed the response with relevant content
- Attempted complex sentences

3. **Areas for Improvement**
- Reduce long pauses between sentences - try connecting ideas with transitional phrases
- Practice the pronunciation of words ending in '-tion' (like "education", "vacation")
- Work on varying your pitch to sound more natural

4. **Example Phrases**
- "Speaking of hobbies, I also enjoy..."
- "What I love most about it is..."
- "I've been doing this for about three years now."
""",
    },
]


@dataclass
class FeedbackResult:
    """Result from feedback generation."""

    feedback: str
    grade: str
    scores: dict
    sources: list[dict]  # RAG sources used

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "feedback": self.feedback,
            "grade": self.grade,
            "scores": self.scores,
            "sources": self.sources,
        }


class FeedbackGenerator:
    """
    Generates personalized feedback using LLM with rubric injection.

    Key principles:
    1. LLM explains scores, doesn't determine them
    2. Rubric is injected into prompt for consistency
    3. RAG context provides relevant examples
    """

    def __init__(
        self,
        max_tokens: int = 1024,
        temperature: float = 0.7,
    ):
        """
        Initialize feedback generator.

        Args:
            max_tokens: Maximum tokens for LLM response
            temperature: Sampling temperature (higher = more creative)
        """
        self.max_tokens = max_tokens
        self.temperature = temperature

    def generate(
        self,
        grade_result: GradeResult,
        transcript: str,
        question: str,
        target_level: str = "IH",
        rag_context: str = "",
    ) -> FeedbackResult:
        """
        Generate feedback based on evaluation results.

        Args:
            grade_result: GradeResult from scorer
            transcript: Student's transcribed response
            question: The OPIc question asked
            target_level: Target OPIc level (default: IH)
            rag_context: Context from RAG retrieval

        Returns:
            FeedbackResult with generated feedback
        """
        manager = get_model_manager()

        # Build prompt
        prompt = FEEDBACK_PROMPT_TEMPLATE.format(
            pronunciation=grade_result.scores.pronunciation,
            fluency=grade_result.scores.fluency,
            intonation=grade_result.scores.intonation,
            grade=grade_result.grade,
            grade_description=grade_result.description,
            question=question,
            target_level=target_level,
            transcript=transcript[:2000],  # Limit transcript length
            rag_context=rag_context[:1500] if rag_context else "No reference materials available.",
        )

        # Generate feedback
        logger.info(f"Generating feedback for grade {grade_result.grade}")

        raw_feedback = manager.generate(
            prompt=prompt,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )

        # Clean up response
        feedback = self._clean_feedback(raw_feedback)

        return FeedbackResult(
            feedback=feedback,
            grade=grade_result.grade,
            scores=grade_result.scores.to_dict(),
            sources=[],  # Will be populated by caller with RAG sources
        )

    def _clean_feedback(self, raw_feedback: str) -> str:
        """
        Clean up LLM response.

        Removes thinking tags, excessive whitespace, etc.
        """
        import re

        # Remove <think>...</think> tags
        cleaned = re.sub(r"<think>.*?</think>", "", raw_feedback, flags=re.DOTALL)

        # Remove leading/trailing whitespace
        cleaned = cleaned.strip()

        # Ensure feedback starts with expected format
        if not cleaned.startswith("1.") and "**Overall" not in cleaned[:50]:
            # Try to find the start of actual feedback
            patterns = [
                r"(1\.\s*\*\*)",
                r"(\*\*Overall)",
                r"(Overall Assessment)",
            ]
            for pattern in patterns:
                match = re.search(pattern, cleaned)
                if match:
                    cleaned = cleaned[match.start():]
                    break

        return cleaned

    def generate_quick_feedback(
        self,
        scores: NormalizedScores,
        grade: str,
    ) -> str:
        """
        Generate quick feedback without LLM (template-based).

        Useful for real-time feedback during practice.

        Args:
            scores: Normalized scores
            grade: Predicted grade

        Returns:
            Quick feedback string
        """
        feedback_parts = []

        # Grade summary
        feedback_parts.append(f"Your predicted level: **{grade}**")
        feedback_parts.append("")

        # Score summary
        feedback_parts.append("**Scores:**")
        feedback_parts.append(f"- Pronunciation: {scores.pronunciation:.0f}/100")
        feedback_parts.append(f"- Fluency: {scores.fluency:.0f}/100")
        feedback_parts.append(f"- Intonation: {scores.intonation:.0f}/100")
        feedback_parts.append("")

        # Quick tips based on lowest score
        min_score = min(scores.pronunciation, scores.fluency, scores.intonation)

        if scores.pronunciation == min_score:
            feedback_parts.append("**Focus on:** Pronunciation clarity")
            feedback_parts.append("- Practice difficult words slowly")
            feedback_parts.append("- Record yourself and compare")
        elif scores.fluency == min_score:
            feedback_parts.append("**Focus on:** Speaking fluency")
            feedback_parts.append("- Reduce pauses and filler words")
            feedback_parts.append("- Practice speaking in longer chunks")
        else:
            feedback_parts.append("**Focus on:** Intonation")
            feedback_parts.append("- Vary your pitch more")
            feedback_parts.append("- Practice sentence stress patterns")

        return "\n".join(feedback_parts)


# Module-level instance
_generator: FeedbackGenerator | None = None


def get_feedback_generator() -> FeedbackGenerator:
    """Get or create singleton FeedbackGenerator instance."""
    global _generator
    if _generator is None:
        _generator = FeedbackGenerator()
    return _generator


def generate_feedback(
    grade_result: GradeResult,
    transcript: str,
    question: str,
    target_level: str = "IH",
    rag_context: str = "",
) -> FeedbackResult:
    """Convenience function for feedback generation."""
    generator = get_feedback_generator()
    return generator.generate(
        grade_result, transcript, question, target_level, rag_context
    )
