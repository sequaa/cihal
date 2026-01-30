package com.cihal.api.indexing.adapter.in.web.dto;

import com.cihal.api.indexing.application.port.in.dto.IndexingStatsInfo;

public record StatsResponse(
        long pendingCount,
        long runningCount,
        long completedCount,
        long failedCount,
        long queueSize
) {
    public static StatsResponse from(IndexingStatsInfo info) {
        return new StatsResponse(
                info.pendingCount(),
                info.runningCount(),
                info.completedCount(),
                info.failedCount(),
                info.queueSize()
        );
    }
}
