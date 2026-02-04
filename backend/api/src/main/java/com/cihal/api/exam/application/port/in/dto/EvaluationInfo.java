package com.cihal.api.exam.application.port.in.dto;

import com.cihal.api.exam.domain.model.EvaluationResult;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.time.LocalDateTime;
import java.util.List;

public record EvaluationInfo(
        Long id,
        Long answerId,
        String transcript,
        String predictedGrade,
        Float confidence,
        ScoresInfo scores,
        FluencyDetailsInfo fluencyDetails,
        String feedback,
        List<String> strengths,
        List<String> weaknesses,
        LocalDateTime createdAt
) {
    private static final ObjectMapper objectMapper = new ObjectMapper();

    public record ScoresInfo(
            Float pronunciation,
            Float fluency,
            Float intonation,
            Float grammar,
            Float vocabulary,
            Float coherence,
            Float weightedAverage
    ) {}

    public record FluencyDetailsInfo(
            Float wpm,
            Integer pauseCount,
            Integer fillerCount
    ) {}

    public static EvaluationInfo from(EvaluationResult result) {
        return new EvaluationInfo(
                result.getId(),
                result.getAnswer().getId(),
                result.getTranscript(),
                result.getPredictedGrade(),
                result.getConfidence(),
                new ScoresInfo(
                        result.getPronunciationScore(),
                        result.getFluencyScore(),
                        result.getIntonationScore(),
                        result.getGrammarScore(),
                        result.getVocabularyScore(),
                        result.getCoherenceScore(),
                        result.getWeightedAverage()
                ),
                new FluencyDetailsInfo(
                        result.getWpm(),
                        result.getPauseCount(),
                        result.getFillerCount()
                ),
                result.getFeedback(),
                parseJsonArray(result.getStrengths()),
                parseJsonArray(result.getWeaknesses()),
                result.getCreatedAt()
        );
    }

    private static List<String> parseJsonArray(String json) {
        if (json == null || json.isBlank()) {
            return List.of();
        }
        try {
            return objectMapper.readValue(json, new TypeReference<>() {});
        } catch (Exception e) {
            return List.of();
        }
    }
}
