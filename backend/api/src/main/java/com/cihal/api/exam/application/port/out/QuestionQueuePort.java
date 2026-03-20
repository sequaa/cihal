package com.cihal.api.exam.application.port.out;

import com.cihal.api.exam.domain.model.QuestionType;

public interface QuestionQueuePort {

    void enqueue(QuestionJob job);

    long getQueueSize();

    record QuestionJob(
            String jobId,
            String jobType, // EXTRACTION, GENERATION
            String topic,
            QuestionType questionType,
            String videoId,
            int count
    ) {}
}
