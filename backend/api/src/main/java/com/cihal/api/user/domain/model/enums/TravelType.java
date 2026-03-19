package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum TravelType {
    TRAVEL_DOMESTIC_BUSINESS("국내출장"),
    TRAVEL_OVERSEAS_BUSINESS("해외출장"),
    TRAVEL_STAYCATION("집에서 보내는 휴가"),
    TRAVEL_DOMESTIC_TRIP("국내 여행"),
    TRAVEL_OVERSEAS_TRIP("해외 여행");

    private final String displayName;
}
