package com.cihal.api.exam.application.port.out;

import com.cihal.api.exam.domain.model.DifficultyLevel;
import com.cihal.api.exam.domain.model.Question;
import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;

import java.util.List;
import java.util.Optional;

public interface QuestionRepository {

    Question save(Question question);

    List<Question> saveAll(List<Question> questions);

    Optional<Question> findById(Long id);

    List<Question> findByTopicAndDifficultyLevel(String topic, DifficultyLevel level);

    List<Question> findByTopicAndDifficultyLevelAndQuestionType(
            String topic, DifficultyLevel level, QuestionType type);

    List<Question> findRandomByTopicAndLevel(String topic, DifficultyLevel level, int limit);

    List<Question> findRandomByTopicCategoryAndLevel(TopicCategory category, DifficultyLevel level, int limit);

    List<Question> findRandomByQuestionTypeAndLevel(QuestionType type, DifficultyLevel level, int limit);

    List<Question> findRandomUnusedByTopicAndLevel(String topic, DifficultyLevel level, int limit);

    int countByTopicAndDifficultyLevel(String topic, DifficultyLevel level);

    int countByDifficultyLevel(DifficultyLevel level);

    void resetUsageByDifficultyLevel(DifficultyLevel level);

    List<String> findDistinctTopics();
}
