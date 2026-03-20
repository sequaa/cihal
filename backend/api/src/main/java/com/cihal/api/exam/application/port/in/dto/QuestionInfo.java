package com.cihal.api.exam.application.port.in.dto;

import com.cihal.api.exam.domain.model.Question;
import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;

import java.util.List;

public record QuestionInfo(
        Long id,
        String questionText,
        String questionTextKo,
        TopicCategory topicCategory,
        String topic,
        QuestionType questionType,
        List<String> followUpQuestions,
        List<String> keyExpressions,
        String sampleAnswerOutline) {
    public static QuestionInfo from(Question question) {
        return new QuestionInfo(
                question.getId(),
                question.getQuestionText(),
                question.getQuestionTextKo(),
                question.getTopicCategory(),
                question.getTopic(),
                question.getQuestionType(),
                question.getFollowUpQuestions(),
                question.getKeyExpressions(),
                question.getSampleAnswerOutline());
    }
}
