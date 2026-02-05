package com.cihal.api.exam.adapter.out.persistence;

import com.cihal.api.exam.application.port.out.EvaluationQueuePort;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.stereotype.Component;

import java.util.HashMap;
import java.util.Map;

@Slf4j
@Component
@RequiredArgsConstructor
public class RedisEvaluationQueueAdapter implements EvaluationQueuePort {

    private static final String QUEUE_KEY = "evaluation:queue:pending";
    private static final String RESULT_KEY_PREFIX = "evaluation:results:";

    private final RedisTemplate<String, Object> redisTemplate;

    @Override
    public void enqueue(EvaluationJob job) {
        Map<String, Object> jobData = new HashMap<>();
        jobData.put("job_id", job.jobId());
        jobData.put("answer_id", job.answerId());
        jobData.put("answer_type", job.answerType());

        if (job.audioUrl() != null) {
            jobData.put("audio_url", job.audioUrl());
        }
        if (job.textContent() != null) {
            jobData.put("text_content", job.textContent());
        }

        jobData.put("question_text", job.questionText());
        jobData.put("question_type", job.questionType());
        jobData.put("difficulty_level", job.difficultyLevel());

        redisTemplate.opsForList().leftPush(QUEUE_KEY, jobData);
        log.info("Enqueued evaluation job: jobId={}, answerId={}, type={}",
                job.jobId(), job.answerId(), job.answerType());
    }

    @Override
    public EvaluationJobResult pollResult(String jobId) {
        String resultKey = RESULT_KEY_PREFIX + jobId;

        Map<Object, Object> entries = redisTemplate.opsForHash().entries(resultKey);
        if (entries == null || entries.isEmpty()) {
            return null;
        }

        String status = getString(entries, "status");
        if (status == null) {
            return null;
        }

        return new EvaluationJobResult(
                status,
                getString(entries, "error"),
                getString(entries, "transcript"),
                getString(entries, "predicted_grade"),
                getFloat(entries, "confidence"),
                getFloat(entries, "pronunciation_score"),
                getFloat(entries, "fluency_score"),
                getFloat(entries, "intonation_score"),
                getFloat(entries, "grammar_score"),
                getFloat(entries, "content_score"),
                getFloat(entries, "structure_score"),
                getFloat(entries, "weighted_average"),
                getFloat(entries, "wpm"),
                getInteger(entries, "pause_count"),
                getInteger(entries, "filler_count"),
                getString(entries, "feedback"),
                getString(entries, "strengths"),
                getString(entries, "weaknesses")
        );
    }

    private String getString(Map<Object, Object> map, String key) {
        Object value = map.get(key);
        return value != null ? value.toString() : null;
    }

    private Float getFloat(Map<Object, Object> map, String key) {
        Object value = map.get(key);
        if (value == null) return null;
        try {
            return Float.parseFloat(value.toString());
        } catch (NumberFormatException e) {
            return null;
        }
    }

    private Integer getInteger(Map<Object, Object> map, String key) {
        Object value = map.get(key);
        if (value == null) return null;
        try {
            return (int) Float.parseFloat(value.toString());
        } catch (NumberFormatException e) {
            return null;
        }
    }
}
