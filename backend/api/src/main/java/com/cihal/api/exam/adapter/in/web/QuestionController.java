package com.cihal.api.exam.adapter.in.web;

import com.cihal.api.common.dto.ApiResponse;
import com.cihal.api.exam.adapter.in.web.dto.QuestionResponse;
import com.cihal.api.exam.application.port.in.QuestionUseCase;
import com.cihal.api.exam.application.service.QuestionBatchService;
import com.cihal.api.exam.domain.model.DifficultyLevel;
import com.cihal.api.exam.domain.model.QuestionType;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/questions")
@RequiredArgsConstructor
public class QuestionController {

    private final QuestionUseCase questionUseCase;
    private final QuestionBatchService questionBatchService;

    @GetMapping("/{questionId}")
    public ResponseEntity<ApiResponse<QuestionResponse>> getQuestion(
            @PathVariable Long questionId
    ) {
        var questionInfo = questionUseCase.getQuestion(questionId);
        return ResponseEntity.ok(ApiResponse.success(QuestionResponse.from(questionInfo)));
    }

    @GetMapping
    public ResponseEntity<ApiResponse<List<QuestionResponse>>> getQuestions(
            @RequestParam String topic,
            @RequestParam DifficultyLevel level,
            @RequestParam(defaultValue = "5") int count
    ) {
        var questions = questionUseCase.getRandomQuestions(topic, level, count)
                .stream()
                .map(QuestionResponse::from)
                .toList();

        return ResponseEntity.ok(ApiResponse.success(questions));
    }

    @GetMapping("/by-type")
    public ResponseEntity<ApiResponse<List<QuestionResponse>>> getQuestionsByType(
            @RequestParam QuestionType type,
            @RequestParam DifficultyLevel level,
            @RequestParam(defaultValue = "5") int count
    ) {
        var questions = questionUseCase.getRandomQuestionsByType(type, level, count)
                .stream()
                .map(QuestionResponse::from)
                .toList();

        return ResponseEntity.ok(ApiResponse.success(questions));
    }

    @GetMapping("/topics")
    public ResponseEntity<ApiResponse<List<String>>> getAvailableTopics() {
        return ResponseEntity.ok(ApiResponse.success(questionUseCase.getAvailableTopics()));
    }

    @GetMapping("/stats")
    public ResponseEntity<ApiResponse<Map<String, Object>>> getQuestionStats(
            @RequestParam String topic,
            @RequestParam DifficultyLevel level
    ) {
        int count = questionUseCase.getQuestionCount(topic, level);
        return ResponseEntity.ok(ApiResponse.success(Map.of(
                "topic", topic,
                "level", level,
                "count", count
        )));
    }

    @PostMapping("/generate")
    public ResponseEntity<ApiResponse<Void>> triggerQuestionGeneration(
            @RequestParam String topic,
            @RequestParam DifficultyLevel level,
            @RequestParam(defaultValue = "5") int count
    ) {
        questionBatchService.generateForTopic(topic, level, count);
        return ResponseEntity.ok(ApiResponse.success(null));
    }

    @GetMapping("/queue/size")
    public ResponseEntity<ApiResponse<Map<String, Long>>> getQueueSize() {
        return ResponseEntity.ok(ApiResponse.success(Map.of(
                "queueSize", questionBatchService.getQueueSize()
        )));
    }
}
