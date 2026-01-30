package com.cihal.api.indexing.application.port.out;

public interface JobQueuePort {
    void enqueue(String jobId, String youtubeUrl);
    long getQueueSize();
}
