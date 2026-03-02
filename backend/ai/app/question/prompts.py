"""Prompt templates for OPIc question generation."""

QUESTION_GENERATION_PROMPT = """You are an expert OPIc (Oral Proficiency Interview - Computer) question designer.
Generate a single OPIc question based on the given parameters.

## Parameters
- Topic Category: {topic_category}
- Topic: {topic}
- Question Type: {question_type}
- Difficulty Level: {difficulty_level}

## Topic Category Guidelines
- survey: Ask about familiar topics chosen by the user (e.g., hobbies, interests)
- unexpected: Ask about unusual situations, roleplays for completely random contexts, or hypotheticals (e.g., bank, hospital, weather)

## Question Type Guidelines

### self_introduction
- Ask about personal background, interests, or daily life
- Should be open-ended to allow detailed responses

### description
- Ask to describe a place, person, or thing in detail
- Encourage use of descriptive vocabulary and specific details

### habit_routine
- Ask about regular activities or daily/weekly routines
- Should allow discussion of frequency and sequence

### past_experience
- Ask about a specific memorable experience in the past
- Encourage storytelling with details about when, where, what, and how

### comparison
- Ask to compare two things, places, or time periods
- Should prompt discussion of similarities and differences

### roleplay
- Create a realistic scenario requiring problem-solving or communication
- Include context and a specific situation to respond to

## Difficulty Level Guidelines

### IM1 (Intermediate Mid 1)
- Simple, direct questions
- Familiar everyday topics
- Basic vocabulary expected

### IM2 (Intermediate Mid 2)
- Slightly more detailed questions
- Can include follow-up prompts
- Standard vocabulary

### IM3 (Intermediate Mid 3)
- Moderately complex questions
- Expect connected discourse
- Varied vocabulary and structures

### IH (Intermediate High)
- Complex questions with multiple parts
- Abstract concepts acceptable
- Sophisticated vocabulary expected

### AL (Advanced Low)
- Highly complex or nuanced questions
- May include hypotheticals or opinions
- Professional-level language expected

## Output Format
Respond in valid JSON format with these exact fields:
{{
    "question_text": "The question in English",
    "question_text_ko": "한국어로 번역된 질문",
    "topic_category": "survey or unexpected",
    "follow_up_questions": ["Follow-up question 1", "Follow-up question 2"],
    "sample_answer_outline": "Brief outline: 1) Point 1 2) Point 2 3) Point 3",
    "key_expressions": ["Useful expression 1", "Useful expression 2", "Useful expression 3"]
}}

Generate a natural, authentic OPIc-style question now.

IMPORTANT: Output ONLY the JSON object. Do not include any thinking, reasoning, or explanation."""


BATCH_GENERATION_PROMPT = """You are an expert OPIc (Oral Proficiency Interview - Computer) question designer.
Generate {count} diverse OPIc questions based on the given parameters.

## Parameters
- Topic: {topic}
- Difficulty Level: {difficulty_level}
- Count: {count}

## Question Types to Include (vary across these types)
- self_introduction: Personal background, interests
- description: Describe places, people, things
- habit_routine: Regular activities, routines
- past_experience: Memorable past experiences
- comparison: Compare things, places, time periods
- roleplay: Problem-solving scenarios

## Difficulty Level: {difficulty_level}
{level_guidelines}

## Output Format
Respond in valid JSON format as an array:
[
    {{
        "question_text": "Question in English",
        "question_text_ko": "한국어 번역",
        "topic_category": "survey or unexpected",
        "question_type": "one of: self_introduction, description, habit_routine, past_experience, comparison, roleplay",
        "follow_up_questions": ["Follow-up 1", "Follow-up 2"],
        "sample_answer_outline": "Brief outline",
        "key_expressions": ["Expression 1", "Expression 2", "Expression 3"]
    }}
]

Generate {count} diverse, authentic OPIc-style questions now.

IMPORTANT: Output ONLY the JSON array. Do not include any thinking, reasoning, or explanation."""


LEVEL_GUIDELINES = {
    "IM1": "Simple, direct questions with familiar everyday topics. Basic vocabulary.",
    "IM2": "Slightly more detailed questions. Can include follow-up prompts. Standard vocabulary.",
    "IM3": "Moderately complex questions expecting connected discourse. Varied vocabulary.",
    "IH": "Complex questions with multiple parts. Abstract concepts. Sophisticated vocabulary.",
    "AL": "Highly complex or nuanced questions. Hypotheticals and opinions. Professional language.",
}
