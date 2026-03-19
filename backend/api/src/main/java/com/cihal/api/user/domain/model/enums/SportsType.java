package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum SportsType {
    SPORTS_BASKETBALL("농구"),
    SPORTS_BASEBALL("야구/소프트볼"),
    SPORTS_SOCCER("축구"),
    SPORTS_AMERICAN_FOOTBALL("미식축구"),
    SPORTS_HOCKEY("하키"),
    SPORTS_CRICKET("크리켓"),
    SPORTS_GOLF("골프"),
    SPORTS_VOLLEYBALL("배구"),
    SPORTS_TENNIS("테니스"),
    SPORTS_BADMINTON("배드민턴"),
    SPORTS_PING_PONG("탁구"),
    SPORTS_SWIMMING("수영"),
    SPORTS_CYCLING("자전거"),
    SPORTS_SKIING("스키/스노우보드"),
    SPORTS_ICE_SKATING("아이스 스케이트"),
    SPORTS_JOGGING("조깅"),
    SPORTS_WALKING("걷기"),
    SPORTS_YOGA("요가"),
    SPORTS_HIKING("하이킹/트레킹"),
    SPORTS_FISHING("낚시"),
    SPORTS_GYM("헬스"),
    SPORTS_TAEKWONDO("태권도"),
    SPORTS_CLASS("운동 수업 수강하기"),
    SPORTS_NONE("운동을 전혀 하지 않음");

    private final String displayName;
}
