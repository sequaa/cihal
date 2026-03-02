package com.cihal.api.exam.domain.model;

import jakarta.persistence.*;
import lombok.*;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@Entity
@Table(name = "questions", indexes = {
        @Index(name = "idx_questions_topic_type_level", columnList = "topic, questionType, difficultyLevel")
})
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor(access = AccessLevel.PRIVATE)
@Builder
public class Question {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, columnDefinition = "TEXT")
    private String questionText;

    @Column(columnDefinition = "TEXT")
    private String questionTextKo;

    @Column(nullable = false, length = 50)
    private String topic;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 20)
    private TopicCategory topicCategory;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 30)
    private QuestionType questionType;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private DifficultyLevel difficultyLevel;

    @ElementCollection(fetch = FetchType.LAZY)
    @CollectionTable(name = "question_follow_ups", joinColumns = @JoinColumn(name = "question_id"))
    @Column(name = "follow_up", columnDefinition = "TEXT")
    @Builder.Default
    private List<String> followUpQuestions = new ArrayList<>();

    @ElementCollection(fetch = FetchType.LAZY)
    @CollectionTable(name = "question_key_expressions", joinColumns = @JoinColumn(name = "question_id"))
    @Column(name = "expression", columnDefinition = "TEXT")
    @Builder.Default
    private List<String> keyExpressions = new ArrayList<>();

    @Column(columnDefinition = "TEXT")
    private String sampleAnswerOutline;

    @Column(nullable = false, updatable = false)
    private LocalDateTime createdAt;

    @Column(nullable = false)
    @Builder.Default
    private Boolean used = false;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
        if (used == null) {
            used = false;
        }
    }

    public void markAsUsed() {
        this.used = true;
    }

    public void resetUsage() {
        this.used = false;
    }
}
