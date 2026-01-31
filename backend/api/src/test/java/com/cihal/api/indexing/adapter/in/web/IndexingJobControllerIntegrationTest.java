package com.cihal.api.indexing.adapter.in.web;

import com.cihal.api.indexing.application.port.in.GetIndexingJobUseCase;
import com.cihal.api.indexing.application.port.in.SubmitIndexingJobUseCase;
import com.cihal.api.indexing.application.port.in.dto.IndexingJobInfo;
import com.cihal.api.indexing.application.port.in.dto.IndexingStatsInfo;
import com.cihal.api.indexing.application.port.out.JobProgressPort;
import com.cihal.api.indexing.domain.model.JobStatus;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.http.MediaType;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.web.servlet.MockMvc;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import static org.mockito.ArgumentMatchers.anyInt;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.BDDMockito.given;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.csrf;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(IndexingJobController.class)
@WithMockUser(roles = "ADMIN")
@DisplayName("IndexingJobController 통합 테스트")
class IndexingJobControllerIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private ObjectMapper objectMapper;

    @MockitoBean
    private SubmitIndexingJobUseCase submitJobUseCase;

    @MockitoBean
    private GetIndexingJobUseCase getJobUseCase;

    @MockitoBean
    private JobProgressPort jobProgressPort;

    private static final String BASE_URL = "/api/admin/indexing";
    private static final String JOB_ID = "550e8400-e29b-41d4-a716-446655440000";
    private static final String YOUTUBE_URL = "https://www.youtube.com/watch?v=test123";

    private IndexingJobInfo createTestJobInfo(String jobId, JobStatus status) {
        return new IndexingJobInfo(
                jobId,
                YOUTUBE_URL,
                "Test Video Title",
                status,
                status == JobStatus.COMPLETED ? 100 : 50,
                "Processing",
                null,
                LocalDateTime.now(),
                LocalDateTime.now(),
                status == JobStatus.COMPLETED ? LocalDateTime.now() : null
        );
    }

    @Nested
    @DisplayName("POST /api/admin/indexing/jobs")
    class SubmitJobTest {

        @Test
        @DisplayName("Job 제출 성공 - 200 OK")
        void submitJob_success() throws Exception {
            // given
            IndexingJobInfo jobInfo = createTestJobInfo(JOB_ID, JobStatus.PENDING);
            given(submitJobUseCase.submit(YOUTUBE_URL)).willReturn(jobInfo);

            String requestBody = """
                {
                    "youtubeUrl": "%s"
                }
                """.formatted(YOUTUBE_URL);

            // when & then
            mockMvc.perform(post(BASE_URL + "/jobs")
                            .with(csrf())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data.jobId").value(JOB_ID))
                    .andExpect(jsonPath("$.data.youtubeUrl").value(YOUTUBE_URL))
                    .andExpect(jsonPath("$.data.status").value("PENDING"));
        }

        @Test
        @DisplayName("잘못된 URL 형식 - 400 Bad Request")
        void submitJob_invalidUrl() throws Exception {
            // given
            String requestBody = """
                {
                    "youtubeUrl": "invalid-url"
                }
                """;

            // when & then
            mockMvc.perform(post(BASE_URL + "/jobs")
                            .with(csrf())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isBadRequest());
        }

        @Test
        @DisplayName("빈 URL - 400 Bad Request")
        void submitJob_emptyUrl() throws Exception {
            // given
            String requestBody = """
                {
                    "youtubeUrl": ""
                }
                """;

            // when & then
            mockMvc.perform(post(BASE_URL + "/jobs")
                            .with(csrf())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isBadRequest());
        }

        @Test
        @DisplayName("URL 누락 - 400 Bad Request")
        void submitJob_missingUrl() throws Exception {
            // given
            String requestBody = "{}";

            // when & then
            mockMvc.perform(post(BASE_URL + "/jobs")
                            .with(csrf())
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isBadRequest());
        }
    }

    @Nested
    @DisplayName("GET /api/admin/indexing/jobs/{jobId}")
    class GetJobTest {

        @Test
        @DisplayName("Job 조회 성공 - 200 OK")
        void getJob_found() throws Exception {
            // given
            IndexingJobInfo jobInfo = createTestJobInfo(JOB_ID, JobStatus.RUNNING);
            given(getJobUseCase.getByJobId(JOB_ID)).willReturn(Optional.of(jobInfo));

            // when & then
            mockMvc.perform(get(BASE_URL + "/jobs/" + JOB_ID))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data.jobId").value(JOB_ID))
                    .andExpect(jsonPath("$.data.status").value("RUNNING"));
        }

        @Test
        @DisplayName("존재하지 않는 Job - 404 Not Found")
        void getJob_notFound() throws Exception {
            // given
            given(getJobUseCase.getByJobId("non-existent")).willReturn(Optional.empty());

            // when & then
            mockMvc.perform(get(BASE_URL + "/jobs/non-existent"))
                    .andExpect(status().isNotFound());
        }
    }

    @Nested
    @DisplayName("GET /api/admin/indexing/jobs")
    class GetRecentJobsTest {

        @Test
        @DisplayName("최근 Job 목록 조회 성공 - 200 OK")
        void getRecentJobs_success() throws Exception {
            // given
            List<IndexingJobInfo> jobs = List.of(
                    createTestJobInfo("job-1", JobStatus.COMPLETED),
                    createTestJobInfo("job-2", JobStatus.RUNNING),
                    createTestJobInfo("job-3", JobStatus.PENDING)
            );
            given(getJobUseCase.getRecentJobs(anyInt())).willReturn(jobs);

            // when & then
            mockMvc.perform(get(BASE_URL + "/jobs"))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data").isArray())
                    .andExpect(jsonPath("$.data.length()").value(3));
        }

        @Test
        @DisplayName("limit 파라미터 적용")
        void getRecentJobs_withLimit() throws Exception {
            // given
            List<IndexingJobInfo> jobs = List.of(
                    createTestJobInfo("job-1", JobStatus.COMPLETED)
            );
            given(getJobUseCase.getRecentJobs(5)).willReturn(jobs);

            // when & then
            mockMvc.perform(get(BASE_URL + "/jobs")
                            .param("limit", "5"))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data").isArray());
        }

        @Test
        @DisplayName("빈 목록 - 200 OK with empty array")
        void getRecentJobs_empty() throws Exception {
            // given
            given(getJobUseCase.getRecentJobs(anyInt())).willReturn(List.of());

            // when & then
            mockMvc.perform(get(BASE_URL + "/jobs"))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data").isArray())
                    .andExpect(jsonPath("$.data.length()").value(0));
        }
    }

    @Nested
    @DisplayName("GET /api/admin/indexing/stats")
    class GetStatsTest {

        @Test
        @DisplayName("통계 조회 성공 - 200 OK")
        void getStats_success() throws Exception {
            // given
            IndexingStatsInfo stats = new IndexingStatsInfo(5L, 2L, 100L, 3L, 7L);
            given(getJobUseCase.getStats()).willReturn(stats);

            // when & then
            mockMvc.perform(get(BASE_URL + "/stats"))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data.pendingCount").value(5))
                    .andExpect(jsonPath("$.data.runningCount").value(2))
                    .andExpect(jsonPath("$.data.completedCount").value(100))
                    .andExpect(jsonPath("$.data.failedCount").value(3))
                    .andExpect(jsonPath("$.data.queueSize").value(7));
        }
    }

    @Nested
    @DisplayName("GET /api/admin/indexing/jobs/{jobId}/progress")
    class GetJobProgressTest {

        @Test
        @DisplayName("Job 진행 상황 조회 성공 - 200 OK")
        void getJobProgress_found() throws Exception {
            // given
            Map<String, String> progress = Map.of(
                    "status", "RUNNING",
                    "progress", "50",
                    "currentStep", "Transcribing"
            );
            given(jobProgressPort.getJobProgress(JOB_ID)).willReturn(Optional.of(progress));

            // when & then
            mockMvc.perform(get(BASE_URL + "/jobs/" + JOB_ID + "/progress"))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data.status").value("RUNNING"))
                    .andExpect(jsonPath("$.data.progress").value("50"));
        }

        @Test
        @DisplayName("존재하지 않는 Job 진행 상황 - 404 Not Found")
        void getJobProgress_notFound() throws Exception {
            // given
            given(jobProgressPort.getJobProgress(anyString())).willReturn(Optional.empty());

            // when & then
            mockMvc.perform(get(BASE_URL + "/jobs/non-existent/progress"))
                    .andExpect(status().isNotFound());
        }
    }
}
