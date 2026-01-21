package com.cihal.api.user.application.service;

import com.cihal.api.common.exception.UserNotFoundException;
import com.cihal.api.user.application.port.in.GetUserUseCase;
import com.cihal.api.user.application.port.in.UpdateUserUseCase;
import com.cihal.api.user.application.port.in.dto.UserInfo;
import com.cihal.api.user.application.port.in.dto.UserUpdateCommand;
import com.cihal.api.user.application.port.out.UserRepository;
import com.cihal.api.user.domain.model.User;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class UserService implements GetUserUseCase, UpdateUserUseCase {

    private final UserRepository userRepository;

    @Override
    public UserInfo getUser(String firebaseUid) {
        User user = userRepository.findByFirebaseUid(firebaseUid)
                .orElseThrow(() -> new UserNotFoundException(firebaseUid));
        return UserInfo.from(user);
    }

    @Override
    @Transactional
    public UserInfo getOrCreateUser(String firebaseUid, String email, String displayName) {
        return userRepository.findByFirebaseUid(firebaseUid)
                .map(UserInfo::from)
                .orElseGet(() -> {
                    User newUser = User.create(firebaseUid, email, displayName);
                    return UserInfo.from(userRepository.save(newUser));
                });
    }

    @Override
    @Transactional
    public UserInfo updateUser(Long userId, UserUpdateCommand command) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new UserNotFoundException(userId));

        user.update(command.getDisplayName(), command.getProfileImageUrl());
        return UserInfo.from(userRepository.save(user));
    }
}
