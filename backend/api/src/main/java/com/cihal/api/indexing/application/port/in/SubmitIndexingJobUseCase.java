package com.cihal.api.indexing.application.port.in;

import com.cihal.api.indexing.application.port.in.dto.IndexingJobInfo;

public interface SubmitIndexingJobUseCase {
    IndexingJobInfo submit(String youtubeUrl);
}
