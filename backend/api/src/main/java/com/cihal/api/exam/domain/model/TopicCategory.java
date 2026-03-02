package com.cihal.api.exam.domain.model;

public enum TopicCategory {
    SURVEY("survey"),
    UNEXPECTED("unexpected");

    private final String value;

    TopicCategory(String value) {
        this.value = value;
    }

    public String getValue() {
        return value;
    }

    public static TopicCategory fromValue(String value) {
        for (TopicCategory category : values()) {
            if (category.value.equals(value)) {
                return category;
            }
        }
        throw new IllegalArgumentException("Unknown TopicCategory: " + value);
    }
}
