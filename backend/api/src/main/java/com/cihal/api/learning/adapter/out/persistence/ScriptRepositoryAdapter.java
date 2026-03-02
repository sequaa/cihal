package com.cihal.api.learning.adapter.out.persistence;

import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;
import com.cihal.api.learning.application.port.out.ScriptRepository;
import com.cihal.api.learning.domain.model.Script;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;
import java.util.stream.Collectors;

@Repository
@RequiredArgsConstructor
public class ScriptRepositoryAdapter implements ScriptRepository {

    private final ScriptJpaRepository jpaRepository;

    @Override
    public Script save(Script script) {
        ScriptJpaEntity entity = ScriptJpaEntity.builder()
                .id(script.getId())
                .userId(script.getUserId())
                .title(script.getTitle())
                .content(script.getContent())
                .topicCategory(script.getTopicCategory())
                .topic(script.getTopic())
                .questionType(script.getQuestionType())
                .sourceAnswerId(script.getSourceAnswerId())
                .build();

        ScriptJpaEntity savedEntity = jpaRepository.save(entity);
        return mapToDomain(savedEntity);
    }

    @Override
    public Optional<Script> findById(Long id) {
        return jpaRepository.findById(id).map(this::mapToDomain);
    }

    @Override
    public Optional<Script> findByIdAndUserId(Long id, Long userId) {
        return jpaRepository.findByIdAndUserId(id, userId).map(this::mapToDomain);
    }

    @Override
    public List<Script> findByUserId(Long userId) {
        return jpaRepository.findByUserIdOrderByCreatedAtDesc(userId).stream()
                .map(this::mapToDomain)
                .toList();
    }

    @Override
    public List<Script> findByUserIdAndTopicCategory(Long userId, TopicCategory category) {
        return jpaRepository.findByUserIdAndTopicCategoryOrderByCreatedAtDesc(userId, category).stream()
                .map(this::mapToDomain)
                .toList();
    }

    @Override
    public List<Script> findByUserIdAndTopicCategoryAndTopicAndQuestionType(Long userId, TopicCategory category,
            String topic, QuestionType type) {
        return jpaRepository
                .findByUserIdAndTopicCategoryAndTopicAndQuestionTypeOrderByCreatedAtDesc(userId, category, topic, type)
                .stream()
                .map(this::mapToDomain)
                .toList();
    }

    @Override
    public void deleteById(Long id) {
        jpaRepository.deleteById(id);
    }

    @Override
    public boolean existsByIdAndUserId(Long id, Long userId) {
        return jpaRepository.existsByIdAndUserId(id, userId);
    }

    private Script mapToDomain(ScriptJpaEntity entity) {
        return Script.builder()
                .id(entity.getId())
                .userId(entity.getUserId())
                .title(entity.getTitle())
                .content(entity.getContent())
                .topicCategory(entity.getTopicCategory())
                .topic(entity.getTopic())
                .questionType(entity.getQuestionType())
                .sourceAnswerId(entity.getSourceAnswerId())
                .createdAt(entity.getCreatedAt())
                .updatedAt(entity.getUpdatedAt())
                .build();
    }
}
