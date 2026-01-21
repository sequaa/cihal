package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum TravelType {
    TRAVEL_DOMESTIC_VACATION("Domestic Vacation"),
    TRAVEL_OVERSEAS_TRIP("Overseas Trip"),
    TRAVEL_BUSINESS_TRIP("Business Trip"),
    TRAVEL_CAMPING("Camping");

    private final String description;
}
