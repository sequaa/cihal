package com.cihal.api.exam.adapter.in.web.dto;

import com.cihal.api.exam.application.port.in.dto.EvaluationInfo;

import java.time.LocalDateTime;
import java.util.List;

public record EvaluationResultResponse(
        Long id,
        Long answerId,
        String transcript,
        String predictedGrade,
        Float confidence,
        ScoresResponse scores,
        FluencyDetailsResponse fluencyDetails,
        String feedback,
        List<String> strengths,
        List<String> weaknesses,
        LocalDateTime createdAt
) {
    public record ScoresResponse(
            Float pronunciation,
            Float fluency,
            Float intonation,
            Float grammar,
            Float vocabulary,
            Float coherence,
            Float weightedAverage
    ) {}

    public record FluencyDetailsResponse(
            Float wpm,
            Integer pauseCount,
            Integer fillerCount
    ) {}

    public static EvaluationResultResponse from(EvaluationInfo info) {
        return new EvaluationResultResponse(
                info.id(),
                info.answerId(),
                info.transcript(),
                info.predictedGrade(),
                info.confidence(),
                new ScoresResponse(
                        info.scores().pronunciation(),
                        info.scores().fluency(),
                        info.scores().intonation(),
                        info.scores().grammar(),
                        info.scores().vocabulary(),
                        info.scores().coherence(),
                        info.scores().weightedAverage()
                ),
                new FluencyDetailsResponse(
                        info.fluencyDetails().wpm(),
                        info.fluencyDetails().pauseCount(),
                        info.fluencyDetails().fillerCount()
                ),
                info.feedback(),
                info.strengths(),
                info.weaknesses(),
                info.createdAt()
        );
    }
}
