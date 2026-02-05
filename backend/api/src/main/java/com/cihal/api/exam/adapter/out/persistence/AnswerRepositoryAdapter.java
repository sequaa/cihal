package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.application.port.out.AnswerRepository;
import com.cihal.api.exam.domain.model.Answer;
import com.cihal.api.exam.domain.model.AnswerStatus;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
@RequiredArgsConstructor
public class AnswerRepositoryAdapter implements AnswerRepository {

    private final AnswerJpaRepository jpaRepository;

    @Override
    public Answer save(Answer answer) {
        return jpaRepository.save(answer);
    }

    @Override
    public Optional<Answer> findById(Long id) {
        return jpaRepository.findById(id);
    }

    @Override
    public List<Answer> findByExamSetId(Long examSetId) {
        return jpaRepository.findByExamSetId(examSetId);
    }

    @Override
    public List<Answer> findByUserId(Long userId) {
        return jpaRepository.findByUserId(userId);
    }

    @Override
    public Optional<Answer> findByExamSetIdAndQuestionId(Long examSetId, Long questionId) {
        return jpaRepository.findByExamSetIdAndQuestionId(examSetId, questionId);
    }

    @Override
    public boolean existsByExamSetIdAndQuestionId(Long examSetId, Long questionId) {
        return jpaRepository.existsByExamSetIdAndQuestionId(examSetId, questionId);
    }

    @Override
    public List<Answer> findByStatus(AnswerStatus status) {
        return jpaRepository.findByStatus(status);
    }
}
