package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.domain.model.Answer;
import com.cihal.api.exam.domain.model.AnswerStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;
import java.util.Optional;

public interface AnswerJpaRepository extends JpaRepository<Answer, Long> {

    @Query("SELECT a FROM Answer a WHERE a.examSet.id = :examSetId ORDER BY a.submittedAt")
    List<Answer> findByExamSetId(@Param("examSetId") Long examSetId);

    List<Answer> findByUserId(Long userId);

    @Query("SELECT a FROM Answer a WHERE a.examSet.id = :examSetId AND a.question.id = :questionId")
    Optional<Answer> findByExamSetIdAndQuestionId(
            @Param("examSetId") Long examSetId,
            @Param("questionId") Long questionId
    );

    @Query("SELECT CASE WHEN COUNT(a) > 0 THEN true ELSE false END FROM Answer a WHERE a.examSet.id = :examSetId AND a.question.id = :questionId")
    boolean existsByExamSetIdAndQuestionId(
            @Param("examSetId") Long examSetId,
            @Param("questionId") Long questionId
    );

    List<Answer> findByStatus(AnswerStatus status);
}
