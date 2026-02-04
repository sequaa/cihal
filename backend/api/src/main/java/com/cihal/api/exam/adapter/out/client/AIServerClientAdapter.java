package com.cihal.api.exam.adapter.out.client;

import com.cihal.api.exam.application.port.out.AIServerClient;
import com.cihal.api.exam.domain.model.DifficultyLevel;
import com.cihal.api.exam.domain.model.QuestionType;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.reactive.function.client.WebClientResponseException;

import java.time.Duration;
import java.util.List;
import java.util.Map;

@Slf4j
@Component
public class AIServerClientAdapter implements AIServerClient {

    private final WebClient webClient;
    private final Duration timeout;

    public AIServerClientAdapter(
            @Value("${ai.server.url:http://localhost:8000}") String aiServerUrl,
            @Value("${ai.server.timeout:60}") int timeoutSeconds
    ) {
        this.webClient = WebClient.builder()
                .baseUrl(aiServerUrl)
                .build();
        this.timeout = Duration.ofSeconds(timeoutSeconds);
    }

    @Override
    public GeneratedQuestionDto generateQuestion(String topic, DifficultyLevel level, QuestionType type) {
        log.info("Requesting question generation: topic={}, level={}, type={}",
                topic, level.getValue(), type.getValue());

        try {
            Map<String, Object> request = Map.of(
                    "topic", topic,
                    "difficulty_level", level.getValue(),
                    "question_type", type.getValue()
            );

            return webClient.post()
                    .uri("/api/v1/questions/generate")
                    .bodyValue(request)
                    .retrieve()
                    .bodyToMono(GeneratedQuestionDto.class)
                    .timeout(timeout)
                    .block();
        } catch (WebClientResponseException e) {
            log.error("AI server error: status={}, body={}", e.getStatusCode(), e.getResponseBodyAsString());
            throw new RuntimeException("Failed to generate question from AI server", e);
        } catch (Exception e) {
            log.error("Failed to connect to AI server", e);
            throw new RuntimeException("Failed to connect to AI server", e);
        }
    }

    @Override
    public List<GeneratedQuestionDto> generateBatch(String topic, DifficultyLevel level, int count) {
        log.info("Requesting batch question generation: topic={}, level={}, count={}",
                topic, level.getValue(), count);

        try {
            Map<String, Object> request = Map.of(
                    "topic", topic,
                    "difficulty_level", level.getValue(),
                    "count", count
            );

            return webClient.post()
                    .uri("/api/v1/questions/generate/batch")
                    .bodyValue(request)
                    .retrieve()
                    .bodyToMono(new ParameterizedTypeReference<List<GeneratedQuestionDto>>() {})
                    .timeout(timeout.multipliedBy(count))
                    .block();
        } catch (WebClientResponseException e) {
            log.error("AI server error: status={}, body={}", e.getStatusCode(), e.getResponseBodyAsString());
            throw new RuntimeException("Failed to generate batch questions from AI server", e);
        } catch (Exception e) {
            log.error("Failed to connect to AI server", e);
            throw new RuntimeException("Failed to connect to AI server", e);
        }
    }
}
