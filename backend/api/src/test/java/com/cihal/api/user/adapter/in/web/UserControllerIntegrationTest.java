package com.cihal.api.user.adapter.in.web;

import com.cihal.api.BaseIntegrationTest;
import com.cihal.api.common.config.TestSecurityConfig;
import com.google.firebase.auth.FirebaseAuth;
import com.google.firebase.auth.FirebaseToken;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.transaction.annotation.Transactional;

import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@AutoConfigureMockMvc
@Import(TestSecurityConfig.class)
@Transactional
@DisplayName("UserController 통합 테스트")
class UserControllerIntegrationTest extends BaseIntegrationTest {

    @Autowired
    private MockMvc mockMvc;

    @Autowired
    private FirebaseAuth firebaseAuth;

    private static final String FIREBASE_UID = "test-firebase-uid";
    private static final String EMAIL = "test@example.com";
    private static final String DISPLAY_NAME = "Test User";
    private static final String AUTH_HEADER = "Authorization";
    private static final String BEARER_TOKEN = "Bearer mock-token";

    @BeforeEach
    void setUp() throws Exception {
        FirebaseToken mockToken = mock(FirebaseToken.class);
        when(mockToken.getUid()).thenReturn(FIREBASE_UID);
        when(mockToken.getEmail()).thenReturn(EMAIL);
        when(mockToken.getName()).thenReturn(DISPLAY_NAME);
        when(mockToken.getPicture()).thenReturn(null);
        when(firebaseAuth.verifyIdToken(anyString())).thenReturn(mockToken);
    }

    @Nested
    @DisplayName("GET /api/v1/users/me")
    class GetMeTest {

        @Test
        @DisplayName("사용자 정보 조회 성공 - 신규 사용자 생성")
        void getMe_success_createsNewUser() throws Exception {
            mockMvc.perform(get("/api/v1/users/me")
                            .header(AUTH_HEADER, BEARER_TOKEN))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data.email").value(EMAIL))
                    .andExpect(jsonPath("$.data.displayName").value(DISPLAY_NAME));
        }

        @Test
        @DisplayName("인증 없이 접근 시 403 반환")
        void getMe_forbidden_whenNoToken() throws Exception {
            mockMvc.perform(get("/api/v1/users/me"))
                    .andExpect(status().isForbidden());
        }
    }

    @Nested
    @DisplayName("PATCH /api/v1/users/me")
    class UpdateMeTest {

        @Test
        @DisplayName("사용자 프로필 수정 성공")
        void updateMe_success() throws Exception {
            // First create user
            mockMvc.perform(get("/api/v1/users/me")
                    .header(AUTH_HEADER, BEARER_TOKEN));

            // Then update
            String requestBody = """
                {
                    "displayName": "Updated Name",
                    "profileImageUrl": "https://example.com/image.jpg"
                }
                """;

            mockMvc.perform(patch("/api/v1/users/me")
                            .header(AUTH_HEADER, BEARER_TOKEN)
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data.displayName").value("Updated Name"))
                    .andExpect(jsonPath("$.data.profileImageUrl").value("https://example.com/image.jpg"));
        }
    }
}
