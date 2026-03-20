package com.cihal.api.exam.application.port.out;

import com.cihal.api.exam.domain.model.Question;
import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;

import java.util.List;
import java.util.Optional;

public interface QuestionRepository {

    Question save(Question question);

    List<Question> saveAll(List<Question> questions);

    Optional<Question> findById(Long id);

    List<Question> findByTopic(String topic);

    List<Question> findByTopicAndQuestionType(String topic, QuestionType type);

    List<Question> findRandomByTopic(String topic, int limit);

    List<Question> findRandomByTopicCategory(TopicCategory category, int limit);

    List<Question> findRandomByQuestionType(QuestionType type, int limit);

    List<Question> findRandomUnusedByTopic(String topic, int limit);

    int countByTopic(String topic);

    long count();

    void resetAllUsage();

    List<String> findDistinctTopics();
}
