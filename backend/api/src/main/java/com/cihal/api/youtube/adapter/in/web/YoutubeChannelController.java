package com.cihal.api.youtube.adapter.in.web;

import com.cihal.api.youtube.application.port.in.dto.CreateChannelRequest;
import com.cihal.api.youtube.application.port.in.dto.YoutubeChannelDto;
import com.cihal.api.youtube.application.service.YoutubeChannelService;
import jakarta.validation.Valid;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/v1/admin/youtube-channels")
@RequiredArgsConstructor
public class YoutubeChannelController {

    private final YoutubeChannelService channelService;

    @PostMapping
    public ResponseEntity<YoutubeChannelDto> createChannel(@RequestBody @Valid CreateChannelRequest request) {
        return ResponseEntity.ok(channelService.createChannel(request));
    }

    @GetMapping
    public ResponseEntity<List<YoutubeChannelDto>> getAllChannels() {
        return ResponseEntity.ok(channelService.getAllChannels());
    }

    @PatchMapping("/{id}/status")
    public ResponseEntity<YoutubeChannelDto> updateChannelStatus(
            @PathVariable Long id,
            @RequestParam boolean isActive) {
        return ResponseEntity.ok(channelService.updateChannelStatus(id, isActive));
    }
}
