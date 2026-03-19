package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum LeisureType {
    LEISURE_MOVIE("영화보기"),
    LEISURE_CLUB("클럽/나이트클럽 가기"),
    LEISURE_MUSEUM("박물관가기"),
    LEISURE_PARK("공원 가기"),
    LEISURE_SPORTS_WATCHING("스포츠 관람"),
    LEISURE_HOME_IMPROVEMENT("주거 개선"),
    LEISURE_COOKING_SHOW("요리 관련 프로그램 시청"),
    LEISURE_GAMING("게임하기"),
    LEISURE_PERFORMANCE("공연 보기"),
    LEISURE_SNS("SNS에 글 올리기"),
    LEISURE_CAMPING("캠핑 하기"),
    LEISURE_JOB_SEARCH("구직활동하기"),
    LEISURE_BAR("술집/바에 가기"),
    LEISURE_BILLIARDS("당구 치기"),
    LEISURE_TEXTING("친구들과 문자 대화"),
    LEISURE_REALITY_SHOW("리얼리티 쇼 시청"),
    LEISURE_SHOPPING("쇼핑하기"),
    LEISURE_TV("TV 시청하기"),
    LEISURE_CONCERT("콘서트 보기"),
    LEISURE_CHESS("체스하기"),
    LEISURE_CAFE("카페/커피전문점 가기"),
    LEISURE_NEWS("뉴스를 보거나 듣기"),
    LEISURE_EXAM_PREP("시험 대비 과제 수강"),
    LEISURE_DRIVING("차 드라이브 하기"),
    LEISURE_VOLUNTEER("자원봉사");

    private final String displayName;
}
