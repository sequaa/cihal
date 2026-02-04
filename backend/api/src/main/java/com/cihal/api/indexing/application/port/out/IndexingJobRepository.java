package com.cihal.api.indexing.application.port.out;

import com.cihal.api.indexing.domain.model.IndexingJob;
import com.cihal.api.indexing.domain.model.JobStatus;

import java.util.List;
import java.util.Optional;

public interface IndexingJobRepository {
    IndexingJob save(IndexingJob job);
    Optional<IndexingJob> findByJobId(String jobId);
    List<IndexingJob> findByStatus(JobStatus status);
    List<IndexingJob> findRecentJobs(int limit);
    long countByStatus(JobStatus status);
    boolean existsByYoutubeUrlAndStatus(String youtubeUrl, JobStatus status);
    Optional<IndexingJob> findByYoutubeUrlAndStatus(String youtubeUrl, JobStatus status);
}
