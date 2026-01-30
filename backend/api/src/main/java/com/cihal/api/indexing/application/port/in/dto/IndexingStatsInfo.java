package com.cihal.api.indexing.application.port.in.dto;

public record IndexingStatsInfo(
        long pendingCount,
        long runningCount,
        long completedCount,
        long failedCount,
        long queueSize
) {}
