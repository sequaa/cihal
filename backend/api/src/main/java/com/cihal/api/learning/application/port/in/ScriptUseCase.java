package com.cihal.api.learning.application.port.in;

import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;
import com.cihal.api.learning.application.port.in.dto.ScriptInfo;

import java.util.List;

public interface ScriptUseCase {

    ScriptInfo createScript(CreateScriptCommand command);

    ScriptInfo updateScript(Long scriptId, Long userId, UpdateScriptCommand command);

    ScriptInfo getScript(Long scriptId, Long userId);

    List<ScriptInfo> getScriptsByUser(Long userId);

    List<ScriptInfo> getScriptsByFilter(Long userId, TopicCategory category, String topic, QuestionType type);

    void deleteScript(Long scriptId, Long userId);

    record CreateScriptCommand(
            Long userId,
            String title,
            String content,
            TopicCategory topicCategory,
            String topic,
            QuestionType questionType,
            Long sourceAnswerId) {
    }

    record UpdateScriptCommand(
            String title,
            String content) {
    }
}
