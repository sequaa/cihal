package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.application.port.out.QuestionRepository;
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
    public List<Question> findByTopic(String topic) {
        return jpaRepository.findByTopic(topic);
    }

    @Override
    public List<Question> findByTopicAndQuestionType(String topic, QuestionType type) {
        return jpaRepository.findByTopicAndQuestionType(topic, type);
    }

    @Override
    public List<Question> findRandomByTopic(String topic, int limit) {
        return jpaRepository.findRandomByTopic(topic, limit);
    }

    @Override
    public List<Question> findRandomByTopicCategory(TopicCategory category, int limit) {
        return jpaRepository.findRandomByTopicCategory(category.name(), limit);
    }

    @Override
    public List<Question> findRandomByQuestionType(QuestionType type, int limit) {
        return jpaRepository.findRandomByQuestionType(type.getValue(), limit);
    }

    @Override
    public List<Question> findRandomUnusedByTopic(String topic, int limit) {
        return jpaRepository.findRandomUnusedByTopic(topic, limit);
    }

    @Override
    public int countByTopic(String topic) {
        return jpaRepository.countByTopic(topic);
    }

    @Override
    public long count() {
        return jpaRepository.count();
    }

    @Override
    @Transactional
    public void resetAllUsage() {
        jpaRepository.resetAllUsage();
    }

    @Override
    public List<String> findDistinctTopics() {
        return jpaRepository.findDistinctTopics();
    }
}
