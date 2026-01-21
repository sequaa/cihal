package com.cihal.api.user.application.port.in.dto;

import lombok.Builder;
import lombok.Getter;

@Getter
@Builder
public class UserUpdateCommand {
    private final String displayName;
    private final String profileImageUrl;
}
