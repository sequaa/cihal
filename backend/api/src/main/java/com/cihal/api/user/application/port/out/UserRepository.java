package com.cihal.api.user.application.port.out;

import com.cihal.api.user.domain.model.User;

import java.util.Optional;

public interface UserRepository {
    Optional<User> findByFirebaseUid(String firebaseUid);
    Optional<User> findById(Long id);
    User save(User user);
}
