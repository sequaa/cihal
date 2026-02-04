package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.application.port.out.ExamSetRepository;
import com.cihal.api.exam.domain.model.ExamSet;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
@RequiredArgsConstructor
public class ExamSetRepositoryAdapter implements ExamSetRepository {

    private final ExamSetJpaRepository jpaRepository;

    @Override
    public ExamSet save(ExamSet examSet) {
        return jpaRepository.save(examSet);
    }

    @Override
    public Optional<ExamSet> findById(Long id) {
        return jpaRepository.findById(id);
    }

    @Override
    public List<ExamSet> findByUserId(Long userId) {
        return jpaRepository.findByUserId(userId);
    }

    @Override
    public List<ExamSet> findByUserIdOrderByCreatedAtDesc(Long userId) {
        return jpaRepository.findByUserIdOrderByCreatedAtDesc(userId);
    }
}
