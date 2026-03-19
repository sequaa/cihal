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
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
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
@DisplayName("SurveyController 통합 테스트")
class SurveyControllerIntegrationTest extends BaseIntegrationTest {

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
    @DisplayName("GET /api/v1/users/me/survey")
    class GetSurveyTest {

        @Test
        @DisplayName("서베이 조회 - 서베이 없으면 null 반환")
        void getSurvey_returnsNull_whenNoSurvey() throws Exception {
            mockMvc.perform(get("/api/v1/users/me/survey")
                            .header(AUTH_HEADER, BEARER_TOKEN))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data").doesNotExist());
        }
    }

    @Nested
    @DisplayName("POST /api/v1/users/me/survey")
    class CreateSurveyTest {

        @Test
        @DisplayName("서베이 생성 성공")
        void createSurvey_success() throws Exception {
            String requestBody = """
                {
                    "jobType": "JOB_BUSINESS",
                    "student": false,
                    "livingType": "LIVE_ALONE",
                    "leisureActivities": ["LEISURE_MOVIE", "LEISURE_CLUB", "LEISURE_PARK", "LEISURE_CAFE", "LEISURE_BAR"],
                    "hobbies": ["HOBBY_MUSIC_LISTENING", "HOBBY_READING", "HOBBY_COOKING"],
                    "sports": ["SPORTS_JOGGING", "SPORTS_WALKING", "SPORTS_HIKING"],
                    "travelPreferences": ["TRAVEL_DOMESTIC_TRIP"]
                }
                """;

            mockMvc.perform(post("/api/v1/users/me/survey")
                            .header(AUTH_HEADER, BEARER_TOKEN)
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data.jobType").value("JOB_BUSINESS"))
                    .andExpect(jsonPath("$.data.student").value(false))
                    .andExpect(jsonPath("$.data.livingType").value("LIVE_ALONE"))
                    .andExpect(jsonPath("$.data.leisureActivities").isArray())
                    .andExpect(jsonPath("$.data.hobbies").isArray())
                    .andExpect(jsonPath("$.data.totalItemCount").value(15));
        }

        @Test
        @DisplayName("서베이 생성 실패 - 여가활동 1개만 선택")
        void createSurvey_fails_whenOnlyOneLeisureActivity() throws Exception {
            String requestBody = """
                {
                    "jobType": "JOB_BUSINESS",
                    "student": false,
                    "livingType": "LIVE_ALONE",
                    "leisureActivities": ["LEISURE_MOVIE"],
                    "hobbies": ["HOBBY_MUSIC_LISTENING"],
                    "sports": ["SPORTS_JOGGING"],
                    "travelPreferences": ["TRAVEL_DOMESTIC_TRIP"]
                }
                """;

            mockMvc.perform(post("/api/v1/users/me/survey")
                            .header(AUTH_HEADER, BEARER_TOKEN)
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isBadRequest());
        }

        @Test
        @DisplayName("서베이 생성 실패 - 필수 항목 누락")
        void createSurvey_fails_whenMissingRequiredField() throws Exception {
            String requestBody = """
                {
                    "student": false,
                    "livingType": "LIVE_ALONE",
                    "leisureActivities": ["LEISURE_MOVIE", "LEISURE_BAR"],
                    "hobbies": ["HOBBY_MUSIC_LISTENING"],
                    "sports": ["SPORTS_JOGGING"],
                    "travelPreferences": ["TRAVEL_DOMESTIC_TRIP"]
                }
                """;

            mockMvc.perform(post("/api/v1/users/me/survey")
                            .header(AUTH_HEADER, BEARER_TOKEN)
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(requestBody))
                    .andExpect(status().isBadRequest());
        }
    }

    @Nested
    @DisplayName("PUT /api/v1/users/me/survey")
    class UpdateSurveyTest {

        @Test
        @DisplayName("서베이 수정 성공")
        void updateSurvey_success() throws Exception {
            // First create survey
            String createRequestBody = """
                {
                    "jobType": "JOB_BUSINESS",
                    "student": false,
                    "livingType": "LIVE_ALONE",
                    "leisureActivities": ["LEISURE_MOVIE", "LEISURE_CLUB", "LEISURE_PARK", "LEISURE_CAFE", "LEISURE_BAR"],
                    "hobbies": ["HOBBY_MUSIC_LISTENING", "HOBBY_READING", "HOBBY_COOKING"],
                    "sports": ["SPORTS_JOGGING", "SPORTS_WALKING", "SPORTS_HIKING"],
                    "travelPreferences": ["TRAVEL_DOMESTIC_TRIP"]
                }
                """;

            mockMvc.perform(post("/api/v1/users/me/survey")
                    .header(AUTH_HEADER, BEARER_TOKEN)
                    .contentType(MediaType.APPLICATION_JSON)
                    .content(createRequestBody));

            // Then update
            String updateRequestBody = """
                {
                    "jobType": "JOB_TEACHER",
                    "student": true,
                    "recentLectureType": "DEGREE_COURSE",
                    "livingType": "LIVE_FAMILY",
                    "leisureActivities": ["LEISURE_MOVIE", "LEISURE_PARK", "LEISURE_CAFE", "LEISURE_BAR", "LEISURE_CLUB"],
                    "hobbies": ["HOBBY_READING", "HOBBY_COOKING", "HOBBY_MUSIC_LISTENING"],
                    "sports": ["SPORTS_HIKING", "SPORTS_WALKING", "SPORTS_SWIMMING"],
                    "travelPreferences": ["TRAVEL_OVERSEAS_TRIP"]
                }
                """;

            mockMvc.perform(put("/api/v1/users/me/survey")
                            .header(AUTH_HEADER, BEARER_TOKEN)
                            .contentType(MediaType.APPLICATION_JSON)
                            .content(updateRequestBody))
                    .andExpect(status().isOk())
                    .andExpect(jsonPath("$.success").value(true))
                    .andExpect(jsonPath("$.data.jobType").value("JOB_TEACHER"))
                    .andExpect(jsonPath("$.data.student").value(true))
                    .andExpect(jsonPath("$.data.livingType").value("LIVE_FAMILY"))
                    .andExpect(jsonPath("$.data.totalItemCount").value(15));
        }
    }
}
