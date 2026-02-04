package com.cihal.api.exam.application.port.in.dto;

import com.cihal.api.exam.domain.model.Answer;
import com.cihal.api.exam.domain.model.AnswerStatus;
import com.cihal.api.exam.domain.model.AnswerType;

import java.time.LocalDateTime;

public record AnswerInfo(
        Long id,
        Long examSetId,
        Long questionId,
        Long userId,
        AnswerType answerType,
        String textContent,
        String audioFileUrl,
        Float audioDuration,
        AnswerStatus status,
        LocalDateTime submittedAt,
        LocalDateTime analyzedAt
) {
    public static AnswerInfo from(Answer answer) {
        return new AnswerInfo(
                answer.getId(),
                answer.getExamSet().getId(),
                answer.getQuestion().getId(),
                answer.getUserId(),
                answer.getAnswerType(),
                answer.getTextContent(),
                answer.getAudioFileUrl(),
                answer.getAudioDuration(),
                answer.getStatus(),
                answer.getSubmittedAt(),
                answer.getAnalyzedAt()
        );
    }
}
