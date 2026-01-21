package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum LivingType {
    LIVE_ALONE("Live Alone"),
    LIVE_ROOMMATE("Live with Roommate"),
    LIVE_FAMILY("Live with Family"),
    LIVE_DORM("Live in Dormitory"),
    LIVE_BARRACKS("Live in Barracks");

    private final String description;
}
