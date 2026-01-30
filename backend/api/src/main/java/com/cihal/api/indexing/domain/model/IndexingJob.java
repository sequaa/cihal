package com.cihal.api.indexing.domain.model;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Entity
@Table(name = "indexing_jobs")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class IndexingJob {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true)
    private String jobId;

    @Column(nullable = false)
    private String youtubeUrl;

    @Column
    private String videoTitle;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private JobStatus status;

    @Column
    private Integer progress;

    @Column
    private String currentStep;

    @Column(columnDefinition = "TEXT")
    private String errorMessage;

    @Column(nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @Column
    private LocalDateTime startedAt;

    @Column
    private LocalDateTime completedAt;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
    }

    @Builder
    public IndexingJob(String jobId, String youtubeUrl, JobStatus status) {
        this.jobId = jobId;
        this.youtubeUrl = youtubeUrl;
        this.status = status;
        this.progress = 0;
    }

    public void start() {
        this.status = JobStatus.RUNNING;
        this.startedAt = LocalDateTime.now();
    }

    public void updateProgress(int progress, String currentStep) {
        this.progress = progress;
        this.currentStep = currentStep;
    }

    public void complete(String videoTitle) {
        this.status = JobStatus.COMPLETED;
        this.progress = 100;
        this.videoTitle = videoTitle;
        this.completedAt = LocalDateTime.now();
    }

    public void fail(String errorMessage) {
        this.status = JobStatus.FAILED;
        this.errorMessage = errorMessage;
        this.completedAt = LocalDateTime.now();
    }
}
