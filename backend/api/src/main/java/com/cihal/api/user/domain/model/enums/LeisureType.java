package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum LeisureType {
    LEISURE_MOVIE("Watching Movies"),
    LEISURE_CLUB("Going to Clubs/Bars"),
    LEISURE_CONCERT("Attending Concerts/Performances"),
    LEISURE_PARK("Going to Parks"),
    LEISURE_BEACH("Going to the Beach"),
    LEISURE_CAFE("Going to Coffee Shops"),
    LEISURE_SHOPPING("Shopping"),
    LEISURE_SPORTS_WATCHING("Watching Sports"),
    LEISURE_OUTDOOR("Outdoor Activities");

    private final String description;
}
