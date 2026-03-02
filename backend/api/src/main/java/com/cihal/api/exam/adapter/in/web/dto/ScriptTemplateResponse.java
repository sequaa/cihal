package com.cihal.api.exam.adapter.in.web.dto;

import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;
import com.cihal.api.exam.application.port.in.dto.ScriptTemplateInfo;

public record ScriptTemplateResponse(
        String content,
        TopicCategory topicCategory,
        String topic,
        QuestionType questionType,
        Long sourceAnswerId) {
    public static ScriptTemplateResponse from(ScriptTemplateInfo info) {
        return new ScriptTemplateResponse(
                info.content(),
                info.topicCategory(),
                info.topic(),
                info.questionType(),
                info.sourceAnswerId());
    }
}
