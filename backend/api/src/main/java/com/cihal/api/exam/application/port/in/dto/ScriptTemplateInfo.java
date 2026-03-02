package com.cihal.api.exam.application.port.in.dto;

import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;

public record ScriptTemplateInfo(
        String content,
        TopicCategory topicCategory,
        String topic,
        QuestionType questionType,
        Long sourceAnswerId) {
}
