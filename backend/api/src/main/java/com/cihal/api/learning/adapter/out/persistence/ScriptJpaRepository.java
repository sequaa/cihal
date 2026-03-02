package com.cihal.api.learning.adapter.out.persistence;

import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;

public interface ScriptJpaRepository extends JpaRepository<ScriptJpaEntity, Long> {
    List<ScriptJpaEntity> findByUserIdOrderByCreatedAtDesc(Long userId);

    List<ScriptJpaEntity> findByUserIdAndTopicCategoryOrderByCreatedAtDesc(Long userId, TopicCategory category);

    List<ScriptJpaEntity> findByUserIdAndTopicCategoryAndTopicAndQuestionTypeOrderByCreatedAtDesc(
            Long userId, TopicCategory category, String topic, QuestionType type);

    Optional<ScriptJpaEntity> findByIdAndUserId(Long id, Long userId);

    boolean existsByIdAndUserId(Long id, Long userId);
}
