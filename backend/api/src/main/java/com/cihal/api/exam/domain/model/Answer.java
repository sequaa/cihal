package com.cihal.api.exam.domain.model;

import jakarta.persistence.*;
import lombok.*;

import java.time.LocalDateTime;

@Entity
@Table(name = "answers", indexes = {
        @Index(name = "idx_answers_exam_set_id", columnList = "exam_set_id"),
        @Index(name = "idx_answers_user_id", columnList = "userId"),
        @Index(name = "idx_answers_status", columnList = "status")
})
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor(access = AccessLevel.PRIVATE)
@Builder
public class Answer {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "exam_set_id", nullable = false)
    private ExamSet examSet;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "question_id", nullable = false)
    private Question question;

    @Column(nullable = false)
    private Long userId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private AnswerType answerType;

    @Column(columnDefinition = "TEXT")
    private String textContent;

    @Column(length = 500)
    private String audioFileUrl;

    private Float audioDuration;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 20)
    @Builder.Default
    private AnswerStatus status = AnswerStatus.SUBMITTED;

    @Column(nullable = false, updatable = false)
    private LocalDateTime submittedAt;

    private LocalDateTime analyzedAt;

    @Column(length = 100)
    private String evaluationJobId;

    public void setEvaluationJobId(String evaluationJobId) {
        this.evaluationJobId = evaluationJobId;
    }

    @PrePersist
    protected void onCreate() {
        submittedAt = LocalDateTime.now();
        if (status == null) {
            status = AnswerStatus.SUBMITTED;
        }
    }

    public void startAnalysis() {
        this.status = AnswerStatus.ANALYZING;
    }

    public void completeAnalysis() {
        this.status = AnswerStatus.COMPLETED;
        this.analyzedAt = LocalDateTime.now();
    }

    public void failAnalysis() {
        this.status = AnswerStatus.FAILED;
        this.analyzedAt = LocalDateTime.now();
    }

    public boolean isAudioAnswer() {
        return this.answerType == AnswerType.AUDIO;
    }

    public boolean isTextAnswer() {
        return this.answerType == AnswerType.TEXT;
    }
}
