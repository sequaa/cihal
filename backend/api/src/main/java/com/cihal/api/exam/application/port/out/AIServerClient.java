package com.cihal.api.exam.application.port.out;

import com.cihal.api.exam.domain.model.DifficultyLevel;
import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;

import java.util.List;

public interface AIServerClient {

    GeneratedQuestionDto generateQuestion(String topic, TopicCategory category, DifficultyLevel level,
            QuestionType type);

    List<GeneratedQuestionDto> generateBatch(String topic, DifficultyLevel level, int count);

    record GeneratedQuestionDto(
            String questionText,
            String questionTextKo,
            String topicCategory,
            String topic,
            String questionType,
            String difficultyLevel,
            List<String> followUpQuestions,
            String sampleAnswerOutline,
            List<String> keyExpressions) {
    }
}
