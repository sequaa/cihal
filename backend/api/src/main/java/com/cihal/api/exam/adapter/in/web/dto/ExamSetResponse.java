package com.cihal.api.exam.adapter.in.web.dto;

import com.cihal.api.exam.application.port.in.dto.ExamSetInfo;
import com.cihal.api.exam.domain.model.DifficultyLevel;

import java.time.LocalDateTime;
import java.util.List;

public record ExamSetResponse(
        Long id,
        DifficultyLevel difficultyLevel,
        List<QuestionResponse> questions,
        int questionCount,
        LocalDateTime createdAt,
        LocalDateTime completedAt
) {
    public static ExamSetResponse from(ExamSetInfo info) {
        return new ExamSetResponse(
                info.id(),
                info.difficultyLevel(),
                info.questions().stream()
                        .map(QuestionResponse::from)
                        .toList(),
                info.questions().size(),
                info.createdAt(),
                info.completedAt()
        );
    }
}
