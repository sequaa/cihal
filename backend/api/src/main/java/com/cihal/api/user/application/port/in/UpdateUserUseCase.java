package com.cihal.api.user.application.port.in;

import com.cihal.api.user.application.port.in.dto.UserInfo;
import com.cihal.api.user.application.port.in.dto.UserUpdateCommand;

public interface UpdateUserUseCase {
    UserInfo updateUser(Long userId, UserUpdateCommand command);
}
