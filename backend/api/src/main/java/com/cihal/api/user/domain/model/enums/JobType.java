package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum JobType {
    JOB_BUSINESS("사업/회사"),
    JOB_WORK_FROM_HOME("재택근무/재택사업"),
    JOB_TEACHER("교사/교육자"),
    JOB_NONE("일 경험 없음");

    private final String displayName;
}
