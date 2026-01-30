package com.cihal.api.indexing.application.port.in;

import com.cihal.api.indexing.application.port.in.dto.IndexingJobInfo;
import com.cihal.api.indexing.application.port.in.dto.IndexingStatsInfo;

import java.util.List;
import java.util.Optional;

public interface GetIndexingJobUseCase {
    Optional<IndexingJobInfo> getByJobId(String jobId);
    List<IndexingJobInfo> getRecentJobs(int limit);
    IndexingStatsInfo getStats();
}
