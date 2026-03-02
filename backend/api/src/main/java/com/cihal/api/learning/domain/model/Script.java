package com.cihal.api.learning.domain.model;

import com.cihal.api.exam.domain.model.QuestionType;
import com.cihal.api.exam.domain.model.TopicCategory;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;

import java.time.LocalDateTime;

@Getter
@Builder
@AllArgsConstructor
public class Script {

    private Long id;
    private Long userId;
    private String title;
    private String content;
    private TopicCategory topicCategory;
    private String topic;
    private QuestionType questionType;
    private Long sourceAnswerId;
    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
}
