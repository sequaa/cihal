package com.cihal.api.exam.adapter.out.storage;

import com.cihal.api.exam.application.port.out.FileStoragePort;
import io.minio.*;
import io.minio.http.Method;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.io.InputStream;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Map;
import java.util.concurrent.TimeUnit;

@Slf4j
@Component
@RequiredArgsConstructor
public class MinIOFileStorageAdapter implements FileStoragePort {

    private final MinioClient minioClient;

    @Value("${minio.bucket.audio}")
    private String audioBucket;

    @Value("${minio.endpoint}")
    private String endpoint;

    private static final DateTimeFormatter TIMESTAMP_FORMAT = DateTimeFormatter.ofPattern("yyyyMMdd_HHmmss");
    private static final int PRESIGNED_URL_EXPIRY_HOURS = 24;

    @Override
    public String uploadAudio(Long userId, Long examSetId, Long questionId,
                              InputStream inputStream, String contentType, long size) {
        String objectPath = generateObjectPath(userId, examSetId, questionId, contentType);

        try {
            minioClient.putObject(
                    PutObjectArgs.builder()
                            .bucket(audioBucket)
                            .object(objectPath)
                            .stream(inputStream, size, -1)
                            .contentType(contentType)
                            .build()
            );

            log.info("Uploaded audio file: bucket={}, path={}", audioBucket, objectPath);
            return objectPath;
        } catch (Exception e) {
            log.error("Failed to upload audio file: {}", objectPath, e);
            throw new RuntimeException("Failed to upload audio file", e);
        }
    }

    @Override
    public String getPresignedUrl(String objectPath) {
        try {
            return minioClient.getPresignedObjectUrl(
                    GetPresignedObjectUrlArgs.builder()
                            .method(Method.GET)
                            .bucket(audioBucket)
                            .object(objectPath)
                            .expiry(PRESIGNED_URL_EXPIRY_HOURS, TimeUnit.HOURS)
                            .build()
            );
        } catch (Exception e) {
            log.error("Failed to generate presigned URL: {}", objectPath, e);
            throw new RuntimeException("Failed to generate presigned URL", e);
        }
    }

    @Override
    public void deleteAudio(String objectPath) {
        try {
            minioClient.removeObject(
                    RemoveObjectArgs.builder()
                            .bucket(audioBucket)
                            .object(objectPath)
                            .build()
            );
            log.info("Deleted audio file: bucket={}, path={}", audioBucket, objectPath);
        } catch (Exception e) {
            log.error("Failed to delete audio file: {}", objectPath, e);
            throw new RuntimeException("Failed to delete audio file", e);
        }
    }

    private String generateObjectPath(Long userId, Long examSetId, Long questionId, String contentType) {
        String timestamp = LocalDateTime.now().format(TIMESTAMP_FORMAT);
        String extension = resolveExtension(contentType);
        return String.format("answers/%d/%d/%d_%s%s", userId, examSetId, questionId, timestamp, extension);
    }

    private static final Map<String, String> CONTENT_TYPE_EXTENSIONS = Map.of(
            "audio/webm", ".webm",
            "audio/wav", ".wav",
            "audio/wave", ".wav",
            "audio/mpeg", ".mp3",
            "audio/mp4", ".m4a",
            "audio/ogg", ".ogg",
            "audio/flac", ".flac"
    );

    private String resolveExtension(String contentType) {
        if (contentType == null) {
            return ".webm";
        }
        return CONTENT_TYPE_EXTENSIONS.getOrDefault(contentType.toLowerCase(), ".webm");
    }
}
