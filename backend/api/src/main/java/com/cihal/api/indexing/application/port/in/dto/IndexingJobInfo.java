package com.cihal.api.indexing.application.port.in.dto;

import com.cihal.api.indexing.domain.model.IndexingJob;
import com.cihal.api.indexing.domain.model.JobStatus;

import java.time.LocalDateTime;

public record IndexingJobInfo(
        String jobId,
        String youtubeUrl,
        String videoTitle,
        JobStatus status,
        Integer progress,
        String currentStep,
        String errorMessage,
        LocalDateTime createdAt,
        LocalDateTime startedAt,
        LocalDateTime completedAt
) {
    public static IndexingJobInfo from(IndexingJob job) {
        return new IndexingJobInfo(
                job.getJobId(),
                job.getYoutubeUrl(),
                job.getVideoTitle(),
                job.getStatus(),
                job.getProgress(),
                job.getCurrentStep(),
                job.getErrorMessage(),
                job.getCreatedAt(),
                job.getStartedAt(),
                job.getCompletedAt()
        );
    }
}
