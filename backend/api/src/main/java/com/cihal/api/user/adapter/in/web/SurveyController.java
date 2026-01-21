package com.cihal.api.user.adapter.in.web;

import com.cihal.api.common.dto.ApiResponse;
import com.cihal.api.common.security.CurrentUser;
import com.cihal.api.common.security.FirebaseUserPrincipal;
import com.cihal.api.user.adapter.in.web.dto.SurveyRequest;
import com.cihal.api.user.adapter.in.web.dto.SurveyResponse;
import com.cihal.api.user.application.port.in.GetSurveyUseCase;
import com.cihal.api.user.application.port.in.GetUserUseCase;
import com.cihal.api.user.application.port.in.SaveSurveyUseCase;
import com.cihal.api.user.application.port.in.dto.SurveyInfo;
import com.cihal.api.user.application.port.in.dto.UserInfo;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Optional;

@RestController
@RequestMapping("/api/v1/users/me/survey")
@RequiredArgsConstructor
public class SurveyController {

    private final GetUserUseCase getUserUseCase;
    private final SaveSurveyUseCase saveSurveyUseCase;
    private final GetSurveyUseCase getSurveyUseCase;

    @GetMapping
    public ResponseEntity<ApiResponse<SurveyResponse>> getSurvey(@CurrentUser FirebaseUserPrincipal principal) {
        UserInfo userInfo = getUserUseCase.getOrCreateUser(
                principal.getUid(),
                principal.getEmail(),
                principal.getName()
        );

        Optional<SurveyInfo> surveyInfo = getSurveyUseCase.getSurvey(userInfo.getId());

        return surveyInfo
                .map(info -> ResponseEntity.ok(ApiResponse.success(SurveyResponse.from(info))))
                .orElseGet(() -> ResponseEntity.ok(ApiResponse.success(null)));
    }

    @PostMapping
    public ResponseEntity<ApiResponse<SurveyResponse>> createSurvey(
            @CurrentUser FirebaseUserPrincipal principal,
            @Valid @RequestBody SurveyRequest request) {

        UserInfo userInfo = getUserUseCase.getOrCreateUser(
                principal.getUid(),
                principal.getEmail(),
                principal.getName()
        );

        SurveyInfo surveyInfo = saveSurveyUseCase.saveSurvey(userInfo.getId(), request.toCommand());
        return ResponseEntity.ok(ApiResponse.success(SurveyResponse.from(surveyInfo)));
    }

    @PutMapping
    public ResponseEntity<ApiResponse<SurveyResponse>> updateSurvey(
            @CurrentUser FirebaseUserPrincipal principal,
            @Valid @RequestBody SurveyRequest request) {

        UserInfo userInfo = getUserUseCase.getOrCreateUser(
                principal.getUid(),
                principal.getEmail(),
                principal.getName()
        );

        SurveyInfo surveyInfo = saveSurveyUseCase.saveSurvey(userInfo.getId(), request.toCommand());
        return ResponseEntity.ok(ApiResponse.success(SurveyResponse.from(surveyInfo)));
    }
}
