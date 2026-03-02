package com.cihal.api.learning.application.port.in.dto;

import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;
import com.cihal.api.learning.domain.model.Script;

import java.time.LocalDateTime;

public record ScriptInfo(
        Long id,
        Long userId,
        String title,
        String content,
        TopicCategory topicCategory,
        String topic,
        QuestionType questionType,
        Long sourceAnswerId,
        LocalDateTime createdAt,
        LocalDateTime updatedAt) {
    public static ScriptInfo from(Script script) {
        return new ScriptInfo(
                script.getId(),
                script.getUserId(),
                script.getTitle(),
                script.getContent(),
                script.getTopicCategory(),
                script.getTopic(),
                script.getQuestionType(),
                script.getSourceAnswerId(),
                script.getCreatedAt(),
                script.getUpdatedAt());
    }
}
