package com.cihal.api.exam.adapter.in.web.dto;

import com.cihal.api.exam.application.port.in.dto.QuestionInfo;
import com.cihal.api.exam.domain.model.DifficultyLevel;
import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;

import java.util.List;

public record QuestionResponse(
        Long id,
        String questionText,
        String questionTextKo,
        TopicCategory topicCategory,
        String topic,
        QuestionType questionType,
        DifficultyLevel difficultyLevel,
        List<String> followUpQuestions,
        List<String> keyExpressions,
        String sampleAnswerOutline) {
    public static QuestionResponse from(QuestionInfo info) {
        return new QuestionResponse(
                info.id(),
                info.questionText(),
                info.questionTextKo(),
                info.topicCategory(),
                info.topic(),
                info.questionType(), info.difficultyLevel(),
                info.followUpQuestions(),
                info.keyExpressions(),
                info.sampleAnswerOutline());
    }
}
