package com.cihal.api.exam.application.service;

import com.cihal.api.common.exception.BusinessException;
import com.cihal.api.common.exception.ErrorCode;
import com.cihal.api.exam.application.port.in.QuestionUseCase;
import com.cihal.api.exam.application.port.in.dto.QuestionInfo;
import com.cihal.api.exam.application.port.out.QuestionRepository;
import com.cihal.api.exam.domain.model.DifficultyLevel;
import com.cihal.api.exam.domain.model.Question;
import com.cihal.api.exam.domain.model.QuestionType;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class QuestionService implements QuestionUseCase {

    private final QuestionRepository questionRepository;

    @Override
    public QuestionInfo getQuestion(Long id) {
        Question question = questionRepository.findById(id)
                .orElseThrow(() -> new BusinessException(ErrorCode.QUESTION_NOT_FOUND));
        return QuestionInfo.from(question);
    }

    @Override
    public List<QuestionInfo> getQuestionsByTopicAndLevel(String topic, DifficultyLevel level) {
        return questionRepository.findByTopicAndDifficultyLevel(topic, level)
                .stream()
                .map(QuestionInfo::from)
                .toList();
    }

    @Override
    public List<QuestionInfo> getRandomQuestions(String topic, DifficultyLevel level, int count) {
        return questionRepository.findRandomByTopicAndLevel(topic, level, count)
                .stream()
                .map(QuestionInfo::from)
                .toList();
    }

    @Override
    public List<QuestionInfo> getRandomQuestionsByType(QuestionType type, DifficultyLevel level, int count) {
        return questionRepository.findRandomByQuestionTypeAndLevel(type, level, count)
                .stream()
                .map(QuestionInfo::from)
                .toList();
    }

    @Override
    public int getQuestionCount(String topic, DifficultyLevel level) {
        return questionRepository.countByTopicAndDifficultyLevel(topic, level);
    }

    @Override
    public List<String> getAvailableTopics() {
        return questionRepository.findDistinctTopics();
    }

    @Transactional
    public Question saveQuestion(Question question) {
        return questionRepository.save(question);
    }

    @Transactional
    public List<Question> saveQuestions(List<Question> questions) {
        return questionRepository.saveAll(questions);
    }

    @Transactional
    public void resetQuestionUsage(DifficultyLevel level) {
        questionRepository.resetUsageByDifficultyLevel(level);
    }
}
