package com.cihal.api.exam.adapter.in.web;

import com.cihal.api.common.dto.ApiResponse;
import com.cihal.api.common.security.CurrentUser;
import com.cihal.api.common.security.FirebaseUserPrincipal;
import com.cihal.api.exam.adapter.in.web.dto.AnswerResponse;
import com.cihal.api.exam.adapter.in.web.dto.EvaluationResultResponse;
import com.cihal.api.exam.adapter.in.web.dto.ScriptTemplateResponse;
import com.cihal.api.exam.adapter.in.web.dto.SubmitTextAnswerRequest;
import com.cihal.api.exam.application.port.in.AnswerUseCase;
import com.cihal.api.exam.application.port.in.dto.AnswerInfo;
import com.cihal.api.exam.application.port.in.dto.EvaluationInfo;
import com.cihal.api.user.application.port.in.GetUserUseCase;
import com.cihal.api.user.application.port.in.dto.UserInfo;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.util.List;

@Slf4j
@RestController
@RequestMapping("/api/v1")
@RequiredArgsConstructor
public class AnswerController {

        private final AnswerUseCase answerUseCase;
        private final GetUserUseCase getUserUseCase;

        @PostMapping("/exams/{examId}/answers")
        public ResponseEntity<ApiResponse<AnswerResponse>> submitTextAnswer(
                        @CurrentUser FirebaseUserPrincipal principal,
                        @PathVariable Long examId,
                        @Valid @RequestBody SubmitTextAnswerRequest request) {
                UserInfo userInfo = getUser(principal);

                AnswerInfo answerInfo = answerUseCase.submitTextAnswer(
                                userInfo.getId(),
                                examId,
                                request.questionId(),
                                request.textContent());

                answerUseCase.requestEvaluation(answerInfo.id());

                return ResponseEntity.ok(ApiResponse.success(AnswerResponse.from(answerInfo)));
        }

        @PostMapping(value = "/exams/{examId}/answers/audio", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
        public ResponseEntity<ApiResponse<AnswerResponse>> submitAudioAnswer(
                        @CurrentUser FirebaseUserPrincipal principal,
                        @PathVariable Long examId,
                        @RequestParam("questionId") Long questionId,
                        @RequestParam("audio") MultipartFile audioFile) throws IOException {
                UserInfo userInfo = getUser(principal);

                AnswerInfo answerInfo = answerUseCase.submitAudioAnswer(
                                userInfo.getId(),
                                examId,
                                questionId,
                                audioFile.getInputStream(),
                                audioFile.getContentType(),
                                audioFile.getSize());

                answerUseCase.requestEvaluation(answerInfo.id());

                return ResponseEntity.ok(ApiResponse.success(AnswerResponse.from(answerInfo)));
        }

        @GetMapping("/exams/{examId}/answers")
        public ResponseEntity<ApiResponse<List<AnswerResponse>>> getAnswersByExam(
                        @PathVariable Long examId) {
                List<AnswerResponse> answers = answerUseCase.getAnswersByExamSet(examId).stream()
                                .map(AnswerResponse::from)
                                .toList();

                return ResponseEntity.ok(ApiResponse.success(answers));
        }

        @GetMapping("/answers/{answerId}")
        public ResponseEntity<ApiResponse<AnswerResponse>> getAnswer(
                        @PathVariable Long answerId) {
                AnswerInfo answerInfo = answerUseCase.getAnswer(answerId);
                return ResponseEntity.ok(ApiResponse.success(AnswerResponse.from(answerInfo)));
        }

        @GetMapping("/answers/{answerId}/status")
        public ResponseEntity<ApiResponse<AnswerResponse>> getAnswerStatus(
                        @PathVariable Long answerId) {
                AnswerInfo answerInfo = answerUseCase.getAnswer(answerId);
                return ResponseEntity.ok(ApiResponse.success(AnswerResponse.from(answerInfo)));
        }

        @GetMapping("/answers/{answerId}/evaluation")
        public ResponseEntity<ApiResponse<EvaluationResultResponse>> getEvaluation(
                        @PathVariable Long answerId) {
                EvaluationInfo evaluationInfo = answerUseCase.getEvaluation(answerId);
                return ResponseEntity.ok(ApiResponse.success(EvaluationResultResponse.from(evaluationInfo)));
        }

        @PostMapping("/answers/{answerId}/evaluate")
        public ResponseEntity<ApiResponse<Void>> requestEvaluation(
                        @PathVariable Long answerId) {
                answerUseCase.requestEvaluation(answerId);
                return ResponseEntity.accepted().body(ApiResponse.success(null));
        }

        @GetMapping("/answers/{answerId}/script-template")
        public ResponseEntity<ApiResponse<ScriptTemplateResponse>> getScriptTemplate(
                        @PathVariable Long answerId) {
                var info = answerUseCase.getScriptTemplate(answerId);
                return ResponseEntity.ok(ApiResponse.success(ScriptTemplateResponse.from(info)));
        }

        private UserInfo getUser(FirebaseUserPrincipal principal) {
                return getUserUseCase.getOrCreateUser(
                                principal.getUid(),
                                principal.getEmail(),
                                principal.getName());
        }
}
