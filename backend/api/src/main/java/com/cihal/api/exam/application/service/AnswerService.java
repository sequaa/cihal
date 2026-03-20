package com.cihal.api.exam.application.service;

import com.cihal.api.common.exception.BusinessException;
import com.cihal.api.common.exception.ErrorCode;
import com.cihal.api.exam.application.port.in.AnswerUseCase;
import com.cihal.api.exam.application.port.in.dto.AnswerInfo;
import com.cihal.api.exam.application.port.in.dto.EvaluationInfo;
import com.cihal.api.exam.application.port.in.dto.ScriptTemplateInfo;
import com.cihal.api.exam.application.port.out.*;
import com.cihal.api.exam.domain.model.*;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.io.InputStream;
import java.util.List;
import java.util.UUID;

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
    private final EvaluationQueuePort evaluationQueuePort;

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
                    info.analyzedAt());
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
    @Transactional
    public void requestEvaluation(Long answerId) {
        Answer answer = findAnswer(answerId);
        answer.startAnalysis();
        answerRepository.save(answer);

        Question question = answer.getQuestion();
        String jobId = "eval-" + answerId + "-" + UUID.randomUUID().toString().substring(0, 8);

        String audioUrl = null;
        if (answer.isAudioAnswer() && answer.getAudioFileUrl() != null) {
            audioUrl = fileStoragePort.getPresignedUrl(answer.getAudioFileUrl());
        }

        EvaluationQueuePort.EvaluationJob job = new EvaluationQueuePort.EvaluationJob(
                jobId,
                answerId,
                answer.getAnswerType().name(),
                audioUrl,
                answer.getTextContent(),
                question.getQuestionText(),
                question.getQuestionType().getValue(),
                answer.getExamSet().getDifficultyLevel().getValue());

        evaluationQueuePort.enqueue(job);

        // Store job ID mapping for polling
        answer.setEvaluationJobId(jobId);
        answerRepository.save(answer);

        log.info("Evaluation job enqueued: answerId={}, jobId={}", answerId, jobId);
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

    @Override
    public ScriptTemplateInfo getScriptTemplate(Long answerId) {
        Answer answer = answerRepository.findById(answerId)
                .orElseThrow(() -> new BusinessException(ErrorCode.ANSWER_NOT_FOUND));

        String content = answer.getTextContent() != null ? answer.getTextContent() : "";
        var question = answer.getQuestion();

        return new ScriptTemplateInfo(
                content,
                question.getTopicCategory(),
                question.getTopic(),
                question.getQuestionType(),
                answer.getId());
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
