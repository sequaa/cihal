package com.cihal.api.indexing.application.service;

import com.cihal.api.indexing.application.port.in.GetIndexingJobUseCase;
import com.cihal.api.indexing.application.port.in.SubmitIndexingJobUseCase;
import com.cihal.api.indexing.application.port.in.dto.IndexingJobInfo;
import com.cihal.api.indexing.application.port.in.dto.IndexingStatsInfo;
import com.cihal.api.indexing.application.port.out.IndexingJobRepository;
import com.cihal.api.indexing.application.port.out.JobQueuePort;
import com.cihal.api.indexing.domain.model.IndexingJob;
import com.cihal.api.indexing.domain.model.JobStatus;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class IndexingJobService implements SubmitIndexingJobUseCase, GetIndexingJobUseCase {

    private final IndexingJobRepository jobRepository;
    private final JobQueuePort jobQueuePort;

    @Override
    @Transactional
    public IndexingJobInfo submit(String youtubeUrl) {
        // Check if already completed
        if (jobRepository.existsByYoutubeUrlAndStatus(youtubeUrl, JobStatus.COMPLETED)) {
            return jobRepository.findByYoutubeUrlAndStatus(youtubeUrl, JobStatus.COMPLETED)
                    .map(IndexingJobInfo::from)
                    .orElseThrow();
        }

        String jobId = UUID.randomUUID().toString();

        IndexingJob job = IndexingJob.builder()
                .jobId(jobId)
                .youtubeUrl(youtubeUrl)
                .status(JobStatus.PENDING)
                .build();

        job = jobRepository.save(job);
        jobQueuePort.enqueue(jobId, youtubeUrl);

        return IndexingJobInfo.from(job);
    }

    @Override
    @Transactional
    public List<IndexingJobInfo> submitBatch(List<String> youtubeUrls) {
        return youtubeUrls.stream()
                .map(this::submit)
                .toList();
    }

    @Override
    public Optional<IndexingJobInfo> getByJobId(String jobId) {
        return jobRepository.findByJobId(jobId)
                .map(IndexingJobInfo::from);
    }

    @Override
    public List<IndexingJobInfo> getRecentJobs(int limit) {
        return jobRepository.findRecentJobs(limit).stream()
                .map(IndexingJobInfo::from)
                .toList();
    }

    @Override
    public IndexingStatsInfo getStats() {
        return new IndexingStatsInfo(
                jobRepository.countByStatus(JobStatus.PENDING),
                jobRepository.countByStatus(JobStatus.RUNNING),
                jobRepository.countByStatus(JobStatus.COMPLETED),
                jobRepository.countByStatus(JobStatus.FAILED),
                jobQueuePort.getQueueSize()
        );
    }
}
