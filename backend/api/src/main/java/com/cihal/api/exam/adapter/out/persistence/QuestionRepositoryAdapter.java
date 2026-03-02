package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.application.port.out.QuestionRepository;
import com.cihal.api.exam.domain.model.DifficultyLevel;
import com.cihal.api.exam.domain.model.Question;
import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Optional;

@Repository
@RequiredArgsConstructor
public class QuestionRepositoryAdapter implements QuestionRepository {

    private final QuestionJpaRepository jpaRepository;

    @Override
    public Question save(Question question) {
        return jpaRepository.save(question);
    }

    @Override
    public List<Question> saveAll(List<Question> questions) {
        return jpaRepository.saveAll(questions);
    }

    @Override
    public Optional<Question> findById(Long id) {
        return jpaRepository.findById(id);
    }

    @Override
    public List<Question> findByTopicAndDifficultyLevel(String topic, DifficultyLevel level) {
        return jpaRepository.findByTopicAndDifficultyLevel(topic, level);
    }

    @Override
    public List<Question> findByTopicAndDifficultyLevelAndQuestionType(
            String topic, DifficultyLevel level, QuestionType type) {
        return jpaRepository.findByTopicAndDifficultyLevelAndQuestionType(topic, level, type);
    }

    @Override
    public List<Question> findRandomByTopicAndLevel(String topic, DifficultyLevel level, int limit) {
        return jpaRepository.findRandomByTopicAndLevel(topic, level.getValue(), limit);
    }

    @Override
    public List<Question> findRandomByTopicCategoryAndLevel(TopicCategory category, DifficultyLevel level, int limit) {
        return jpaRepository.findRandomByTopicCategoryAndLevel(category.name(), level.getValue(), limit);
    }

    @Override
    public List<Question> findRandomByQuestionTypeAndLevel(QuestionType type, DifficultyLevel level, int limit) {
        return jpaRepository.findRandomByQuestionTypeAndLevel(type.getValue(), level.getValue(), limit);
    }

    @Override
    public List<Question> findRandomUnusedByTopicAndLevel(String topic, DifficultyLevel level, int limit) {
        return jpaRepository.findRandomUnusedByTopicAndLevel(topic, level.getValue(), limit);
    }

    @Override
    public int countByTopicAndDifficultyLevel(String topic, DifficultyLevel level) {
        return jpaRepository.countByTopicAndDifficultyLevel(topic, level);
    }

    @Override
    public int countByDifficultyLevel(DifficultyLevel level) {
        return jpaRepository.countByDifficultyLevel(level);
    }

    @Override
    @Transactional
    public void resetUsageByDifficultyLevel(DifficultyLevel level) {
        jpaRepository.resetUsageByDifficultyLevel(level);
    }

    @Override
    public List<String> findDistinctTopics() {
        return jpaRepository.findDistinctTopics();
    }
}
