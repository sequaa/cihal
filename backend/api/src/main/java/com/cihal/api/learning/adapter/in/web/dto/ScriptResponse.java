package com.cihal.api.learning.adapter.in.web.dto;

import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;
import com.cihal.api.learning.application.port.in.dto.ScriptInfo;

import java.time.LocalDateTime;

public record ScriptResponse(
        Long id,
        String title,
        String content,
        TopicCategory topicCategory,
        String topic,
        QuestionType questionType,
        Long sourceAnswerId,
        LocalDateTime createdAt,
        LocalDateTime updatedAt) {
    public static ScriptResponse from(ScriptInfo info) {
        return new ScriptResponse(
                info.id(),
                info.title(),
                info.content(),
                info.topicCategory(),
                info.topic(),
                info.questionType(),
                info.sourceAnswerId(),
                info.createdAt(),
                info.updatedAt());
    }
}
