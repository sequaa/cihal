package com.cihal.api.common.exception;

import lombok.Getter;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;

@Getter
@RequiredArgsConstructor
public enum ErrorCode {
    // Common
    INTERNAL_SERVER_ERROR(HttpStatus.INTERNAL_SERVER_ERROR, "COMMON_001", "Internal server error"),
    INVALID_INPUT_VALUE(HttpStatus.BAD_REQUEST, "COMMON_002", "Invalid input value"),

    // User
    USER_NOT_FOUND(HttpStatus.NOT_FOUND, "USER_001", "User not found"),
    USER_ALREADY_EXISTS(HttpStatus.CONFLICT, "USER_002", "User already exists"),

    // Survey
    SURVEY_NOT_FOUND(HttpStatus.NOT_FOUND, "SURVEY_001", "Survey not found"),
    SURVEY_VALIDATION_ERROR(HttpStatus.BAD_REQUEST, "SURVEY_002", "Survey validation failed"),

    // Exam
    EXAM_NOT_FOUND(HttpStatus.NOT_FOUND, "EXAM_001", "Exam not found"),
    QUESTION_NOT_FOUND(HttpStatus.NOT_FOUND, "EXAM_002", "Question not found"),
    ANSWER_NOT_FOUND(HttpStatus.NOT_FOUND, "EXAM_003", "Answer not found"),
    ANSWER_ALREADY_EXISTS(HttpStatus.CONFLICT, "EXAM_004", "Answer already exists for this question"),
    EVALUATION_NOT_FOUND(HttpStatus.NOT_FOUND, "EXAM_005", "Evaluation result not found"),
    INVALID_ANSWER_TYPE(HttpStatus.BAD_REQUEST, "EXAM_006", "Invalid answer type"),
    FILE_UPLOAD_FAILED(HttpStatus.INTERNAL_SERVER_ERROR, "EXAM_007", "File upload failed"),
    EVALUATION_FAILED(HttpStatus.INTERNAL_SERVER_ERROR, "EXAM_008", "Answer evaluation failed"),

    // Auth
    UNAUTHORIZED(HttpStatus.UNAUTHORIZED, "AUTH_001", "Unauthorized"),
    INVALID_TOKEN(HttpStatus.UNAUTHORIZED, "AUTH_002", "Invalid token"),

    // Script
    SCRIPT_NOT_FOUND(HttpStatus.NOT_FOUND, "SCRIPT_001", "Script not found");

    private final HttpStatus status;
    private final String code;
    private final String message;
}
