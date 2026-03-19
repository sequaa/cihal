package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum HobbyType {
    HOBBY_READING_TO_KIDS("아이에게 책 읽어주기"),
    HOBBY_READING("독서"),
    HOBBY_WRITING("글쓰기"),
    HOBBY_NEWSPAPER("신문 읽기"),
    HOBBY_PETS("애완동물 키우기"),
    HOBBY_SINGING("혼자 노래부르거나 합창하기"),
    HOBBY_STOCK_INVESTMENT("주식 투자"),
    HOBBY_INSTRUMENT("악기 연주하기"),
    HOBBY_PHOTOGRAPHY("사진 촬영하기"),
    HOBBY_COOKING("요리하기"),
    HOBBY_MUSIC_LISTENING("음악 감상하기"),
    HOBBY_DRAWING("그림 그리기"),
    HOBBY_DANCING("춤추기"),
    HOBBY_TRAVEL_BLOGS("여행 관련 잡지나 블로그 읽기");

    private final String displayName;
}
