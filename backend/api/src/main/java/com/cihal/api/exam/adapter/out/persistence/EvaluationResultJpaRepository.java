package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.domain.model.EvaluationResult;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.Optional;

public interface EvaluationResultJpaRepository extends JpaRepository<EvaluationResult, Long> {

    @Query("SELECT e FROM EvaluationResult e WHERE e.answer.id = :answerId")
    Optional<EvaluationResult> findByAnswerId(@Param("answerId") Long answerId);
}
