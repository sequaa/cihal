package com.cihal.api.exam.application.port.in.dto;

import com.cihal.api.exam.domain.model.DifficultyLevel;
import com.cihal.api.exam.domain.model.ExamSet;

import java.time.LocalDateTime;
import java.util.List;

public record ExamSetInfo(
        Long id,
        Long userId,
        DifficultyLevel difficultyLevel,
        List<QuestionInfo> questions,
        LocalDateTime createdAt,
        LocalDateTime completedAt
) {
    public static ExamSetInfo from(ExamSet examSet) {
        return new ExamSetInfo(
                examSet.getId(),
                examSet.getUserId(),
                examSet.getDifficultyLevel(),
                examSet.getQuestions().stream()
                        .map(QuestionInfo::from)
                        .toList(),
                examSet.getCreatedAt(),
                examSet.getCompletedAt()
        );
    }
}
