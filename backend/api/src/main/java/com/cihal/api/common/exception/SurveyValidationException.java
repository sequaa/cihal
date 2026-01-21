package com.cihal.api.common.exception;

public class SurveyValidationException extends BusinessException {
    public SurveyValidationException(String message) {
        super(ErrorCode.SURVEY_VALIDATION_ERROR, message);
    }
}
