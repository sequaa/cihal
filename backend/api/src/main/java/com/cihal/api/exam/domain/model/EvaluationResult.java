package com.cihal.api.exam.domain.model;

import jakarta.persistence.*;
import lombok.*;

import java.time.LocalDateTime;

@Entity
@Table(name = "evaluation_results")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor(access = AccessLevel.PRIVATE)
@Builder
public class EvaluationResult {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @OneToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "answer_id", nullable = false, unique = true)
    private Answer answer;

    @Column(columnDefinition = "TEXT")
    private String transcript;

    @Column(length = 5)
    private String predictedGrade;

    private Float confidence;

    // Scores (0-100)
    private Float pronunciationScore;
    private Float fluencyScore;
    private Float intonationScore;
    private Float grammarScore;
    private Float vocabularyScore;
    private Float coherenceScore;
    private Float weightedAverage;

    // Fluency details
    private Float wpm;
    private Integer pauseCount;
    private Integer fillerCount;

    // LLM feedback
    @Column(columnDefinition = "TEXT")
    private String feedback;

    @Column(columnDefinition = "TEXT")
    private String strengths;

    @Column(columnDefinition = "TEXT")
    private String weaknesses;

    @Column(nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
    }
}
