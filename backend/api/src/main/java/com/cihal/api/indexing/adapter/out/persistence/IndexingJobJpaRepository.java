package com.cihal.api.indexing.adapter.out.persistence;

import com.cihal.api.indexing.domain.model.IndexingJob;
import com.cihal.api.indexing.domain.model.JobStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;
import java.util.Optional;

public interface IndexingJobJpaRepository extends JpaRepository<IndexingJob, Long> {
    Optional<IndexingJob> findByJobId(String jobId);
    List<IndexingJob> findByStatus(JobStatus status);
    long countByStatus(JobStatus status);

    @Query("SELECT j FROM IndexingJob j ORDER BY j.createdAt DESC LIMIT :limit")
    List<IndexingJob> findRecentJobs(@Param("limit") int limit);

    boolean existsByYoutubeUrlAndStatus(String youtubeUrl, JobStatus status);

    Optional<IndexingJob> findByYoutubeUrlAndStatus(String youtubeUrl, JobStatus status);
}
