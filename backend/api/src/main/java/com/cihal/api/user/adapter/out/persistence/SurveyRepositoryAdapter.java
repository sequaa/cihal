package com.cihal.api.user.adapter.out.persistence;

import com.cihal.api.user.application.port.out.SurveyRepository;
import com.cihal.api.user.domain.model.UserSurvey;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.Optional;

@Repository
@RequiredArgsConstructor
public class SurveyRepositoryAdapter implements SurveyRepository {

    private final SurveyJpaRepository jpaRepository;

    @Override
    public Optional<UserSurvey> findByUserId(Long userId) {
        return jpaRepository.findByUserId(userId);
    }

    @Override
    public UserSurvey save(UserSurvey survey) {
        return jpaRepository.save(survey);
    }
}
