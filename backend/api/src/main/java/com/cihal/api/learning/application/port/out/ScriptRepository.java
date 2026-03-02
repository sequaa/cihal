package com.cihal.api.learning.application.port.out;

import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;
import com.cihal.api.learning.domain.model.Script;

import java.util.List;
import java.util.Optional;

public interface ScriptRepository {
    Script save(Script script);

    Optional<Script> findById(Long id);

    Optional<Script> findByIdAndUserId(Long id, Long userId);

    List<Script> findByUserId(Long userId);

    List<Script> findByUserIdAndTopicCategory(Long userId, TopicCategory category);

    List<Script> findByUserIdAndTopicCategoryAndTopicAndQuestionType(Long userId, TopicCategory category, String topic,
            QuestionType type);

    void deleteById(Long id);

    boolean existsByIdAndUserId(Long id, Long userId);
}
