package com.cihal.api.exam.adapter.out.client;

import com.cihal.api.exam.application.port.out.AIServerClient;
import com.cihal.api.exam.application.port.out.SpeechEvaluationPort;
import com.cihal.api.exam.domain.model.DifficultyLevel;
import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;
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
public class AIServerClientAdapter implements AIServerClient, SpeechEvaluationPort {

    private final WebClient webClient;
    private final Duration timeout;
    private final Duration evaluationTimeout;

    public AIServerClientAdapter(
            @Value("${ai.server.url:http://localhost:8000}") String aiServerUrl,
            @Value("${ai.server.timeout:60}") int timeoutSeconds) {
        this.webClient = WebClient.builder()
                .baseUrl(aiServerUrl)
                .build();
        this.timeout = Duration.ofSeconds(timeoutSeconds);
        this.evaluationTimeout = Duration.ofSeconds(timeoutSeconds * 3);
    }

    @Override
    public GeneratedQuestionDto generateQuestion(String topic, TopicCategory category, DifficultyLevel level,
            QuestionType type) {
        log.info("Requesting question generation: topic={}, category={}, level={}, type={}",
                topic, category.getValue(), level.getValue(), type.getValue());

        try {
            Map<String, Object> request = Map.of(
                    "topic", topic,
                    "topic_category", category.getValue(),
                    "difficulty_level", level.getValue(),
                    "question_type", type.getValue());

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
                    "count", count);

            return webClient.post()
                    .uri("/api/v1/questions/generate/batch")
                    .bodyValue(request)
                    .retrieve()
                    .bodyToMono(new ParameterizedTypeReference<List<GeneratedQuestionDto>>() {
                    })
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

    @Override
    public EvaluationResultDto evaluateAudio(AudioEvaluationRequest request) {
        log.info("Requesting audio evaluation: questionType={}, level={}",
                request.questionType(), request.difficultyLevel());

        try {
            Map<String, Object> requestBody = Map.of(
                    "audio_url", request.audioUrl(),
                    "question_text", request.questionText(),
                    "question_type", request.questionType(),
                    "difficulty_level", request.difficultyLevel());

            return webClient.post()
                    .uri("/api/v1/evaluate/audio")
                    .bodyValue(requestBody)
                    .retrieve()
                    .bodyToMono(EvaluationResultDto.class)
                    .timeout(evaluationTimeout)
                    .block();
        } catch (WebClientResponseException e) {
            log.error("AI server error during audio evaluation: status={}, body={}",
                    e.getStatusCode(), e.getResponseBodyAsString());
            throw new RuntimeException("Failed to evaluate audio response", e);
        } catch (Exception e) {
            log.error("Failed to connect to AI server for audio evaluation", e);
            throw new RuntimeException("Failed to connect to AI server", e);
        }
    }

    @Override
    public EvaluationResultDto evaluateText(TextEvaluationRequest request) {
        log.info("Requesting text evaluation: questionType={}, level={}",
                request.questionType(), request.difficultyLevel());

        try {
            Map<String, Object> requestBody = Map.of(
                    "text_content", request.textContent(),
                    "question_text", request.questionText(),
                    "question_type", request.questionType(),
                    "difficulty_level", request.difficultyLevel());

            return webClient.post()
                    .uri("/api/v1/evaluate/text")
                    .bodyValue(requestBody)
                    .retrieve()
                    .bodyToMono(EvaluationResultDto.class)
                    .timeout(evaluationTimeout)
                    .block();
        } catch (WebClientResponseException e) {
            log.error("AI server error during text evaluation: status={}, body={}",
                    e.getStatusCode(), e.getResponseBodyAsString());
            throw new RuntimeException("Failed to evaluate text response", e);
        } catch (Exception e) {
            log.error("Failed to connect to AI server for text evaluation", e);
            throw new RuntimeException("Failed to connect to AI server", e);
        }
    }
}
