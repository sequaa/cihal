package com.cihal.api.user.application.port.in;

import com.cihal.api.user.application.port.in.dto.UserInfo;

public interface GetUserUseCase {
    UserInfo getUser(String firebaseUid);
    UserInfo getOrCreateUser(String firebaseUid, String email, String displayName);
}
