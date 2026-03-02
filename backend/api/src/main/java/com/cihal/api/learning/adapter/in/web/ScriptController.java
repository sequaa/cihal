package com.cihal.api.learning.adapter.in.web;

import com.cihal.api.common.dto.ApiResponse;
import com.cihal.api.common.security.CurrentUser;
import com.cihal.api.common.security.FirebaseUserPrincipal;
import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;
import com.cihal.api.learning.adapter.in.web.dto.ScriptRequest;
import com.cihal.api.learning.adapter.in.web.dto.ScriptResponse;
import com.cihal.api.learning.application.port.in.ScriptUseCase;
import com.cihal.api.learning.application.port.in.dto.ScriptInfo;
import com.cihal.api.user.application.port.in.GetUserUseCase;
import com.cihal.api.user.application.port.in.dto.UserInfo;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/v1/scripts")
@RequiredArgsConstructor
public class ScriptController {

    private final ScriptUseCase scriptUseCase;
    private final GetUserUseCase getUserUseCase;

    @PostMapping
    public ResponseEntity<ApiResponse<ScriptResponse>> createScript(
            @CurrentUser FirebaseUserPrincipal principal,
            @Valid @RequestBody ScriptRequest request) {
        UserInfo userInfo = getUserUseCase.getOrCreateUser(
                principal.getUid(),
                principal.getEmail(),
                principal.getName());

        ScriptUseCase.CreateScriptCommand command = new ScriptUseCase.CreateScriptCommand(
                userInfo.getId(),
                request.title(),
                request.content(),
                request.topicCategory(),
                request.topic(),
                request.questionType(),
                request.sourceAnswerId());

        ScriptInfo scriptInfo = scriptUseCase.createScript(command);
        return ResponseEntity.ok(ApiResponse.success(ScriptResponse.from(scriptInfo)));
    }

    @GetMapping
    public ResponseEntity<ApiResponse<List<ScriptResponse>>> getScripts(
            @CurrentUser FirebaseUserPrincipal principal,
            @RequestParam(required = false) TopicCategory category,
            @RequestParam(required = false) String topic,
            @RequestParam(required = false) QuestionType type) {
        UserInfo userInfo = getUserUseCase.getOrCreateUser(
                principal.getUid(),
                principal.getEmail(),
                principal.getName());

        List<ScriptInfo> scriptInfos;
        if (category == null && topic == null && type == null) {
            scriptInfos = scriptUseCase.getScriptsByUser(userInfo.getId());
        } else {
            scriptInfos = scriptUseCase.getScriptsByFilter(userInfo.getId(), category, topic, type);
        }

        List<ScriptResponse> responses = scriptInfos.stream()
                .map(ScriptResponse::from)
                .toList();

        return ResponseEntity.ok(ApiResponse.success(responses));
    }

    @PutMapping("/{scriptId}")
    public ResponseEntity<ApiResponse<ScriptResponse>> updateScript(
            @CurrentUser FirebaseUserPrincipal principal,
            @PathVariable Long scriptId,
            @Valid @RequestBody ScriptRequest request) {
        UserInfo userInfo = getUserUseCase.getOrCreateUser(
                principal.getUid(),
                principal.getEmail(),
                principal.getName());

        ScriptUseCase.UpdateScriptCommand command = new ScriptUseCase.UpdateScriptCommand(
                request.title(),
                request.content());

        ScriptInfo scriptInfo = scriptUseCase.updateScript(scriptId, userInfo.getId(), command);
        return ResponseEntity.ok(ApiResponse.success(ScriptResponse.from(scriptInfo)));
    }

    @DeleteMapping("/{scriptId}")
    public ResponseEntity<ApiResponse<Void>> deleteScript(
            @CurrentUser FirebaseUserPrincipal principal,
            @PathVariable Long scriptId) {
        UserInfo userInfo = getUserUseCase.getOrCreateUser(
                principal.getUid(),
                principal.getEmail(),
                principal.getName());

        scriptUseCase.deleteScript(scriptId, userInfo.getId());
        return ResponseEntity.ok(ApiResponse.success(null));
    }
}
