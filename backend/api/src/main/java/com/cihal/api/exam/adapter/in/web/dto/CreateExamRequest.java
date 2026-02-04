package com.cihal.api.exam.adapter.in.web.dto;

import com.cihal.api.exam.domain.model.DifficultyLevel;
import jakarta.validation.constraints.NotNull;

public record CreateExamRequest(
        @NotNull(message = "난이도는 필수입니다")
        DifficultyLevel level
) {}
