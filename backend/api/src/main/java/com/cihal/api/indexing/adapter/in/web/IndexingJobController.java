package com.cihal.api.indexing.adapter.in.web;

import com.cihal.api.common.dto.ApiResponse;
import com.cihal.api.indexing.adapter.in.web.dto.JobResponse;
import com.cihal.api.indexing.adapter.in.web.dto.StatsResponse;
import com.cihal.api.indexing.adapter.in.web.dto.SubmitJobRequest;
import com.cihal.api.indexing.application.port.in.GetIndexingJobUseCase;
import com.cihal.api.indexing.application.port.in.SubmitIndexingJobUseCase;
import com.cihal.api.indexing.application.port.out.JobProgressPort;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.servlet.mvc.method.annotation.SseEmitter;

import java.io.IOException;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

@RestController
@RequestMapping("/api/admin/indexing")
@RequiredArgsConstructor
public class IndexingJobController {

    private final SubmitIndexingJobUseCase submitJobUseCase;
    private final GetIndexingJobUseCase getJobUseCase;
    private final JobProgressPort jobProgressPort;
    private final Map<String, SseEmitter> emitters = new ConcurrentHashMap<>();

    @PostMapping("/jobs")
    public ResponseEntity<ApiResponse<List<JobResponse>>> submitJobs(@Valid @RequestBody SubmitJobRequest request) {
        var jobInfos = submitJobUseCase.submitBatch(request.youtubeUrls());
        var responses = jobInfos.stream()
                .map(JobResponse::from)
                .toList();
        return ResponseEntity.ok(ApiResponse.success(responses));
    }

    @GetMapping("/jobs/{jobId}")
    public ResponseEntity<ApiResponse<JobResponse>> getJob(@PathVariable String jobId) {
        return getJobUseCase.getByJobId(jobId)
                .map(info -> ResponseEntity.ok(ApiResponse.success(JobResponse.from(info))))
                .orElse(ResponseEntity.notFound().build());
    }

    @GetMapping("/jobs")
    public ResponseEntity<ApiResponse<List<JobResponse>>> getRecentJobs(
            @RequestParam(defaultValue = "20") int limit) {
        var jobs = getJobUseCase.getRecentJobs(limit).stream()
                .map(JobResponse::from)
                .toList();
        return ResponseEntity.ok(ApiResponse.success(jobs));
    }

    @GetMapping("/stats")
    public ResponseEntity<ApiResponse<StatsResponse>> getStats() {
        var stats = getJobUseCase.getStats();
        return ResponseEntity.ok(ApiResponse.success(StatsResponse.from(stats)));
    }

    @GetMapping("/jobs/{jobId}/progress")
    public ResponseEntity<ApiResponse<Map<String, String>>> getJobProgress(@PathVariable String jobId) {
        return jobProgressPort.getJobProgress(jobId)
                .map(progress -> ResponseEntity.ok(ApiResponse.success(progress)))
                .orElse(ResponseEntity.notFound().build());
    }

    @GetMapping(path = "/events", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public SseEmitter streamEvents() {
        String emitterId = java.util.UUID.randomUUID().toString();
        SseEmitter emitter = new SseEmitter(0L);

        emitters.put(emitterId, emitter);

        emitter.onCompletion(() -> emitters.remove(emitterId));
        emitter.onTimeout(() -> emitters.remove(emitterId));
        emitter.onError(e -> emitters.remove(emitterId));

        jobProgressPort.subscribeToEvents((jobId, eventType, data) -> {
            try {
                Map<String, Object> event = Map.of(
                        "jobId", jobId,
                        "type", eventType,
                        "data", data
                );
                emitter.send(SseEmitter.event()
                        .name(eventType)
                        .data(event));
            } catch (IOException e) {
                emitter.completeWithError(e);
            }
        });

        return emitter;
    }
}
