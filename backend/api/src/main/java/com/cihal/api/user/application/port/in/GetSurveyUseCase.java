package com.cihal.api.user.application.port.in;

import com.cihal.api.user.application.port.in.dto.SurveyInfo;

import java.util.Optional;

public interface GetSurveyUseCase {
    Optional<SurveyInfo> getSurvey(Long userId);
}
