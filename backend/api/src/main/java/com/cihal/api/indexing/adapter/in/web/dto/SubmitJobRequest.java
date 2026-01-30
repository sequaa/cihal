package com.cihal.api.indexing.adapter.in.web.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Pattern;

public record SubmitJobRequest(
        @NotBlank(message = "YouTube URL is required")
        @Pattern(regexp = "^(https?://)?(www\\.)?(youtube\\.com|youtu\\.be)/.+$",
                message = "Invalid YouTube URL format")
        String youtubeUrl
) {}
