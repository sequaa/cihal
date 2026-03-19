package com.cihal.api.user.application.port.in.dto;

import com.cihal.api.user.domain.model.User;
import com.cihal.api.user.domain.model.UserSurvey;
import com.cihal.api.user.domain.model.enums.*;
import lombok.Builder;
import lombok.Getter;

import java.util.Set;

@Getter
@Builder
public class SurveyCommand {
    private final JobType jobType;
    private final boolean student;
    private final RecentLectureType recentLectureType;
    private final LivingType livingType;
    private final Set<LeisureType> leisureActivities;
    private final Set<HobbyType> hobbies;
    private final Set<SportsType> sports;
    private final Set<TravelType> travelPreferences;

    public UserSurvey toEntity(User user) {
        return UserSurvey.builder()
                .user(user)
                .jobType(jobType)
                .student(student)
                .recentLectureType(recentLectureType)
                .livingType(livingType)
                .leisureActivities(leisureActivities)
                .hobbies(hobbies)
                .sports(sports)
                .travelPreferences(travelPreferences)
                .build();
    }
}
