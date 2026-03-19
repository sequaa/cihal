package com.cihal.api.user.application.port.in.dto;

import com.cihal.api.user.domain.model.UserSurvey;
import com.cihal.api.user.domain.model.enums.*;
import lombok.Builder;
import lombok.Getter;

import java.time.LocalDateTime;
import java.util.Set;

@Getter
@Builder
public class SurveyInfo {
    private final Long id;
    private final Long userId;
    private final JobType jobType;
    private final boolean student;
    private final RecentLectureType recentLectureType;
    private final LivingType livingType;
    private final Set<LeisureType> leisureActivities;
    private final Set<HobbyType> hobbies;
    private final Set<SportsType> sports;
    private final Set<TravelType> travelPreferences;
    private final LocalDateTime createdAt;
    private final LocalDateTime updatedAt;

    public static SurveyInfo from(UserSurvey survey) {
        return SurveyInfo.builder()
                .id(survey.getId())
                .userId(survey.getUser().getId())
                .jobType(survey.getJobType())
                .student(survey.isStudent())
                .recentLectureType(survey.getRecentLectureType())
                .livingType(survey.getLivingType())
                .leisureActivities(survey.getLeisureActivities())
                .hobbies(survey.getHobbies())
                .sports(survey.getSports())
                .travelPreferences(survey.getTravelPreferences())
                .createdAt(survey.getCreatedAt())
                .updatedAt(survey.getUpdatedAt())
                .build();
    }
}
