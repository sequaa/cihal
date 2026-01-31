package com.cihal.api.indexing.application.service;

import com.cihal.api.indexing.application.port.in.dto.IndexingJobInfo;
import com.cihal.api.indexing.application.port.in.dto.IndexingStatsInfo;
import com.cihal.api.indexing.application.port.out.IndexingJobRepository;
import com.cihal.api.indexing.application.port.out.JobQueuePort;
import com.cihal.api.indexing.domain.model.IndexingJob;
import com.cihal.api.indexing.domain.model.JobStatus;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.verify;

@ExtendWith(MockitoExtension.class)
@DisplayName("IndexingJobService 단위 테스트")
class IndexingJobServiceTest {

    @Mock
    private IndexingJobRepository jobRepository;

    @Mock
    private JobQueuePort jobQueuePort;

    @InjectMocks
    private IndexingJobService indexingJobService;

    private static final String YOUTUBE_URL = "https://www.youtube.com/watch?v=test123";
    private static final String JOB_ID = "550e8400-e29b-41d4-a716-446655440000";

    private IndexingJob createTestJob(String jobId, JobStatus status) {
        return IndexingJob.builder()
                .jobId(jobId)
                .youtubeUrl(YOUTUBE_URL)
                .status(status)
                .build();
    }

    @Nested
    @DisplayName("submit()")
    class SubmitTest {

        @Test
        @DisplayName("Job을 생성하고 DB에 저장 후 Redis 큐에 enqueue")
        void submit_createsJobAndEnqueues() {
            // given
            ArgumentCaptor<IndexingJob> jobCaptor = ArgumentCaptor.forClass(IndexingJob.class);
            given(jobRepository.save(any(IndexingJob.class)))
                    .willAnswer(invocation -> invocation.getArgument(0));

            // when
            IndexingJobInfo result = indexingJobService.submit(YOUTUBE_URL);

            // then
            verify(jobRepository).save(jobCaptor.capture());
            IndexingJob savedJob = jobCaptor.getValue();
            assertThat(savedJob.getYoutubeUrl()).isEqualTo(YOUTUBE_URL);
            assertThat(savedJob.getStatus()).isEqualTo(JobStatus.PENDING);

            verify(jobQueuePort).enqueue(anyString(), eq(YOUTUBE_URL));

            assertThat(result).isNotNull();
            assertThat(result.youtubeUrl()).isEqualTo(YOUTUBE_URL);
            assertThat(result.status()).isEqualTo(JobStatus.PENDING);
        }

        @Test
        @DisplayName("생성된 jobId가 UUID 형식")
        void submit_generatesUuidJobId() {
            // given
            ArgumentCaptor<IndexingJob> jobCaptor = ArgumentCaptor.forClass(IndexingJob.class);
            given(jobRepository.save(any(IndexingJob.class)))
                    .willAnswer(invocation -> invocation.getArgument(0));

            // when
            indexingJobService.submit(YOUTUBE_URL);

            // then
            verify(jobRepository).save(jobCaptor.capture());
            String jobId = jobCaptor.getValue().getJobId();

            // UUID 형식 검증 (파싱 가능 여부)
            assertThat(jobId).isNotBlank();
            UUID.fromString(jobId); // throws if invalid
        }
    }

    @Nested
    @DisplayName("getByJobId()")
    class GetByJobIdTest {

        @Test
        @DisplayName("존재하는 ID로 조회 시 Optional.of() 반환")
        void getByJobId_found() {
            // given
            IndexingJob job = createTestJob(JOB_ID, JobStatus.RUNNING);
            given(jobRepository.findByJobId(JOB_ID))
                    .willReturn(Optional.of(job));

            // when
            Optional<IndexingJobInfo> result = indexingJobService.getByJobId(JOB_ID);

            // then
            assertThat(result).isPresent();
            assertThat(result.get().jobId()).isEqualTo(JOB_ID);
            assertThat(result.get().youtubeUrl()).isEqualTo(YOUTUBE_URL);
            assertThat(result.get().status()).isEqualTo(JobStatus.RUNNING);
        }

        @Test
        @DisplayName("존재하지 않는 ID로 조회 시 Optional.empty() 반환")
        void getByJobId_notFound() {
            // given
            given(jobRepository.findByJobId("non-existent-id"))
                    .willReturn(Optional.empty());

            // when
            Optional<IndexingJobInfo> result = indexingJobService.getByJobId("non-existent-id");

            // then
            assertThat(result).isEmpty();
        }
    }

    @Nested
    @DisplayName("getRecentJobs()")
    class GetRecentJobsTest {

        @Test
        @DisplayName("limit 개수만큼 최근 Job 목록 반환")
        void getRecentJobs_returnsLimitedList() {
            // given
            int limit = 5;
            List<IndexingJob> jobs = List.of(
                    createTestJob("job-1", JobStatus.COMPLETED),
                    createTestJob("job-2", JobStatus.RUNNING),
                    createTestJob("job-3", JobStatus.PENDING)
            );
            given(jobRepository.findRecentJobs(limit))
                    .willReturn(jobs);

            // when
            List<IndexingJobInfo> result = indexingJobService.getRecentJobs(limit);

            // then
            assertThat(result).hasSize(3);
            assertThat(result.get(0).jobId()).isEqualTo("job-1");
            assertThat(result.get(1).jobId()).isEqualTo("job-2");
            assertThat(result.get(2).jobId()).isEqualTo("job-3");
            verify(jobRepository).findRecentJobs(limit);
        }

        @Test
        @DisplayName("Job이 없을 경우 빈 리스트 반환")
        void getRecentJobs_emptyList() {
            // given
            given(jobRepository.findRecentJobs(10))
                    .willReturn(List.of());

            // when
            List<IndexingJobInfo> result = indexingJobService.getRecentJobs(10);

            // then
            assertThat(result).isEmpty();
        }
    }

    @Nested
    @DisplayName("getStats()")
    class GetStatsTest {

        @Test
        @DisplayName("상태별 개수와 큐 사이즈를 올바르게 집계")
        void getStats_aggregatesCorrectly() {
            // given
            given(jobRepository.countByStatus(JobStatus.PENDING)).willReturn(5L);
            given(jobRepository.countByStatus(JobStatus.RUNNING)).willReturn(2L);
            given(jobRepository.countByStatus(JobStatus.COMPLETED)).willReturn(100L);
            given(jobRepository.countByStatus(JobStatus.FAILED)).willReturn(3L);
            given(jobQueuePort.getQueueSize()).willReturn(7L);

            // when
            IndexingStatsInfo result = indexingJobService.getStats();

            // then
            assertThat(result.pendingCount()).isEqualTo(5L);
            assertThat(result.runningCount()).isEqualTo(2L);
            assertThat(result.completedCount()).isEqualTo(100L);
            assertThat(result.failedCount()).isEqualTo(3L);
            assertThat(result.queueSize()).isEqualTo(7L);
        }

        @Test
        @DisplayName("모든 카운트가 0일 경우")
        void getStats_allZero() {
            // given
            given(jobRepository.countByStatus(JobStatus.PENDING)).willReturn(0L);
            given(jobRepository.countByStatus(JobStatus.RUNNING)).willReturn(0L);
            given(jobRepository.countByStatus(JobStatus.COMPLETED)).willReturn(0L);
            given(jobRepository.countByStatus(JobStatus.FAILED)).willReturn(0L);
            given(jobQueuePort.getQueueSize()).willReturn(0L);

            // when
            IndexingStatsInfo result = indexingJobService.getStats();

            // then
            assertThat(result.pendingCount()).isEqualTo(0L);
            assertThat(result.runningCount()).isEqualTo(0L);
            assertThat(result.completedCount()).isEqualTo(0L);
            assertThat(result.failedCount()).isEqualTo(0L);
            assertThat(result.queueSize()).isEqualTo(0L);
        }
    }
}
