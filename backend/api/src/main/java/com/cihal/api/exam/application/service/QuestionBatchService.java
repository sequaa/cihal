package com.cihal.api.exam.application.service;

import com.cihal.api.exam.application.port.out.QuestionQueuePort;
import com.cihal.api.exam.application.port.out.QuestionQueuePort.QuestionJob;
import com.cihal.api.exam.application.port.out.QuestionRepository;
import com.cihal.api.exam.domain.model.DifficultyLevel;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.UUID;

@Slf4j
@Service
@RequiredArgsConstructor
public class QuestionBatchService {

    private static final List<String> TOPICS = List.of(
            "여행", "음악", "영화", "운동/헬스", "요리",
            "쇼핑", "기술/인터넷", "집/주거", "직장/학교", "취미",
            "휴가", "카페/레스토랑", "공원", "교통", "날씨",
            "건강", "패션", "반려동물", "친구/가족", "독서"
    );

    private final QuestionRepository questionRepository;
    private final QuestionQueuePort questionQueuePort;

    @Value("${exam.question.min-per-topic:10}")
    private int minQuestionsPerTopic;

    // Scheduled CRAG-based generation based on gap analysis
    public void scheduleQuestionGeneration() {
        log.info("Starting scheduled gap analysis for question generation...");

        int totalJobsEnqueued = 0;

        for (String topic : TOPICS) {
            int currentCount = questionRepository.countByTopic(topic);

            if (currentCount < minQuestionsPerTopic) {
                int needed = minQuestionsPerTopic - currentCount;
                String jobId = UUID.randomUUID().toString();

                questionQueuePort.enqueue(new QuestionJob(
                        jobId,
                        "GENERATION",
                        topic,
                        null, // QuestionType can be dynamic in generator.py
                        null,
                        needed
                ));

                log.info("Enqueued GENERATION job: topic={}, needed={}", topic, needed);
                totalJobsEnqueued++;
            }
        }

        log.info("Gap analysis completed. Jobs enqueued: {}", totalJobsEnqueued);
    }

    public void generateForTopic(String topic, DifficultyLevel level, int count) {
        String jobId = UUID.randomUUID().toString();
        questionQueuePort.enqueue(new QuestionJob(
                jobId,
                "GENERATION",
                topic,
                null,
                null,
                count
        ));
        log.info("Manual GENERATION job enqueued: jobId={}, topic={}, count={}", jobId, topic, count);
    }

    public void enqueueExtractionJob(String videoId, String topic) {
        String jobId = UUID.randomUUID().toString();
        questionQueuePort.enqueue(new QuestionJob(
                jobId,
                "EXTRACTION",
                topic,
                null,
                videoId,
                0 // Count is not strictly needed for extraction as it processes the whole transcript
        ));
        log.info("EXTRACTION job enqueued: jobId={}, videoId={}, topic={}", jobId, videoId, topic);
    }

    public long getQueueSize() {
        return questionQueuePort.getQueueSize();
    }

    public List<String> getConfiguredTopics() {
        return TOPICS;
    }
}
