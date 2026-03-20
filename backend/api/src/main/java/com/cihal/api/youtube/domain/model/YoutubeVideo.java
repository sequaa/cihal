package com.cihal.api.youtube.domain.model;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Entity
@Table(name = "youtube_videos")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class YoutubeVideo {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true)
    private String videoId;

    @Column(nullable = false)
    private String youtubeUrl;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "channel_id")
    private YoutubeChannel channel;

    private String videoTitle;

    private String topicCategory;
    private String targetLevel;
    private String questionType;

    private String videoCategory;
    private String instructor;
    
    @Column(name = "tags")
    private String[] tags;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private JobStatus status;

    private Integer progress;
    private String currentStep;
    
    @Column(columnDefinition = "TEXT")
    private String errorMessage;

    @Column(nullable = false, updatable = false)
    private LocalDateTime createdAt;

    private LocalDateTime startedAt;
    private LocalDateTime completedAt;

    @Column(nullable = false)
    private LocalDateTime updatedAt;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
        updatedAt = LocalDateTime.now();
    }

    @PreUpdate
    protected void onUpdate() {
        updatedAt = LocalDateTime.now();
    }

    @Builder
    public YoutubeVideo(String videoId, String youtubeUrl, YoutubeChannel channel) {
        this.videoId = videoId;
        this.youtubeUrl = youtubeUrl;
        this.channel = channel;
        this.status = JobStatus.PENDING;
        this.progress = 0;
    }

    public void start() {
        this.status = JobStatus.RUNNING;
        this.startedAt = LocalDateTime.now();
    }
}
