package com.cihal.api.user.application.port.out;

import com.cihal.api.user.domain.model.UserSurvey;

import java.util.Optional;

public interface SurveyRepository {
    Optional<UserSurvey> findByUserId(Long userId);
    UserSurvey save(UserSurvey survey);
}
