package com.cihal.api.indexing.application.port.in;

import com.cihal.api.indexing.application.port.in.dto.IndexingJobInfo;

import java.util.List;

public interface SubmitIndexingJobUseCase {
    IndexingJobInfo submit(String youtubeUrl);
    List<IndexingJobInfo> submitBatch(List<String> youtubeUrls);
}
