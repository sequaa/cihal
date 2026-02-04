package com.cihal.api.exam.application.service;

import com.cihal.api.common.exception.BusinessException;
import com.cihal.api.common.exception.ErrorCode;
import com.cihal.api.exam.application.port.in.AnswerUseCase;
import com.cihal.api.exam.application.port.in.dto.AnswerInfo;
import com.cihal.api.exam.application.port.in.dto.EvaluationInfo;
import com.cihal.api.exam.application.port.out.*;
import com.cihal.api.exam.domain.model.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Async;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.io.InputStream;
import java.util.List;

@Slf4j
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class AnswerService implements AnswerUseCase {

    private final AnswerRepository answerRepository;
    private final EvaluationResultRepository evaluationResultRepository;
    private final ExamSetRepository examSetRepository;
    private final QuestionRepository questionRepository;
    private final FileStoragePort fileStoragePort;
    private final SpeechEvaluationPort speechEvaluationPort;
    private final ObjectMapper objectMapper;

    @Override
    @Transactional
    public AnswerInfo submitTextAnswer(Long userId, Long examSetId, Long questionId, String textContent) {
        validateNotAlreadyAnswered(examSetId, questionId);

        ExamSet examSet = findExamSet(examSetId);
        Question question = findQuestion(questionId);

        Answer answer = Answer.builder()
                .examSet(examSet)
                .question(question)
                .userId(userId)
                .answerType(AnswerType.TEXT)
                .textContent(textContent)
                .status(AnswerStatus.SUBMITTED)
                .build();

        Answer savedAnswer = answerRepository.save(answer);
        log.info("Text answer submitted: answerId={}, examSetId={}, questionId={}",
                savedAnswer.getId(), examSetId, questionId);

        return AnswerInfo.from(savedAnswer);
    }

    @Override
    @Transactional
    public AnswerInfo submitAudioAnswer(Long userId, Long examSetId, Long questionId,
                                         InputStream audioStream, String contentType, long size) {
        validateNotAlreadyAnswered(examSetId, questionId);

        ExamSet examSet = findExamSet(examSetId);
        Question question = findQuestion(questionId);

        String audioFileUrl = fileStoragePort.uploadAudio(userId, examSetId, questionId,
                audioStream, contentType, size);

        Answer answer = Answer.builder()
                .examSet(examSet)
                .question(question)
                .userId(userId)
                .answerType(AnswerType.AUDIO)
                .audioFileUrl(audioFileUrl)
                .status(AnswerStatus.SUBMITTED)
                .build();

        Answer savedAnswer = answerRepository.save(answer);
        log.info("Audio answer submitted: answerId={}, examSetId={}, questionId={}, audioUrl={}",
                savedAnswer.getId(), examSetId, questionId, audioFileUrl);

        return AnswerInfo.from(savedAnswer);
    }

    @Override
    public AnswerInfo getAnswer(Long answerId) {
        Answer answer = findAnswer(answerId);
        AnswerInfo info = AnswerInfo.from(answer);

        if (answer.isAudioAnswer() && answer.getAudioFileUrl() != null) {
            String presignedUrl = fileStoragePort.getPresignedUrl(answer.getAudioFileUrl());
            return new AnswerInfo(
                    info.id(),
                    info.examSetId(),
                    info.questionId(),
                    info.userId(),
                    info.answerType(),
                    info.textContent(),
                    presignedUrl,
                    info.audioDuration(),
                    info.status(),
                    info.submittedAt(),
                    info.analyzedAt()
            );
        }

        return info;
    }

    @Override
    public List<AnswerInfo> getAnswersByExamSet(Long examSetId) {
        return answerRepository.findByExamSetId(examSetId).stream()
                .map(AnswerInfo::from)
                .toList();
    }

    @Override
    public EvaluationInfo getEvaluation(Long answerId) {
        EvaluationResult result = evaluationResultRepository.findByAnswerId(answerId)
                .orElseThrow(() -> new BusinessException(ErrorCode.EVALUATION_NOT_FOUND));
        return EvaluationInfo.from(result);
    }

    @Override
    @Async
    @Transactional
    public void requestEvaluation(Long answerId) {
        Answer answer = findAnswer(answerId);
        answer.startAnalysis();
        answerRepository.save(answer);

        try {
            SpeechEvaluationPort.EvaluationResultDto result;
            Question question = answer.getQuestion();

            if (answer.isAudioAnswer()) {
                String presignedUrl = fileStoragePort.getPresignedUrl(answer.getAudioFileUrl());
                result = speechEvaluationPort.evaluateAudio(
                        new SpeechEvaluationPort.AudioEvaluationRequest(
                                presignedUrl,
                                question.getQuestionText(),
                                question.getQuestionType().getValue(),
                                question.getDifficultyLevel().getValue()
                        )
                );
            } else {
                result = speechEvaluationPort.evaluateText(
                        new SpeechEvaluationPort.TextEvaluationRequest(
                                answer.getTextContent(),
                                question.getQuestionText(),
                                question.getQuestionType().getValue(),
                                question.getDifficultyLevel().getValue()
                        )
                );
            }

            saveEvaluationResult(answer, result);
            answer.completeAnalysis();
            answerRepository.save(answer);

            log.info("Evaluation completed: answerId={}, grade={}",
                    answerId, result.predictedGrade());

        } catch (Exception e) {
            log.error("Evaluation failed: answerId={}", answerId, e);
            answer.failAnalysis();
            answerRepository.save(answer);
        }
    }

    private void saveEvaluationResult(Answer answer, SpeechEvaluationPort.EvaluationResultDto result) {
        EvaluationResult evaluationResult = EvaluationResult.builder()
                .answer(answer)
                .transcript(result.transcript())
                .predictedGrade(result.predictedGrade())
                .confidence(result.confidence())
                .pronunciationScore(result.scores() != null ? result.scores().pronunciation() : null)
                .fluencyScore(result.scores() != null ? result.scores().fluency() : null)
                .intonationScore(result.scores() != null ? result.scores().intonation() : null)
                .grammarScore(result.scores() != null ? result.scores().grammar() : null)
                .vocabularyScore(result.scores() != null ? result.scores().vocabulary() : null)
                .coherenceScore(result.scores() != null ? result.scores().coherence() : null)
                .weightedAverage(result.scores() != null ? result.scores().weightedAverage() : null)
                .wpm(result.fluencyDetails() != null ? result.fluencyDetails().wpm() : null)
                .pauseCount(result.fluencyDetails() != null ? result.fluencyDetails().pauseCount() : null)
                .fillerCount(result.fluencyDetails() != null ? result.fluencyDetails().fillerCount() : null)
                .feedback(result.feedback())
                .strengths(toJson(result.strengths()))
                .weaknesses(toJson(result.weaknesses()))
                .build();

        evaluationResultRepository.save(evaluationResult);
    }

    private String toJson(List<String> list) {
        if (list == null || list.isEmpty()) {
            return null;
        }
        try {
            return objectMapper.writeValueAsString(list);
        } catch (Exception e) {
            return null;
        }
    }

    private void validateNotAlreadyAnswered(Long examSetId, Long questionId) {
        if (answerRepository.existsByExamSetIdAndQuestionId(examSetId, questionId)) {
            throw new BusinessException(ErrorCode.ANSWER_ALREADY_EXISTS);
        }
    }

    private Answer findAnswer(Long answerId) {
        return answerRepository.findById(answerId)
                .orElseThrow(() -> new BusinessException(ErrorCode.ANSWER_NOT_FOUND));
    }

    private ExamSet findExamSet(Long examSetId) {
        return examSetRepository.findById(examSetId)
                .orElseThrow(() -> new BusinessException(ErrorCode.EXAM_NOT_FOUND));
    }

    private Question findQuestion(Long questionId) {
        return questionRepository.findById(questionId)
                .orElseThrow(() -> new BusinessException(ErrorCode.QUESTION_NOT_FOUND));
    }
}
