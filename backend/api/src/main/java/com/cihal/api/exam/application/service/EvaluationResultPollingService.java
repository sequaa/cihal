package com.cihal.api.exam.application.service;

import com.cihal.api.exam.application.port.out.AnswerRepository;
import com.cihal.api.exam.application.port.out.EvaluationQueuePort;
import com.cihal.api.exam.application.port.out.EvaluationResultRepository;
import com.cihal.api.exam.domain.model.Answer;
import com.cihal.api.exam.domain.model.AnswerStatus;
import com.cihal.api.exam.domain.model.EvaluationResult;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

/**
 * Polls Redis for completed evaluation results and persists them to the database.
 *
 * Flow:
 * 1. Find all answers with ANALYZING status
 * 2. For each, check Redis for completed results
 * 3. If found, save EvaluationResult to DB and update Answer status
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class EvaluationResultPollingService {

    private final AnswerRepository answerRepository;
    private final EvaluationResultRepository evaluationResultRepository;
    private final EvaluationQueuePort evaluationQueuePort;

    @Scheduled(fixedDelay = 5000)
    @Transactional
    public void pollEvaluationResults() {
        List<Answer> analyzingAnswers = answerRepository.findByStatus(AnswerStatus.ANALYZING);

        if (analyzingAnswers.isEmpty()) {
            return;
        }

        log.debug("Polling evaluation results for {} answers", analyzingAnswers.size());

        for (Answer answer : analyzingAnswers) {
            String jobId = answer.getEvaluationJobId();
            if (jobId == null) {
                continue;
            }

            try {
                EvaluationQueuePort.EvaluationJobResult result = evaluationQueuePort.pollResult(jobId);

                if (result == null) {
                    continue;
                }

                if (result.isCompleted()) {
                    saveEvaluationResult(answer, result);
                    answer.completeAnalysis();
                    answerRepository.save(answer);
                    log.info("Evaluation result saved: answerId={}, grade={}",
                            answer.getId(), result.predictedGrade());
                } else if (result.isFailed()) {
                    answer.failAnalysis();
                    answerRepository.save(answer);
                    log.warn("Evaluation failed: answerId={}, error={}",
                            answer.getId(), result.error());
                }
                // else: still processing, skip

            } catch (Exception e) {
                log.error("Error polling evaluation result: answerId={}, jobId={}",
                        answer.getId(), jobId, e);
            }
        }
    }

    private void saveEvaluationResult(Answer answer, EvaluationQueuePort.EvaluationJobResult result) {
        EvaluationResult evaluationResult = EvaluationResult.builder()
                .answer(answer)
                .transcript(result.transcript())
                .predictedGrade(result.predictedGrade())
                .confidence(result.confidence())
                .pronunciationScore(result.pronunciationScore())
                .fluencyScore(result.fluencyScore())
                .intonationScore(result.intonationScore())
                .grammarScore(result.grammarScore())
                .vocabularyScore(result.contentScore())
                .coherenceScore(result.structureScore())
                .weightedAverage(result.weightedAverage())
                .wpm(result.wpm())
                .pauseCount(result.pauseCount())
                .fillerCount(result.fillerCount())
                .feedback(result.feedback())
                .strengths(result.strengths())
                .weaknesses(result.weaknesses())
                .build();

        evaluationResultRepository.save(evaluationResult);
    }
}
