package com.cihal.api.user.application.service;

import com.cihal.api.common.exception.UserNotFoundException;
import com.cihal.api.user.application.port.in.dto.UserInfo;
import com.cihal.api.user.application.port.in.dto.UserUpdateCommand;
import com.cihal.api.user.application.port.out.UserRepository;
import com.cihal.api.user.domain.model.User;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

@ExtendWith(MockitoExtension.class)
@DisplayName("UserService 단위 테스트")
class UserServiceTest {

    @Mock
    private UserRepository userRepository;

    @InjectMocks
    private UserService userService;

    private static final String FIREBASE_UID = "firebase-uid-123";
    private static final String EMAIL = "test@example.com";
    private static final String DISPLAY_NAME = "Test User";

    @Nested
    @DisplayName("getOrCreateUser")
    class GetOrCreateUserTest {

        @Test
        @DisplayName("신규 사용자 생성 성공 - Firebase UID로 사용자가 없으면 새로 생성")
        void createNewUser_whenUserNotExists() {
            // given
            given(userRepository.findByFirebaseUid(FIREBASE_UID))
                    .willReturn(Optional.empty());

            User savedUser = User.create(FIREBASE_UID, EMAIL, DISPLAY_NAME);
            given(userRepository.save(any(User.class)))
                    .willReturn(savedUser);

            // when
            UserInfo result = userService.getOrCreateUser(FIREBASE_UID, EMAIL, DISPLAY_NAME);

            // then
            assertThat(result).isNotNull();
            assertThat(result.getFirebaseUid()).isEqualTo(FIREBASE_UID);
            assertThat(result.getEmail()).isEqualTo(EMAIL);
            assertThat(result.getDisplayName()).isEqualTo(DISPLAY_NAME);
            verify(userRepository).save(any(User.class));
        }

        @Test
        @DisplayName("기존 사용자 조회 성공 - Firebase UID로 사용자가 있으면 조회")
        void returnExistingUser_whenUserExists() {
            // given
            User existingUser = User.create(FIREBASE_UID, EMAIL, DISPLAY_NAME);
            given(userRepository.findByFirebaseUid(FIREBASE_UID))
                    .willReturn(Optional.of(existingUser));

            // when
            UserInfo result = userService.getOrCreateUser(FIREBASE_UID, EMAIL, DISPLAY_NAME);

            // then
            assertThat(result).isNotNull();
            assertThat(result.getFirebaseUid()).isEqualTo(FIREBASE_UID);
            verify(userRepository, never()).save(any(User.class));
        }
    }

    @Nested
    @DisplayName("getUser")
    class GetUserTest {

        @Test
        @DisplayName("사용자 조회 성공")
        void getUser_success() {
            // given
            User existingUser = User.create(FIREBASE_UID, EMAIL, DISPLAY_NAME);
            given(userRepository.findByFirebaseUid(FIREBASE_UID))
                    .willReturn(Optional.of(existingUser));

            // when
            UserInfo result = userService.getUser(FIREBASE_UID);

            // then
            assertThat(result).isNotNull();
            assertThat(result.getFirebaseUid()).isEqualTo(FIREBASE_UID);
        }

        @Test
        @DisplayName("사용자 조회 실패 - 존재하지 않는 사용자")
        void getUser_throwsException_whenUserNotFound() {
            // given
            given(userRepository.findByFirebaseUid(FIREBASE_UID))
                    .willReturn(Optional.empty());

            // when & then
            assertThatThrownBy(() -> userService.getUser(FIREBASE_UID))
                    .isInstanceOf(UserNotFoundException.class);
        }
    }

    @Nested
    @DisplayName("updateUser")
    class UpdateUserTest {

        @Test
        @DisplayName("사용자 프로필 수정 성공")
        void updateUser_success() {
            // given
            Long userId = 1L;
            User existingUser = User.create(FIREBASE_UID, EMAIL, DISPLAY_NAME);
            existingUser.setId(userId);

            given(userRepository.findById(userId))
                    .willReturn(Optional.of(existingUser));
            given(userRepository.save(any(User.class)))
                    .willAnswer(invocation -> invocation.getArgument(0));

            UserUpdateCommand command = UserUpdateCommand.builder()
                    .displayName("Updated Name")
                    .profileImageUrl("https://example.com/image.jpg")
                    .build();

            // when
            UserInfo result = userService.updateUser(userId, command);

            // then
            assertThat(result.getDisplayName()).isEqualTo("Updated Name");
            assertThat(result.getProfileImageUrl()).isEqualTo("https://example.com/image.jpg");
        }

        @Test
        @DisplayName("사용자 프로필 수정 실패 - 존재하지 않는 사용자")
        void updateUser_throwsException_whenUserNotFound() {
            // given
            Long userId = 999L;
            given(userRepository.findById(userId))
                    .willReturn(Optional.empty());

            UserUpdateCommand command = UserUpdateCommand.builder()
                    .displayName("Updated Name")
                    .build();

            // when & then
            assertThatThrownBy(() -> userService.updateUser(userId, command))
                    .isInstanceOf(UserNotFoundException.class);
        }
    }
}
