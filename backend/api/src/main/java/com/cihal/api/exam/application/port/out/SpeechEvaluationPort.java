package com.cihal.api.exam.application.port.out;

import java.util.List;

public interface SpeechEvaluationPort {

    /**
     * Evaluate audio response
     *
     * @param request Audio evaluation request
     * @return Evaluation result
     */
    EvaluationResultDto evaluateAudio(AudioEvaluationRequest request);

    /**
     * Evaluate text response
     *
     * @param request Text evaluation request
     * @return Evaluation result
     */
    EvaluationResultDto evaluateText(TextEvaluationRequest request);

    record AudioEvaluationRequest(
            String audioUrl,
            String questionText,
            String questionType,
            String difficultyLevel
    ) {}

    record TextEvaluationRequest(
            String textContent,
            String questionText,
            String questionType,
            String difficultyLevel
    ) {}

    record EvaluationResultDto(
            String transcript,
            String predictedGrade,
            Float confidence,
            ScoresDto scores,
            FluencyDetailsDto fluencyDetails,
            String feedback,
            List<String> strengths,
            List<String> weaknesses
    ) {}

    record ScoresDto(
            Float pronunciation,
            Float fluency,
            Float intonation,
            Float grammar,
            Float vocabulary,
            Float coherence,
            Float weightedAverage
    ) {}

    record FluencyDetailsDto(
            Float wpm,
            Integer pauseCount,
            Integer fillerCount
    ) {}
}
