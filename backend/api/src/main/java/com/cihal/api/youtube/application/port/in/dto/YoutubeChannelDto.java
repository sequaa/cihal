package com.cihal.api.youtube.application.port.in.dto;

import com.cihal.api.youtube.domain.model.YoutubeChannel;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class YoutubeChannelDto {

    private Long id;
    private String channelId;
    private String handle;
    private String channelName;
    private LocalDateTime lastSyncTime;
    private Boolean isActive;

    @Builder
    public YoutubeChannelDto(Long id, String channelId, String handle, String channelName, LocalDateTime lastSyncTime, Boolean isActive) {
        this.id = id;
        this.channelId = channelId;
        this.handle = handle;
        this.channelName = channelName;
        this.lastSyncTime = lastSyncTime;
        this.isActive = isActive;
    }

    public static YoutubeChannelDto from(YoutubeChannel channel) {
        return YoutubeChannelDto.builder()
                .id(channel.getId())
                .channelId(channel.getChannelId())
                .handle(channel.getHandle())
                .channelName(channel.getChannelName())
                .lastSyncTime(channel.getLastSyncTime())
                .isActive(channel.getIsActive())
                .build();
    }
}
