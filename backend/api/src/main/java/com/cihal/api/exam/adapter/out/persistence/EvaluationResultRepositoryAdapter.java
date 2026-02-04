package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.application.port.out.EvaluationResultRepository;
import com.cihal.api.exam.domain.model.EvaluationResult;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
@RequiredArgsConstructor
public class EvaluationResultRepositoryAdapter implements EvaluationResultRepository {

    private final EvaluationResultJpaRepository jpaRepository;

    @Override
    public EvaluationResult save(EvaluationResult result) {
        return jpaRepository.save(result);
    }

    @Override
    public Optional<EvaluationResult> findById(Long id) {
        return jpaRepository.findById(id);
    }

    @Override
    public Optional<EvaluationResult> findByAnswerId(Long answerId) {
        return jpaRepository.findByAnswerId(answerId);
    }
}
