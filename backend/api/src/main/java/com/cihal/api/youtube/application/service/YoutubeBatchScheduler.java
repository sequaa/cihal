package com.cihal.api.youtube.application.service;

import com.cihal.api.youtube.application.port.in.dto.YoutubeChannelDto;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.util.List;

@Slf4j
@Service
@RequiredArgsConstructor
public class YoutubeBatchScheduler {

    private final YoutubeChannelService channelService;
    private final StringRedisTemplate redisTemplate;
    private final ObjectMapper objectMapper;

    private static final String CHANNEL_SCRAPING_QUEUE = "channel_scraping:queue:pending";

    // 매일 새벽 3시에 실행 (예시: "0 0 3 * * *")
    // 현재 테스트를 위해 매 5분(300,000ms)마다 실행되도록 지정 (FixedRate 혹은 Cron으로 환경변수화 권장)
    @Scheduled(fixedRate = 300000)
    public void publishActiveChannelsToScrapingQueue() {
        log.info("Starting YoutubeBatchScheduler: Publishing active channels to scraping queue.");
        
        List<YoutubeChannelDto> activeChannels = channelService.getActiveChannels();
        
        if (activeChannels.isEmpty()) {
            log.info("No active channels found to process.");
            return;
        }

        int publishedCount = 0;
        for (YoutubeChannelDto channel : activeChannels) {
            try {
                // 채널 정보를 찾아 Python AI가 해석할 수 있는 JSON 형태로 Redis List(큐)에 Push
                // Python AI는 json.loads() 로 파싱하여 사용
                String payload = objectMapper.writeValueAsString(channel);
                redisTemplate.opsForList().rightPush(CHANNEL_SCRAPING_QUEUE, payload);
                publishedCount++;
                log.debug("Published channel to queue: {}", channel.getHandle());
            } catch (Exception e) {
                log.error("Failed to publish channel (ID: {}) to queue", channel.getChannelId(), e);
            }
        }
        
        log.info("YoutubeBatchScheduler finished. Published {} channels out of {}", publishedCount, activeChannels.size());
    }
}
