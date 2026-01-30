package com.cihal.api.indexing.adapter.out.persistence;

import com.cihal.api.indexing.application.port.out.JobQueuePort;
import lombok.RequiredArgsConstructor;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Component;

import java.util.HashMap;
import java.util.Map;

@Component
@RequiredArgsConstructor
public class RedisJobQueueAdapter implements JobQueuePort {

    private static final String QUEUE_KEY = "indexing:queue:pending";

    private final RedisTemplate<String, Object> redisTemplate;

    @Override
    public void enqueue(String jobId, String youtubeUrl) {
        Map<String, String> jobData = new HashMap<>();
        jobData.put("job_id", jobId);
        jobData.put("youtube_url", youtubeUrl);

        redisTemplate.opsForList().leftPush(QUEUE_KEY, jobData);
    }

    @Override
    public long getQueueSize() {
        Long size = redisTemplate.opsForList().size(QUEUE_KEY);
        return size != null ? size : 0;
    }
}
