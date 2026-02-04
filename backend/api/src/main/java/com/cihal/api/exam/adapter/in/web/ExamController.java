package com.cihal.api.exam.adapter.in.web;

import com.cihal.api.common.dto.ApiResponse;
import com.cihal.api.common.security.CurrentUser;
import com.cihal.api.common.security.FirebaseUserPrincipal;
import com.cihal.api.exam.adapter.in.web.dto.CreateExamRequest;
import com.cihal.api.exam.adapter.in.web.dto.ExamSetResponse;
import com.cihal.api.exam.application.port.in.ExamUseCase;
import com.cihal.api.exam.application.port.in.dto.ExamSetInfo;
import com.cihal.api.user.application.port.in.GetUserUseCase;
import com.cihal.api.user.application.port.in.dto.UserInfo;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/v1/exams")
@RequiredArgsConstructor
public class ExamController {

    private final ExamUseCase examUseCase;
    private final GetUserUseCase getUserUseCase;

    @PostMapping
    public ResponseEntity<ApiResponse<ExamSetResponse>> createExamSet(
            @CurrentUser FirebaseUserPrincipal principal,
            @Valid @RequestBody CreateExamRequest request
    ) {
        UserInfo userInfo = getUserUseCase.getOrCreateUser(
                principal.getUid(),
                principal.getEmail(),
                principal.getName()
        );

        ExamSetInfo examSetInfo = examUseCase.createExamSet(userInfo.getId(), request.level());
        return ResponseEntity.ok(ApiResponse.success(ExamSetResponse.from(examSetInfo)));
    }

    @GetMapping("/{examId}")
    public ResponseEntity<ApiResponse<ExamSetResponse>> getExamSet(
            @PathVariable Long examId
    ) {
        ExamSetInfo examSetInfo = examUseCase.getExamSet(examId);
        return ResponseEntity.ok(ApiResponse.success(ExamSetResponse.from(examSetInfo)));
    }

    @GetMapping
    public ResponseEntity<ApiResponse<List<ExamSetResponse>>> getMyExamSets(
            @CurrentUser FirebaseUserPrincipal principal
    ) {
        UserInfo userInfo = getUserUseCase.getOrCreateUser(
                principal.getUid(),
                principal.getEmail(),
                principal.getName()
        );

        List<ExamSetResponse> examSets = examUseCase.getExamSetsByUser(userInfo.getId())
                .stream()
                .map(ExamSetResponse::from)
                .toList();

        return ResponseEntity.ok(ApiResponse.success(examSets));
    }

    @PostMapping("/{examId}/complete")
    public ResponseEntity<ApiResponse<Void>> completeExamSet(
            @PathVariable Long examId
    ) {
        examUseCase.completeExamSet(examId);
        return ResponseEntity.ok(ApiResponse.success(null));
    }
}
