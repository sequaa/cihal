package com.cihal.api.exam.adapter.in.web.dto;

import com.cihal.api.exam.application.port.in.dto.AnswerInfo;
import com.cihal.api.exam.domain.model.AnswerStatus;
import com.cihal.api.exam.domain.model.AnswerType;

import java.time.LocalDateTime;

public record AnswerResponse(
        Long id,
        Long examSetId,
        Long questionId,
        AnswerType answerType,
        String textContent,
        String audioFileUrl,
        Float audioDuration,
        AnswerStatus status,
        LocalDateTime submittedAt,
        LocalDateTime analyzedAt
) {
    public static AnswerResponse from(AnswerInfo info) {
        return new AnswerResponse(
                info.id(),
                info.examSetId(),
                info.questionId(),
                info.answerType(),
                info.textContent(),
                info.audioFileUrl(),
                info.audioDuration(),
                info.status(),
                info.submittedAt(),
                info.analyzedAt()
        );
    }
}
