package com.cihal.api.exam.adapter.in.web.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

public record SubmitTextAnswerRequest(
        @NotNull(message = "Question ID is required")
        Long questionId,

        @NotBlank(message = "Text content is required")
        @Size(min = 10, max = 10000, message = "Text content must be between 10 and 10000 characters")
        String textContent
) {}
