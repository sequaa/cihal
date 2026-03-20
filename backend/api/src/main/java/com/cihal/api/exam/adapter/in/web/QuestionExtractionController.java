package com.cihal.api.exam.adapter.in.web;

import com.cihal.api.common.dto.ApiResponse;
import com.cihal.api.exam.application.service.QuestionBatchService;
import com.cihal.api.youtube.adapter.out.persistence.YoutubeVideoJpaRepository;
import com.cihal.api.youtube.domain.model.YoutubeVideo;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

@Slf4j
@RestController
@RequestMapping("/api/v1/admin/questions")
@RequiredArgsConstructor
public class QuestionExtractionController {

    private final QuestionBatchService questionBatchService;
    private final YoutubeVideoJpaRepository videoRepository;

    @PostMapping("/extract-mock-exams")
    public ResponseEntity<ApiResponse<Map<String, Object>>> extractMockExams() {
        log.info("Request to extract questions from all MOCK_EXAM videos");
        
        List<YoutubeVideo> mockExams = videoRepository.findByVideoCategory("MOCK_EXAM");
        
        int enqueuedCount = 0;
        for (YoutubeVideo video : mockExams) {
            String topic = video.getTopicCategory() != null ? video.getTopicCategory() : "MOCK_EXAM";
            questionBatchService.enqueueExtractionJob(video.getVideoId(), topic);
            enqueuedCount++;
        }
        
        log.info("Enqueued {} EXTRACTION jobs from MOCK_EXAM videos", enqueuedCount);
        
        return ResponseEntity.ok(ApiResponse.success(Map.of(
                "status", "JOBS_ENQUEUED",
                "enqueuedCount", enqueuedCount
        )));
    }
}
