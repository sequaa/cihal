package com.cihal.api.youtube.adapter.out.persistence;

import com.cihal.api.youtube.domain.model.YoutubeChannel;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.Optional;

@Repository
public interface YoutubeChannelJpaRepository extends JpaRepository<YoutubeChannel, Long> {
    Optional<YoutubeChannel> findByChannelId(String channelId);
    List<YoutubeChannel> findByIsActiveTrue();
}
