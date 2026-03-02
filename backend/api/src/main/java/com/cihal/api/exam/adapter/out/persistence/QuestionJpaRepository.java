package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.domain.model.DifficultyLevel;
import com.cihal.api.exam.domain.model.Question;
import com.cihal.api.exam.domain.model.QuestionType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;

public interface QuestionJpaRepository extends JpaRepository<Question, Long> {

        List<Question> findByTopicAndDifficultyLevel(String topic, DifficultyLevel difficultyLevel);

        List<Question> findByTopicAndDifficultyLevelAndQuestionType(
                        String topic, DifficultyLevel difficultyLevel, QuestionType questionType);

        @Query(value = """
                        SELECT * FROM questions
                        WHERE topic = :topic AND difficulty_level = :level
                        ORDER BY RANDOM()
                        LIMIT :limit
                        """, nativeQuery = true)
        List<Question> findRandomByTopicAndLevel(
                        @Param("topic") String topic,
                        @Param("level") String level,
                        @Param("limit") int limit);

        @Query(value = """
                        SELECT * FROM questions
                        WHERE topic_category = :category AND difficulty_level = :level
                        ORDER BY RANDOM()
                        LIMIT :limit
                        """, nativeQuery = true)
        List<Question> findRandomByTopicCategoryAndLevel(
                        @Param("category") String category,
                        @Param("level") String level,
                        @Param("limit") int limit);

        @Query(value = """
                        SELECT * FROM questions
                        WHERE question_type = :type AND difficulty_level = :level
                        ORDER BY RANDOM()
                        LIMIT :limit
                        """, nativeQuery = true)
        List<Question> findRandomByQuestionTypeAndLevel(
                        @Param("type") String type,
                        @Param("level") String level,
                        @Param("limit") int limit);

        @Query(value = """
                        SELECT * FROM questions
                        WHERE topic = :topic AND difficulty_level = :level AND used = false
                        ORDER BY RANDOM()
                        LIMIT :limit
                        """, nativeQuery = true)
        List<Question> findRandomUnusedByTopicAndLevel(
                        @Param("topic") String topic,
                        @Param("level") String level,
                        @Param("limit") int limit);

        int countByTopicAndDifficultyLevel(String topic, DifficultyLevel difficultyLevel);

        int countByDifficultyLevel(DifficultyLevel difficultyLevel);

        @Modifying
        @Query("UPDATE Question q SET q.used = false WHERE q.difficultyLevel = :level")
        void resetUsageByDifficultyLevel(@Param("level") DifficultyLevel level);

        @Query("SELECT DISTINCT q.topic FROM Question q")
        List<String> findDistinctTopics();
}
