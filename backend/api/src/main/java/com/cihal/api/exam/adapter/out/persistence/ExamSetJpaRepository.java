package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.domain.model.ExamSet;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;

public interface ExamSetJpaRepository extends JpaRepository<ExamSet, Long> {

    List<ExamSet> findByUserId(Long userId);

    List<ExamSet> findByUserIdOrderByCreatedAtDesc(Long userId);
}
