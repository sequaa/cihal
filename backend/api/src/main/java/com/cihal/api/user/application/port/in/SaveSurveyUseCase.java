package com.cihal.api.user.application.port.in;

import com.cihal.api.user.application.port.in.dto.SurveyCommand;
import com.cihal.api.user.application.port.in.dto.SurveyInfo;

public interface SaveSurveyUseCase {
    SurveyInfo saveSurvey(Long userId, SurveyCommand command);
}
