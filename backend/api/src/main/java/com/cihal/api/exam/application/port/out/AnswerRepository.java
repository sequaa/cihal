package com.cihal.api.exam.application.port.out;

import com.cihal.api.exam.domain.model.Answer;
import com.cihal.api.exam.domain.model.AnswerStatus;

import java.util.List;
import java.util.Optional;

public interface AnswerRepository {

    Answer save(Answer answer);

    Optional<Answer> findById(Long id);

    List<Answer> findByExamSetId(Long examSetId);

    List<Answer> findByUserId(Long userId);

    Optional<Answer> findByExamSetIdAndQuestionId(Long examSetId, Long questionId);

    boolean existsByExamSetIdAndQuestionId(Long examSetId, Long questionId);

    List<Answer> findByStatus(AnswerStatus status);
}
