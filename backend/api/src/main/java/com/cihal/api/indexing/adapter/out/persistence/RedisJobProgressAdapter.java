package com.cihal.api.indexing.adapter.out.persistence;

import com.cihal.api.indexing.application.port.out.JobProgressPort;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.annotation.PostConstruct;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.redis.connection.Message;
import org.springframework.data.redis.connection.MessageListener;
import org.springframework.data.redis.core.RedisTemplate;
import org.springframework.data.redis.listener.ChannelTopic;
import org.springframework.data.redis.listener.RedisMessageListenerContainer;
import org.springframework.stereotype.Component;

import java.util.*;
import java.util.concurrent.CopyOnWriteArrayList;

@Slf4j
@Component
@RequiredArgsConstructor
public class RedisJobProgressAdapter implements JobProgressPort {

    private static final String JOB_HASH_PREFIX = "indexing:job:";
    private static final String RUNNING_SET_KEY = "indexing:running";
    private static final String EVENTS_CHANNEL = "indexing:events";

    private final RedisTemplate<String, Object> redisTemplate;
    private final RedisMessageListenerContainer listenerContainer;
    private final ObjectMapper objectMapper = new ObjectMapper();
    private final List<JobEventListener> eventListeners = new CopyOnWriteArrayList<>();

    @PostConstruct
    public void init() {
        listenerContainer.addMessageListener(createMessageListener(), new ChannelTopic(EVENTS_CHANNEL));
    }

    private MessageListener createMessageListener() {
        return (Message message, byte[] pattern) -> {
            try {
                String body = new String(message.getBody());
                @SuppressWarnings("unchecked")
                Map<String, Object> event = objectMapper.readValue(body, Map.class);

                String jobId = (String) event.get("job_id");
                String eventType = (String) event.get("event");
                @SuppressWarnings("unchecked")
                Map<String, Object> data = (Map<String, Object>) event.getOrDefault("data", Map.of());

                for (JobEventListener listener : eventListeners) {
                    try {
                        listener.onEvent(jobId, eventType, data);
                    } catch (Exception e) {
                        log.error("Error in event listener", e);
                    }
                }
            } catch (Exception e) {
                log.error("Failed to parse Redis event", e);
            }
        };
    }

    @Override
    public Optional<Map<String, String>> getJobProgress(String jobId) {
        Map<Object, Object> entries = redisTemplate.opsForHash().entries(JOB_HASH_PREFIX + jobId);
        if (entries.isEmpty()) {
            return Optional.empty();
        }

        Map<String, String> result = new HashMap<>();
        entries.forEach((k, v) -> result.put(k.toString(), v != null ? v.toString() : null));
        return Optional.of(result);
    }

    @Override
    public Set<String> getRunningJobIds() {
        Set<Object> members = redisTemplate.opsForSet().members(RUNNING_SET_KEY);
        if (members == null) {
            return Set.of();
        }
        Set<String> result = new HashSet<>();
        members.forEach(m -> result.add(m.toString()));
        return result;
    }

    @Override
    public void subscribeToEvents(JobEventListener listener) {
        eventListeners.add(listener);
    }
}
