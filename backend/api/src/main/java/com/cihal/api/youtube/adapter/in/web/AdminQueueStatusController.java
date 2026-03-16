package com.cihal.api.youtube.adapter.in.web;

import lombok.RequiredArgsConstructor;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
@RequestMapping("/api/v1/admin/queue-status")
@RequiredArgsConstructor
public class AdminQueueStatusController {

    private final StringRedisTemplate redisTemplate;
    
    private static final String CHANNEL_SCRAPING_QUEUE = "channel_scraping:queue:pending";
    private static final String INDEXING_QUEUE = "indexing:queue:pending";
    private static final String QUESTION_QUEUE = "question:queue:pending";
    private static final String EVALUATION_QUEUE = "evaluation:queue:pending";

    @GetMapping
    public ResponseEntity<Map<String, Object>> getQueueStatus() {
        long channelSize = getListSize(CHANNEL_SCRAPING_QUEUE);
        long indexingSize = getListSize(INDEXING_QUEUE);
        long questionSize = getListSize(QUESTION_QUEUE);
        long evaluationSize = getListSize(EVALUATION_QUEUE);
        
        long totalPendingSize = channelSize + indexingSize + questionSize + evaluationSize;
        String workerState = totalPendingSize > 0 ? "PROCESSING" : "IDLE";
        
        Map<String, Object> response = Map.of(
            "workerState", workerState,
            "totalPending", totalPendingSize,
            "details", Map.of(
                "channel", channelSize,
                "indexing", indexingSize,
                "question", questionSize,
                "evaluation", evaluationSize
            )
        );
        
        return ResponseEntity.ok(response);
    }

    private long getListSize(String key) {
        Long size = redisTemplate.opsForList().size(key);
        return size != null ? size : 0L;
    }
}
