package com.cihal.api.exam.domain.model;

public enum QuestionType {
    SELF_INTRODUCTION("self_introduction"),
    DESCRIPTION("description"),
    HABIT_ROUTINE("habit_routine"),
    PAST_EXPERIENCE("past_experience"),
    COMPARISON("comparison"),
    ROLEPLAY("roleplay"),
    UNEXPECTED("unexpected");

    private final String value;

    QuestionType(String value) {
        this.value = value;
    }

    public String getValue() {
        return value;
    }

    public static QuestionType fromValue(String value) {
        for (QuestionType type : values()) {
            if (type.value.equals(value)) {
                return type;
            }
        }
        throw new IllegalArgumentException("Unknown QuestionType: " + value);
    }
}
