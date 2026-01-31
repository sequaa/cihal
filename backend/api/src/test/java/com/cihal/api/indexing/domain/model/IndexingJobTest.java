package com.cihal.api.indexing.domain.model;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

@DisplayName("IndexingJob 엔티티 단위 테스트")
class IndexingJobTest {

    private static final String JOB_ID = "test-job-id";
    private static final String YOUTUBE_URL = "https://www.youtube.com/watch?v=test123";

    private IndexingJob createPendingJob() {
        return IndexingJob.builder()
                .jobId(JOB_ID)
                .youtubeUrl(YOUTUBE_URL)
                .status(JobStatus.PENDING)
                .build();
    }

    @Nested
    @DisplayName("start()")
    class StartTest {

        @Test
        @DisplayName("RUNNING 상태로 변경되고 startedAt이 설정됨")
        void start_changesStatusToRunning() {
            // given
            IndexingJob job = createPendingJob();
            assertThat(job.getStatus()).isEqualTo(JobStatus.PENDING);
            assertThat(job.getStartedAt()).isNull();

            // when
            job.start();

            // then
            assertThat(job.getStatus()).isEqualTo(JobStatus.RUNNING);
            assertThat(job.getStartedAt()).isNotNull();
        }
    }

    @Nested
    @DisplayName("updateProgress()")
    class UpdateProgressTest {

        @Test
        @DisplayName("progress와 currentStep이 업데이트됨")
        void updateProgress_updatesFields() {
            // given
            IndexingJob job = createPendingJob();
            job.start();
            assertThat(job.getProgress()).isEqualTo(0);
            assertThat(job.getCurrentStep()).isNull();

            // when
            job.updateProgress(50, "Transcribing audio");

            // then
            assertThat(job.getProgress()).isEqualTo(50);
            assertThat(job.getCurrentStep()).isEqualTo("Transcribing audio");
        }

        @Test
        @DisplayName("여러 번 호출 시 최신 값으로 업데이트됨")
        void updateProgress_multipleUpdates() {
            // given
            IndexingJob job = createPendingJob();
            job.start();

            // when
            job.updateProgress(25, "Downloading video");
            job.updateProgress(50, "Transcribing audio");
            job.updateProgress(75, "Generating embeddings");

            // then
            assertThat(job.getProgress()).isEqualTo(75);
            assertThat(job.getCurrentStep()).isEqualTo("Generating embeddings");
        }
    }

    @Nested
    @DisplayName("complete()")
    class CompleteTest {

        @Test
        @DisplayName("COMPLETED 상태, progress=100, completedAt 설정됨")
        void complete_setsCompletedState() {
            // given
            IndexingJob job = createPendingJob();
            job.start();
            job.updateProgress(75, "Generating embeddings");
            assertThat(job.getCompletedAt()).isNull();

            // when
            job.complete("Test Video Title");

            // then
            assertThat(job.getStatus()).isEqualTo(JobStatus.COMPLETED);
            assertThat(job.getProgress()).isEqualTo(100);
            assertThat(job.getVideoTitle()).isEqualTo("Test Video Title");
            assertThat(job.getCompletedAt()).isNotNull();
        }
    }

    @Nested
    @DisplayName("fail()")
    class FailTest {

        @Test
        @DisplayName("FAILED 상태, errorMessage 설정, completedAt 설정됨")
        void fail_setsFailedState() {
            // given
            IndexingJob job = createPendingJob();
            job.start();
            assertThat(job.getErrorMessage()).isNull();
            assertThat(job.getCompletedAt()).isNull();

            // when
            job.fail("Download failed: Video unavailable");

            // then
            assertThat(job.getStatus()).isEqualTo(JobStatus.FAILED);
            assertThat(job.getErrorMessage()).isEqualTo("Download failed: Video unavailable");
            assertThat(job.getCompletedAt()).isNotNull();
        }

        @Test
        @DisplayName("null errorMessage도 허용됨")
        void fail_allowsNullErrorMessage() {
            // given
            IndexingJob job = createPendingJob();
            job.start();

            // when
            job.fail(null);

            // then
            assertThat(job.getStatus()).isEqualTo(JobStatus.FAILED);
            assertThat(job.getErrorMessage()).isNull();
            assertThat(job.getCompletedAt()).isNotNull();
        }
    }

    @Nested
    @DisplayName("Builder")
    class BuilderTest {

        @Test
        @DisplayName("빌더로 생성 시 초기 progress가 0")
        void builder_setsInitialProgress() {
            // when
            IndexingJob job = IndexingJob.builder()
                    .jobId(JOB_ID)
                    .youtubeUrl(YOUTUBE_URL)
                    .status(JobStatus.PENDING)
                    .build();

            // then
            assertThat(job.getJobId()).isEqualTo(JOB_ID);
            assertThat(job.getYoutubeUrl()).isEqualTo(YOUTUBE_URL);
            assertThat(job.getStatus()).isEqualTo(JobStatus.PENDING);
            assertThat(job.getProgress()).isEqualTo(0);
        }
    }
}
