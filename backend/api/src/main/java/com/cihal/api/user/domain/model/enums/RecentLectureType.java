package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum RecentLectureType {
    DEGREE_COURSE("학위 과정 수업"),
    CONTINUING_EDUCATION("전문 기술 향상을 위한 평생 학습"),
    LANGUAGE_CLASSES("어학수업"),
    OVER_5_YEARS("수강 후 5년 이상 지남");

    private final String displayName;
}
