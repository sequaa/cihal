package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum JobType {
    JOB_BUSINESS("Business/Company Employee"),
    JOB_HOMEMAKER("Homemaker"),
    JOB_TEACHER("Teacher"),
    JOB_NONE("Not Working/Looking for Work");

    private final String description;
}
