package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum LivingType {
    LIVE_ALONE("개인주택이나 아파트에 홀로 거주"),
    LIVE_ROOMMATE("친구나 룸메이트와 함께 주택이나 아파트에 거주"),
    LIVE_FAMILY("가족(배우자/자녀/기타 가족 일원)과 함께 주택이나 아파트에 거주"),
    LIVE_DORM("학교 기숙사"),
    LIVE_BARRACKS("군대 막사");

    private final String displayName;
}
