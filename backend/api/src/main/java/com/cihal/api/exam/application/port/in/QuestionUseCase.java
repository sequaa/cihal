package com.cihal.api.exam.application.port.in;

import com.cihal.api.exam.application.port.in.dto.QuestionInfo;
import com.cihal.api.exam.domain.model.DifficultyLevel;
import com.cihal.api.exam.domain.model.QuestionType;

import java.util.List;

public interface QuestionUseCase {

    QuestionInfo getQuestion(Long id);

    List<QuestionInfo> getQuestionsByTopicAndLevel(String topic, DifficultyLevel level);

    List<QuestionInfo> getRandomQuestions(String topic, DifficultyLevel level, int count);

    List<QuestionInfo> getRandomQuestionsByType(QuestionType type, DifficultyLevel level, int count);

    int getQuestionCount(String topic, DifficultyLevel level);

    List<String> getAvailableTopics();
}
