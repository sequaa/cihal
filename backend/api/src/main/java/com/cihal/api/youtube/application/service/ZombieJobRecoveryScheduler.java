package com.cihal.api.youtube.application.service;

import com.cihal.api.youtube.adapter.out.persistence.YoutubeVideoJpaRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;

@Slf4j
@Service
@RequiredArgsConstructor
public class ZombieJobRecoveryScheduler {

    private final YoutubeVideoJpaRepository videoRepository;

    // 매 시간 정각에 실행하여 3시간 전까지도 여전히 RUNNING인 작업들을 PENDING으로 복원
    @Scheduled(cron = "0 0 * * * *")
    @Transactional
    public void recoverZombieJobs() {
        log.info("Starting ZombieJobRecoveryScheduler: looking for dead worker jobs...");
        
        LocalDateTime now = LocalDateTime.now();
        // 3시간 타임아웃 기준
        LocalDateTime timeoutThreshold = now.minusHours(3);
        
        int recoveredCount = videoRepository.rollbackZombieJobs(timeoutThreshold, now);
        
        if (recoveredCount > 0) {
            log.warn("Recovered {} zombie jobs back to PENDING status.", recoveredCount);
        } else {
            log.info("No zombie jobs found.");
        }
    }
}
