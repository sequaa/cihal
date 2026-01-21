package com.cihal.api.user.adapter.in.web.dto;

import com.cihal.api.user.application.port.in.dto.UserInfo;
import lombok.Builder;
import lombok.Getter;

import java.time.LocalDateTime;

@Getter
@Builder
public class UserResponse {
    private final Long id;
    private final String email;
    private final String displayName;
    private final String profileImageUrl;
    private final LocalDateTime createdAt;
    private final LocalDateTime updatedAt;

    public static UserResponse from(UserInfo userInfo) {
        return UserResponse.builder()
                .id(userInfo.getId())
                .email(userInfo.getEmail())
                .displayName(userInfo.getDisplayName())
                .profileImageUrl(userInfo.getProfileImageUrl())
                .createdAt(userInfo.getCreatedAt())
                .updatedAt(userInfo.getUpdatedAt())
                .build();
    }
}
