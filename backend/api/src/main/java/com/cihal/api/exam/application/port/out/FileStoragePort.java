package com.cihal.api.exam.application.port.out;

import java.io.InputStream;

public interface FileStoragePort {

    /**
     * Upload audio file and return the URL
     *
     * @param userId      User ID
     * @param examSetId   Exam Set ID
     * @param questionId  Question ID
     * @param inputStream File input stream
     * @param contentType File content type (e.g., "audio/webm")
     * @param size        File size in bytes
     * @return URL of the uploaded file
     */
    String uploadAudio(Long userId, Long examSetId, Long questionId,
                       InputStream inputStream, String contentType, long size);

    /**
     * Get presigned URL for downloading audio
     *
     * @param objectPath Object path in storage
     * @return Presigned URL for download
     */
    String getPresignedUrl(String objectPath);

    /**
     * Delete audio file
     *
     * @param objectPath Object path in storage
     */
    void deleteAudio(String objectPath);
}
