package com.cihal.api.youtube.adapter.out.persistence;

import com.cihal.api.youtube.domain.model.YoutubeVideo;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.Optional;

@Repository
public interface YoutubeVideoJpaRepository extends JpaRepository<YoutubeVideo, Long> {
    
    Optional<YoutubeVideo> findByVideoId(String videoId);

    java.util.List<YoutubeVideo> findByVideoCategory(String videoCategory);
    
    // 타임아웃 방지용 좀비 사냥 (장시간 PROCESSING 머무름 롤백)
    @Modifying
    @Transactional
    @Query("UPDATE YoutubeVideo y SET y.status = 'PENDING', y.updatedAt = :now WHERE y.status = 'RUNNING' AND y.updatedAt < :timeoutThreshold")
    int rollbackZombieJobs(@Param("timeoutThreshold") LocalDateTime timeoutThreshold, @Param("now") LocalDateTime now);
}
