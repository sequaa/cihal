package com.cihal.api.indexing.adapter.out.persistence;

import com.cihal.api.indexing.application.port.out.IndexingJobRepository;
import com.cihal.api.indexing.domain.model.IndexingJob;
import com.cihal.api.indexing.domain.model.JobStatus;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
@RequiredArgsConstructor
public class IndexingJobRepositoryAdapter implements IndexingJobRepository {

    private final IndexingJobJpaRepository jpaRepository;

    @Override
    public IndexingJob save(IndexingJob job) {
        return jpaRepository.save(job);
    }

    @Override
    public Optional<IndexingJob> findByJobId(String jobId) {
        return jpaRepository.findByJobId(jobId);
    }

    @Override
    public List<IndexingJob> findByStatus(JobStatus status) {
        return jpaRepository.findByStatus(status);
    }

    @Override
    public List<IndexingJob> findRecentJobs(int limit) {
        return jpaRepository.findRecentJobs(limit);
    }

    @Override
    public long countByStatus(JobStatus status) {
        return jpaRepository.countByStatus(status);
    }

    @Override
    public boolean existsByYoutubeUrlAndStatus(String youtubeUrl, JobStatus status) {
        return jpaRepository.existsByYoutubeUrlAndStatus(youtubeUrl, status);
    }

    @Override
    public Optional<IndexingJob> findByYoutubeUrlAndStatus(String youtubeUrl, JobStatus status) {
        return jpaRepository.findByYoutubeUrlAndStatus(youtubeUrl, status);
    }
}
