package com.cihal.api.exam.application.port.in;

import com.cihal.api.exam.application.port.in.dto.AnswerInfo;
import com.cihal.api.exam.application.port.in.dto.EvaluationInfo;
import com.cihal.api.exam.application.port.in.dto.ScriptTemplateInfo;

import java.io.InputStream;
import java.util.List;

public interface AnswerUseCase {

    /**
     * Submit a text answer
     */
    AnswerInfo submitTextAnswer(Long userId, Long examSetId, Long questionId, String textContent);

    /**
     * Submit an audio answer
     */
    AnswerInfo submitAudioAnswer(Long userId, Long examSetId, Long questionId,
            InputStream audioStream, String contentType, long size);

    /**
     * Get answer by ID
     */
    AnswerInfo getAnswer(Long answerId);

    /**
     * Get all answers for an exam set
     */
    List<AnswerInfo> getAnswersByExamSet(Long examSetId);

    /**
     * Get evaluation result for an answer
     */
    EvaluationInfo getEvaluation(Long answerId);

    /**
     * Trigger evaluation for an answer (async)
     */
    void requestEvaluation(Long answerId);

    /**
     * Get script template from an answer
     */
    ScriptTemplateInfo getScriptTemplate(Long answerId);
}
