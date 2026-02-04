package com.cihal.api.exam.application.port.in;

import com.cihal.api.exam.application.port.in.dto.ExamSetInfo;
import com.cihal.api.exam.domain.model.DifficultyLevel;

import java.util.List;

public interface ExamUseCase {

    ExamSetInfo createExamSet(Long userId, DifficultyLevel level);

    ExamSetInfo getExamSet(Long examSetId);

    List<ExamSetInfo> getExamSetsByUser(Long userId);

    void completeExamSet(Long examSetId);
}
