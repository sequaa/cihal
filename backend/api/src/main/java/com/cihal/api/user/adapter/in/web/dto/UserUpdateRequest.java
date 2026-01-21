package com.cihal.api.user.adapter.in.web.dto;

import com.cihal.api.user.application.port.in.dto.UserUpdateCommand;
import jakarta.validation.constraints.Size;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Getter
@NoArgsConstructor
public class UserUpdateRequest {

    @Size(max = 100, message = "Display name must be less than 100 characters")
    private String displayName;

    @Size(max = 500, message = "Profile image URL must be less than 500 characters")
    private String profileImageUrl;

    public UserUpdateCommand toCommand() {
        return UserUpdateCommand.builder()
                .displayName(displayName)
                .profileImageUrl(profileImageUrl)
                .build();
    }
}
