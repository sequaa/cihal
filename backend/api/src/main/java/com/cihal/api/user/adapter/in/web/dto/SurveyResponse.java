package com.cihal.api.user.adapter.in.web.dto;

import com.cihal.api.user.application.port.in.dto.SurveyInfo;
import com.cihal.api.user.domain.model.enums.*;
import lombok.Builder;
import lombok.Getter;

import java.time.LocalDateTime;
import java.util.Set;

@Getter
@Builder
public class SurveyResponse {
    private final Long id;
    private final JobType jobType;
    private final boolean student;
    private final LivingType livingType;
    private final Set<LeisureType> leisureActivities;
    private final Set<HobbyType> hobbies;
    private final Set<SportsType> sports;
    private final Set<TravelType> travelPreferences;
    private final int totalItemCount;
    private final LocalDateTime createdAt;
    private final LocalDateTime updatedAt;

    public static SurveyResponse from(SurveyInfo surveyInfo) {
        int totalCount = 3; // jobType, student, livingType
        totalCount += surveyInfo.getLeisureActivities().size();
        totalCount += surveyInfo.getHobbies().size();
        totalCount += surveyInfo.getSports().size();
        totalCount += surveyInfo.getTravelPreferences().size();

        return SurveyResponse.builder()
                .id(surveyInfo.getId())
                .jobType(surveyInfo.getJobType())
                .student(surveyInfo.isStudent())
                .livingType(surveyInfo.getLivingType())
                .leisureActivities(surveyInfo.getLeisureActivities())
                .hobbies(surveyInfo.getHobbies())
                .sports(surveyInfo.getSports())
                .travelPreferences(surveyInfo.getTravelPreferences())
                .totalItemCount(totalCount)
                .createdAt(surveyInfo.getCreatedAt())
                .updatedAt(surveyInfo.getUpdatedAt())
                .build();
    }
}
