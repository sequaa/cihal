package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.application.port.out.QuestionQueuePort;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Component;

import java.util.HashMap;
import java.util.Map;

@Slf4j
@Component
@RequiredArgsConstructor
public class RedisQuestionQueueAdapter implements QuestionQueuePort {

    private static final String QUEUE_KEY = "question:queue:pending";

    private final RedisTemplate<String, Object> redisTemplate;

    @Override
    public void enqueue(QuestionJob job) {
        Map<String, Object> jobData = new HashMap<>();
        jobData.put("job_id", job.jobId());
        jobData.put("job_type", job.jobType());
        if (job.topic() != null) jobData.put("topic", job.topic());
        if (job.questionType() != null) jobData.put("question_type", job.questionType().getValue());
        if (job.videoId() != null) jobData.put("video_id", job.videoId());
        jobData.put("count", job.count());

        redisTemplate.opsForList().leftPush(QUEUE_KEY, jobData);
        log.info("Enqueued question job: jobId={}, type={}, topic={}, count={}",
                job.jobId(), job.jobType(), job.topic(), job.count());
    }

    @Override
    public long getQueueSize() {
        Long size = redisTemplate.opsForList().size(QUEUE_KEY);
        return size != null ? size : 0;
    }
}
