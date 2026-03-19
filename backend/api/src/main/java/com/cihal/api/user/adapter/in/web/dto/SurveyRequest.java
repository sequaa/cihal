package com.cihal.api.user.adapter.in.web.dto;

import com.cihal.api.user.application.port.in.dto.SurveyCommand;
import com.cihal.api.user.domain.model.enums.*;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.util.Set;

@Getter
@NoArgsConstructor
public class SurveyRequest {

    @NotNull(message = "Job type is required")
    private JobType jobType;

    @NotNull(message = "Student status is required")
    private Boolean student;

    @NotNull(message = "Living type is required")
    private LivingType livingType;

    @NotEmpty(message = "Leisure activities are required")
    @Size(min = 2, message = "At least 2 leisure activities must be selected")
    private Set<LeisureType> leisureActivities;

    @NotEmpty(message = "Hobbies are required")
    private Set<HobbyType> hobbies;

    @NotEmpty(message = "Sports are required")
    private Set<SportsType> sports;

    @NotEmpty(message = "Travel preferences are required")
    private Set<TravelType> travelPreferences;

    private RecentLectureType recentLectureType;

    public SurveyCommand toCommand() {
        return SurveyCommand.builder()
                .jobType(jobType)
                .student(student != null && student)
                .recentLectureType(recentLectureType)
                .livingType(livingType)
                .leisureActivities(leisureActivities)
                .hobbies(hobbies)
                .sports(sports)
                .travelPreferences(travelPreferences)
                .build();
    }
}
