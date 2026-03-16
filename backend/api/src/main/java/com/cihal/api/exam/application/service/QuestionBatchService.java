package com.cihal.api.exam.application.service;

import com.cihal.api.exam.application.port.out.QuestionQueuePort;
import com.cihal.api.exam.application.port.out.QuestionQueuePort.QuestionGenerationJob;
import com.cihal.api.exam.application.port.out.QuestionRepository;
import com.cihal.api.exam.domain.model.DifficultyLevel;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.scheduling.annotation.Scheduled;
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

    // @Scheduled(cron = "${exam.question.generation.cron:0 0 3 * * ?}")
    public void scheduleQuestionGeneration() {
        log.info("Starting scheduled question generation check...");

        int totalJobsEnqueued = 0;

        for (String topic : TOPICS) {
            for (DifficultyLevel level : DifficultyLevel.values()) {
                int currentCount = questionRepository.countByTopicAndDifficultyLevel(topic, level);

                if (currentCount < minQuestionsPerTopic) {
                    int needed = minQuestionsPerTopic - currentCount;
                    String jobId = UUID.randomUUID().toString();

                    questionQueuePort.enqueue(new QuestionGenerationJob(
                            jobId, topic, level, needed
                    ));

                    log.info("Enqueued generation job: topic={}, level={}, needed={}",
                            topic, level, needed);
                    totalJobsEnqueued++;
                }
            }
        }

        log.info("Question generation check completed. Jobs enqueued: {}", totalJobsEnqueued);
    }

    public void generateForTopic(String topic, DifficultyLevel level, int count) {
        String jobId = UUID.randomUUID().toString();
        questionQueuePort.enqueue(new QuestionGenerationJob(jobId, topic, level, count));
        log.info("Manual generation job enqueued: jobId={}, topic={}, level={}, count={}",
                jobId, topic, level, count);
    }

    public long getQueueSize() {
        return questionQueuePort.getQueueSize();
    }

    public List<String> getConfiguredTopics() {
        return TOPICS;
    }
}
