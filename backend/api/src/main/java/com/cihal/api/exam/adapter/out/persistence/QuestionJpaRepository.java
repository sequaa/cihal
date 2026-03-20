package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.domain.model.Question;
import com.cihal.api.exam.domain.model.QuestionType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;

public interface QuestionJpaRepository extends JpaRepository<Question, Long> {

        List<Question> findByTopic(String topic);

        List<Question> findByTopicAndQuestionType(String topic, QuestionType questionType);

        @Query(value = """
                        SELECT * FROM questions
                        WHERE topic = :topic
                        ORDER BY RANDOM()
                        LIMIT :limit
                        """, nativeQuery = true)
        List<Question> findRandomByTopic(
                        @Param("topic") String topic,
                        @Param("limit") int limit);

        @Query(value = """
                        SELECT * FROM questions
                        WHERE topic_category = :category
                        ORDER BY RANDOM()
                        LIMIT :limit
                        """, nativeQuery = true)
        List<Question> findRandomByTopicCategory(
                        @Param("category") String category,
                        @Param("limit") int limit);

        @Query(value = """
                        SELECT * FROM questions
                        WHERE question_type = :type
                        ORDER BY RANDOM()
                        LIMIT :limit
                        """, nativeQuery = true)
        List<Question> findRandomByQuestionType(
                        @Param("type") String type,
                        @Param("limit") int limit);

        @Query(value = """
                        SELECT * FROM questions
                        WHERE topic = :topic AND used = false
                        ORDER BY RANDOM()
                        LIMIT :limit
                        """, nativeQuery = true)
        List<Question> findRandomUnusedByTopic(
                        @Param("topic") String topic,
                        @Param("limit") int limit);

        int countByTopic(String topic);

        long count();

        @Modifying
        @Query("UPDATE Question q SET q.used = false")
        void resetAllUsage();

        @Query("SELECT DISTINCT q.topic FROM Question q")
        List<String> findDistinctTopics();
}
