package com.cihal.api.exam.application.port.out;

import com.cihal.api.exam.domain.model.ExamSet;

import java.util.List;
import java.util.Optional;

public interface ExamSetRepository {

    ExamSet save(ExamSet examSet);

    Optional<ExamSet> findById(Long id);

    List<ExamSet> findByUserId(Long userId);

    List<ExamSet> findByUserIdOrderByCreatedAtDesc(Long userId);
}
