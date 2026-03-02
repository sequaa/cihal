package com.cihal.api.learning.application.service;

import com.cihal.api.common.exception.BusinessException;
import com.cihal.api.common.exception.ErrorCode;
import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;
import com.cihal.api.learning.application.port.in.ScriptUseCase;
import com.cihal.api.learning.application.port.in.dto.ScriptInfo;
import com.cihal.api.learning.application.port.out.ScriptRepository;
import com.cihal.api.learning.domain.model.Script;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class ScriptService implements ScriptUseCase {

    private final ScriptRepository scriptRepository;

    @Override
    @Transactional
    public ScriptInfo createScript(CreateScriptCommand command) {
        Script newScript = Script.builder()
                .userId(command.userId())
                .title(command.title())
                .content(command.content())
                .topicCategory(command.topicCategory())
                .topic(command.topic())
                .questionType(command.questionType())
                .sourceAnswerId(command.sourceAnswerId())
                .build();

        Script savedScript = scriptRepository.save(newScript);
        return ScriptInfo.from(savedScript);
    }

    @Override
    @Transactional
    public ScriptInfo updateScript(Long scriptId, Long userId, UpdateScriptCommand command) {
        Script script = scriptRepository.findByIdAndUserId(scriptId, userId)
                .orElseThrow(() -> new BusinessException(ErrorCode.SCRIPT_NOT_FOUND));

        Script updatedScript = Script.builder()
                .id(script.getId())
                .userId(script.getUserId())
                .title(command.title() != null ? command.title() : script.getTitle())
                .content(command.content() != null ? command.content() : script.getContent())
                .topicCategory(script.getTopicCategory())
                .topic(script.getTopic())
                .questionType(script.getQuestionType())
                .sourceAnswerId(script.getSourceAnswerId())
                .createdAt(script.getCreatedAt())
                .build();

        return ScriptInfo.from(scriptRepository.save(updatedScript));
    }

    @Override
    public ScriptInfo getScript(Long scriptId, Long userId) {
        Script script = scriptRepository.findByIdAndUserId(scriptId, userId)
                .orElseThrow(() -> new BusinessException(ErrorCode.SCRIPT_NOT_FOUND));
        return ScriptInfo.from(script);
    }

    @Override
    public List<ScriptInfo> getScriptsByUser(Long userId) {
        return scriptRepository.findByUserId(userId).stream()
                .map(ScriptInfo::from)
                .toList();
    }

    @Override
    public List<ScriptInfo> getScriptsByFilter(Long userId, TopicCategory category, String topic, QuestionType type) {
        if (topic != null && type != null) {
            return scriptRepository.findByUserIdAndTopicCategoryAndTopicAndQuestionType(userId, category, topic, type)
                    .stream()
                    .map(ScriptInfo::from)
                    .toList();
        }
        return scriptRepository.findByUserIdAndTopicCategory(userId, category).stream()
                .map(ScriptInfo::from)
                .toList();
    }

    @Override
    @Transactional
    public void deleteScript(Long scriptId, Long userId) {
        if (!scriptRepository.existsByIdAndUserId(scriptId, userId)) {
            throw new BusinessException(ErrorCode.SCRIPT_NOT_FOUND);
        }
        scriptRepository.deleteById(scriptId);
    }
}
