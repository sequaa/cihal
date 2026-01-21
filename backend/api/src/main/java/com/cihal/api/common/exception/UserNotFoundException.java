package com.cihal.api.common.exception;

public class UserNotFoundException extends BusinessException {
    public UserNotFoundException(Long userId) {
        super(ErrorCode.USER_NOT_FOUND, "User not found with id: " + userId);
    }

    public UserNotFoundException(String firebaseUid) {
        super(ErrorCode.USER_NOT_FOUND, "User not found with firebase uid: " + firebaseUid);
    }
}
