package com.cihal.api.user.adapter.out.persistence;

import com.cihal.api.user.domain.model.UserSurvey;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface SurveyJpaRepository extends JpaRepository<UserSurvey, Long> {
    Optional<UserSurvey> findByUserId(Long userId);
}
