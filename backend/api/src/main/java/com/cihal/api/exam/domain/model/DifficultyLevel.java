package com.cihal.api.exam.domain.model;

public enum DifficultyLevel {
    IM1("IM1"),
    IM2("IM2"),
    IM3("IM3"),
    IH("IH"),
    AL("AL");

    private final String value;

    DifficultyLevel(String value) {
        this.value = value;
    }

    public String getValue() {
        return value;
    }

    public static DifficultyLevel fromValue(String value) {
        for (DifficultyLevel level : values()) {
            if (level.value.equals(value)) {
                return level;
            }
        }
        throw new IllegalArgumentException("Unknown DifficultyLevel: " + value);
    }
}
