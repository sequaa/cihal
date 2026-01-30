package com.cihal.api.indexing.application.port.out;

import java.util.Map;
import java.util.Optional;
import java.util.Set;

public interface JobProgressPort {
    Optional<Map<String, String>> getJobProgress(String jobId);
    Set<String> getRunningJobIds();
    void subscribeToEvents(JobEventListener listener);

    interface JobEventListener {
        void onEvent(String jobId, String eventType, Map<String, Object> data);
    }
}
