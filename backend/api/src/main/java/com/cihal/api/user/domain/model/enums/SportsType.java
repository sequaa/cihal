package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum SportsType {
    SPORTS_JOGGING("Jogging/Running"),
    SPORTS_HIKING("Hiking/Walking"),
    SPORTS_SWIMMING("Swimming"),
    SPORTS_CYCLING("Cycling"),
    SPORTS_GYM("Going to Gym"),
    SPORTS_YOGA("Yoga/Pilates"),
    SPORTS_TEAM("Team Sports (Soccer, Basketball, etc.)");

    private final String description;
}
