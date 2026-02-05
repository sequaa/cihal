package com.cihal.api.exam.application.port.out;

public interface EvaluationQueuePort {

    /**
     * Enqueue an evaluation job for async processing by the AI server.
     */
    void enqueue(EvaluationJob job);

    /**
     * Check if a completed result exists for the given job ID.
     */
    EvaluationJobResult pollResult(String jobId);

    record EvaluationJob(
            String jobId,
            Long answerId,
            String answerType,
            String audioUrl,
            String textContent,
            String questionText,
            String questionType,
            String difficultyLevel
    ) {}

    record EvaluationJobResult(
            String status,
            String error,
            String transcript,
            String predictedGrade,
            Float confidence,
            Float pronunciationScore,
            Float fluencyScore,
            Float intonationScore,
            Float grammarScore,
            Float contentScore,
            Float structureScore,
            Float weightedAverage,
            Float wpm,
            Integer pauseCount,
            Integer fillerCount,
            String feedback,
            String strengths,
            String weaknesses
    ) {
        public boolean isCompleted() {
            return "completed".equals(status);
        }

        public boolean isFailed() {
            return "failed".equals(status);
        }
    }
}
