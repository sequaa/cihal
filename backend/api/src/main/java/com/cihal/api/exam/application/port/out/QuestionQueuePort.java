package com.cihal.api.exam.application.port.out;

import com.cihal.api.exam.domain.model.DifficultyLevel;

public interface QuestionQueuePort {

    void enqueue(QuestionGenerationJob job);

    long getQueueSize();

    record QuestionGenerationJob(
            String jobId,
            String topic,
            DifficultyLevel level,
            int count
    ) {}
}
