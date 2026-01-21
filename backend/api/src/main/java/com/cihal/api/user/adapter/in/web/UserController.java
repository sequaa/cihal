package com.cihal.api.user.adapter.in.web;

import com.cihal.api.common.dto.ApiResponse;
import com.cihal.api.common.security.CurrentUser;
import com.cihal.api.common.security.FirebaseUserPrincipal;
import com.cihal.api.user.adapter.in.web.dto.UserResponse;
import com.cihal.api.user.adapter.in.web.dto.UserUpdateRequest;
import com.cihal.api.user.application.port.in.GetUserUseCase;
import com.cihal.api.user.application.port.in.UpdateUserUseCase;
import com.cihal.api.user.application.port.in.dto.UserInfo;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1/users")
@RequiredArgsConstructor
public class UserController {

    private final GetUserUseCase getUserUseCase;
    private final UpdateUserUseCase updateUserUseCase;

    @GetMapping("/me")
    public ResponseEntity<ApiResponse<UserResponse>> getMe(@CurrentUser FirebaseUserPrincipal principal) {
        UserInfo userInfo = getUserUseCase.getOrCreateUser(
                principal.getUid(),
                principal.getEmail(),
                principal.getName()
        );
        return ResponseEntity.ok(ApiResponse.success(UserResponse.from(userInfo)));
    }

    @PatchMapping("/me")
    public ResponseEntity<ApiResponse<UserResponse>> updateMe(
            @CurrentUser FirebaseUserPrincipal principal,
            @Valid @RequestBody UserUpdateRequest request) {

        UserInfo currentUser = getUserUseCase.getOrCreateUser(
                principal.getUid(),
                principal.getEmail(),
                principal.getName()
        );

        UserInfo updatedUser = updateUserUseCase.updateUser(currentUser.getId(), request.toCommand());
        return ResponseEntity.ok(ApiResponse.success(UserResponse.from(updatedUser)));
    }
}
