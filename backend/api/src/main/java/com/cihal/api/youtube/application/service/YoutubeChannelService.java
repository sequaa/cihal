package com.cihal.api.youtube.application.service;

import com.cihal.api.youtube.adapter.out.persistence.YoutubeChannelJpaRepository;
import com.cihal.api.youtube.application.port.in.dto.CreateChannelRequest;
import com.cihal.api.youtube.application.port.in.dto.YoutubeChannelDto;
import com.cihal.api.youtube.domain.model.YoutubeChannel;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class YoutubeChannelService {

    private final YoutubeChannelJpaRepository channelRepository;

    @Transactional
    public YoutubeChannelDto createChannel(CreateChannelRequest request) {
        if (channelRepository.findByChannelId(request.getChannelId()).isPresent()) {
            throw new IllegalArgumentException("이미 등록된 채널입니다.");
        }

        YoutubeChannel channel = YoutubeChannel.builder()
                .channelId(request.getChannelId())
                .handle(request.getHandle())
                .channelName(request.getChannelName())
                .build();

        return YoutubeChannelDto.from(channelRepository.save(channel));
    }

    public List<YoutubeChannelDto> getAllChannels() {
        return channelRepository.findAll().stream()
                .map(YoutubeChannelDto::from)
                .collect(Collectors.toList());
    }
    
    public List<YoutubeChannelDto> getActiveChannels() {
        return channelRepository.findByIsActiveTrue().stream()
                .map(YoutubeChannelDto::from)
                .collect(Collectors.toList());
    }

    @Transactional
    public YoutubeChannelDto updateChannelStatus(Long id, boolean isActive) {
        YoutubeChannel channel = channelRepository.findById(id)
                .orElseThrow(() -> new IllegalArgumentException("채널을 찾을 수 없습니다."));

        if (isActive) {
            channel.activate();
        } else {
            channel.deactivate();
        }

        return YoutubeChannelDto.from(channel);
    }
}
