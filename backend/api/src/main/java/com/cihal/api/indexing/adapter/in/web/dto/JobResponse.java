package com.cihal.api.indexing.adapter.in.web.dto;

import com.cihal.api.indexing.application.port.in.dto.IndexingJobInfo;
import com.cihal.api.indexing.domain.model.JobStatus;

import java.time.LocalDateTime;

public record JobResponse(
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
    public static JobResponse from(IndexingJobInfo info) {
        return new JobResponse(
                info.jobId(),
                info.youtubeUrl(),
                info.videoTitle(),
                info.status(),
                info.progress(),
                info.currentStep(),
                info.errorMessage(),
                info.createdAt(),
                info.startedAt(),
                info.completedAt()
        );
    }
}
