package com.cihal.api.exam.application.port.out;

import com.cihal.api.exam.domain.model.EvaluationResult;

import java.util.Optional;

public interface EvaluationResultRepository {

    EvaluationResult save(EvaluationResult result);

    Optional<EvaluationResult> findById(Long id);

    Optional<EvaluationResult> findByAnswerId(Long answerId);
}
