"""Prompt templates for OPIc question generation and extraction."""

BATCH_EXTRACTION_PROMPT = """You are an expert OPIc (Oral Proficiency Interview - Computer) examiner and linguist analyzing a mock exam transcript.
Read the following mock exam transcript (which has been pre-processed to reduce noise) and extract EVERY single OPIc question the examiner asks.

<transcript>
{video_transcript}
</transcript>

## Extraction Guidelines
1. IDENTIFY: The transcript may still contain residual STT noise (e.g., "water", "Thank you", "I can see it") or student's practice answers. 
   **CRITICAL: IGNORE ALL NOISE and student responses.** ONLY extract the formal, direct questions posed by the examiner (Eva).
2. RATIONALE: Briefly explain in ONE SENTENCE why you identified this segment as a valid question.
3. CATEGORIZE: 
   - Topic: Infer the standard OPIc topic (e.g., Housing, Music, Travel, Recycling).
   - Question Type: Map to one of [self_introduction, description, habit_routine, past_experience, comparison, roleplay, advanced].
     * 'advanced' is for societal trends or complex abstract issues usually found in questions #14-15.

## Few-Shot Example (Noise Resilience)
Input: "water. Thank you. pick two different kinds of music or composers. Compare them in detail. music. music. Thank you."
Output: [
  {{
    "rationale": "Direct comparison question about music found between noise tokens.",
    "question_text": "Pick two different kinds of music or composers. Compare them in detail.",
    "question_text_ko": "두 가지 다른 종류의 음악이나 작곡가를 선택하세요. 그것들을 상세히 비교해 보세요.",
    "topic": "Music",
    "question_type": "comparison"
  }}
]

## Output Format
Respond ONLY with a valid JSON array matching the schema. NEVER include thinking tags or extra text.
"""

BATCH_GENERATION_PROMPT_CRAG = """You are an expert OPIc (Oral Proficiency Interview - Computer) question designer.
Generate {count} diverse, entirely NEW OPIc questions based on the given parameters.

## Parameters
- Topic: {topic}
- Question Type: {question_type}
- Count: {count}

## Question Type Guidelines
- self_introduction: Background, interests
- description: Describe a place, person, or thing in detail
- habit_routine: Regular activities, frequency, and sequence
- past_experience: Specific memorable experience (when, where, what, how)
- comparison: Compare two things, places, or time periods (similarities/differences)
- roleplay: Realistic scenarios requiring problem-solving or calling someone
- advanced: Societal issues, trends, or complex abstract concepts

## Reference Context (OPIc Phrasing)
Mimic the tone and complexity from these actual test transcripts:
<mock_exam_transcripts>
{context}
</mock_exam_transcripts>

## Negative Constraints
**CRITICAL: DO NOT** generate questions similar to these existing ones:
<existing_questions>
{existing_questions_text}
</existing_questions>

## Output Format
Respond ONLY with a valid JSON array. Be creative and ensure variety!
"""

