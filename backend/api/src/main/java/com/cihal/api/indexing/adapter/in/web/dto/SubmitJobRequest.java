package com.cihal.api.indexing.adapter.in.web.dto;

import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.Pattern;

import java.util.List;

public record SubmitJobRequest(
        @NotEmpty(message = "At least one YouTube URL is required")
        List<@Pattern(regexp = "^(https?://)?(www\\.)?(youtube\\.com|youtu\\.be)/.+$",
                message = "Invalid YouTube URL format") String> youtubeUrls
) {}
