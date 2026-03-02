package com.cihal.api.learning.adapter.in.web.dto;

import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;

public record ScriptRequest(
        String title,
        String content,
        TopicCategory topicCategory,
        String topic,
        QuestionType questionType,
        Long sourceAnswerId) {
}
