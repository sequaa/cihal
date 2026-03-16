package com.cihal.api.youtube.application.port.in.dto;

import jakarta.validation.constraints.NotBlank;
import lombok.Getter;
import lombok.NoArgsConstructor;

@Getter
@NoArgsConstructor
public class CreateChannelRequest {
    
    @NotBlank(message = "채널 ID는 필수입니다 (예: UC...)")
    private String channelId;
    
    @NotBlank(message = "채널 핸들은 필수입니다 (예: @OpicNojam)")
    private String handle;
    
    private String channelName;
}
