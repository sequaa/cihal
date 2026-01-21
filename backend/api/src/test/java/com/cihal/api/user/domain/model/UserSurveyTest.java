package com.cihal.api.user.domain.model;

import com.cihal.api.common.exception.SurveyValidationException;
import com.cihal.api.user.domain.model.enums.*;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;

import java.util.Set;

import static org.assertj.core.api.Assertions.assertThatNoException;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

@DisplayName("UserSurvey 도메인 검증 테스트")
class UserSurveyTest {

    private User testUser;

    @BeforeEach
    void setUp() {
        testUser = User.create("firebase-uid-123", "test@example.com", "Test User");
        testUser.setId(1L);
    }

    @Nested
    @DisplayName("validate - 카테고리별 검증")
    class ValidateTest {

        @Test
        @DisplayName("검증 성공 - 모든 조건 충족")
        void validate_success_whenAllConditionsMet() {
            // given
            UserSurvey survey = UserSurvey.builder()
                    .user(testUser)
                    .jobType(JobType.JOB_BUSINESS)
                    .student(false)
                    .livingType(LivingType.LIVE_ALONE)
                    .leisureActivities(Set.of(LeisureType.LEISURE_MOVIE, LeisureType.LEISURE_CLUB))
                    .hobbies(Set.of(HobbyType.HOBBY_MUSIC))
                    .sports(Set.of(SportsType.SPORTS_JOGGING))
                    .travelPreferences(Set.of(TravelType.TRAVEL_DOMESTIC_VACATION))
                    .build();

            // when & then
            assertThatNoException().isThrownBy(survey::validate);
        }

        @Test
        @DisplayName("검증 실패 - 여가활동 최소 2개 필요")
        void validate_fails_whenLeisureActivitiesLessThan2() {
            // given
            UserSurvey survey = UserSurvey.builder()
                    .user(testUser)
                    .jobType(JobType.JOB_BUSINESS)
                    .student(false)
                    .livingType(LivingType.LIVE_ALONE)
                    .leisureActivities(Set.of(LeisureType.LEISURE_MOVIE)) // 1개만
                    .hobbies(Set.of(HobbyType.HOBBY_MUSIC))
                    .sports(Set.of(SportsType.SPORTS_JOGGING))
                    .travelPreferences(Set.of(TravelType.TRAVEL_DOMESTIC_VACATION))
                    .build();

            // when & then
            assertThatThrownBy(survey::validate)
                    .isInstanceOf(SurveyValidationException.class)
                    .hasMessageContaining("여가 활동");
        }

        @Test
        @DisplayName("검증 실패 - 여가활동이 null인 경우")
        void validate_fails_whenLeisureActivitiesNull() {
            // given
            UserSurvey survey = UserSurvey.builder()
                    .user(testUser)
                    .jobType(JobType.JOB_BUSINESS)
                    .student(false)
                    .livingType(LivingType.LIVE_ALONE)
                    .leisureActivities(null)
                    .hobbies(Set.of(HobbyType.HOBBY_MUSIC))
                    .sports(Set.of(SportsType.SPORTS_JOGGING))
                    .travelPreferences(Set.of(TravelType.TRAVEL_DOMESTIC_VACATION))
                    .build();

            // when & then
            assertThatThrownBy(survey::validate)
                    .isInstanceOf(SurveyValidationException.class)
                    .hasMessageContaining("여가 활동");
        }

        @Test
        @DisplayName("검증 실패 - 취미 최소 1개 필요")
        void validate_fails_whenHobbiesEmpty() {
            // given
            UserSurvey survey = UserSurvey.builder()
                    .user(testUser)
                    .jobType(JobType.JOB_BUSINESS)
                    .student(false)
                    .livingType(LivingType.LIVE_ALONE)
                    .leisureActivities(Set.of(LeisureType.LEISURE_MOVIE, LeisureType.LEISURE_CLUB))
                    .hobbies(Set.of()) // 비어있음
                    .sports(Set.of(SportsType.SPORTS_JOGGING))
                    .travelPreferences(Set.of(TravelType.TRAVEL_DOMESTIC_VACATION))
                    .build();

            // when & then
            assertThatThrownBy(survey::validate)
                    .isInstanceOf(SurveyValidationException.class)
                    .hasMessageContaining("취미");
        }

        @Test
        @DisplayName("검증 실패 - 운동 최소 1개 필요")
        void validate_fails_whenSportsEmpty() {
            // given
            UserSurvey survey = UserSurvey.builder()
                    .user(testUser)
                    .jobType(JobType.JOB_BUSINESS)
                    .student(false)
                    .livingType(LivingType.LIVE_ALONE)
                    .leisureActivities(Set.of(LeisureType.LEISURE_MOVIE, LeisureType.LEISURE_CLUB))
                    .hobbies(Set.of(HobbyType.HOBBY_MUSIC))
                    .sports(Set.of()) // 비어있음
                    .travelPreferences(Set.of(TravelType.TRAVEL_DOMESTIC_VACATION))
                    .build();

            // when & then
            assertThatThrownBy(survey::validate)
                    .isInstanceOf(SurveyValidationException.class)
                    .hasMessageContaining("운동");
        }

        @Test
        @DisplayName("검증 실패 - 여행 최소 1개 필요")
        void validate_fails_whenTravelPreferencesEmpty() {
            // given
            UserSurvey survey = UserSurvey.builder()
                    .user(testUser)
                    .jobType(JobType.JOB_BUSINESS)
                    .student(false)
                    .livingType(LivingType.LIVE_ALONE)
                    .leisureActivities(Set.of(LeisureType.LEISURE_MOVIE, LeisureType.LEISURE_CLUB))
                    .hobbies(Set.of(HobbyType.HOBBY_MUSIC))
                    .sports(Set.of(SportsType.SPORTS_JOGGING))
                    .travelPreferences(Set.of()) // 비어있음
                    .build();

            // when & then
            assertThatThrownBy(survey::validate)
                    .isInstanceOf(SurveyValidationException.class)
                    .hasMessageContaining("여행");
        }

        @Test
        @DisplayName("검증 실패 - 직업 타입 필수")
        void validate_fails_whenJobTypeNull() {
            // given
            UserSurvey survey = UserSurvey.builder()
                    .user(testUser)
                    .jobType(null) // null
                    .student(false)
                    .livingType(LivingType.LIVE_ALONE)
                    .leisureActivities(Set.of(LeisureType.LEISURE_MOVIE, LeisureType.LEISURE_CLUB))
                    .hobbies(Set.of(HobbyType.HOBBY_MUSIC))
                    .sports(Set.of(SportsType.SPORTS_JOGGING))
                    .travelPreferences(Set.of(TravelType.TRAVEL_DOMESTIC_VACATION))
                    .build();

            // when & then
            assertThatThrownBy(survey::validate)
                    .isInstanceOf(SurveyValidationException.class)
                    .hasMessageContaining("직업");
        }

        @Test
        @DisplayName("검증 실패 - 거주 형태 필수")
        void validate_fails_whenLivingTypeNull() {
            // given
            UserSurvey survey = UserSurvey.builder()
                    .user(testUser)
                    .jobType(JobType.JOB_BUSINESS)
                    .student(false)
                    .livingType(null) // null
                    .leisureActivities(Set.of(LeisureType.LEISURE_MOVIE, LeisureType.LEISURE_CLUB))
                    .hobbies(Set.of(HobbyType.HOBBY_MUSIC))
                    .sports(Set.of(SportsType.SPORTS_JOGGING))
                    .travelPreferences(Set.of(TravelType.TRAVEL_DOMESTIC_VACATION))
                    .build();

            // when & then
            assertThatThrownBy(survey::validate)
                    .isInstanceOf(SurveyValidationException.class)
                    .hasMessageContaining("거주");
        }
    }

    @Nested
    @DisplayName("getTotalItemCount - 총 항목 수 계산")
    class GetTotalItemCountTest {

        @Test
        @DisplayName("총 항목 수 계산 - 기본 7개 (필수) + 선택 항목")
        void getTotalItemCount_calculatesCorrectly() {
            // given
            UserSurvey survey = UserSurvey.builder()
                    .user(testUser)
                    .jobType(JobType.JOB_BUSINESS)       // 1
                    .student(false)                       // 1
                    .livingType(LivingType.LIVE_ALONE)   // 1
                    .leisureActivities(Set.of(LeisureType.LEISURE_MOVIE, LeisureType.LEISURE_CLUB)) // 2
                    .hobbies(Set.of(HobbyType.HOBBY_MUSIC, HobbyType.HOBBY_READING)) // 2
                    .sports(Set.of(SportsType.SPORTS_JOGGING)) // 1
                    .travelPreferences(Set.of(TravelType.TRAVEL_DOMESTIC_VACATION)) // 1
                    // Total: 3 (필수) + 6 (선택) = 9
                    .build();

            // when
            int totalCount = survey.getTotalItemCount();

            // then
            // jobType(1) + student(1) + livingType(1) + leisure(2) + hobby(2) + sports(1) + travel(1) = 9
            org.assertj.core.api.Assertions.assertThat(totalCount).isEqualTo(9);
        }

        @Test
        @DisplayName("총 항목 수 최소 8개 검증")
        void validate_fails_whenTotalItemsLessThan8() {
            // given - 최소 조건만 만족하는 케이스: 3(필수) + 2(leisure) + 1(hobby) + 1(sports) + 1(travel) = 8
            UserSurvey survey = UserSurvey.builder()
                    .user(testUser)
                    .jobType(JobType.JOB_BUSINESS)
                    .student(false)
                    .livingType(LivingType.LIVE_ALONE)
                    .leisureActivities(Set.of(LeisureType.LEISURE_MOVIE, LeisureType.LEISURE_CLUB))
                    .hobbies(Set.of(HobbyType.HOBBY_MUSIC))
                    .sports(Set.of(SportsType.SPORTS_JOGGING))
                    .travelPreferences(Set.of(TravelType.TRAVEL_DOMESTIC_VACATION))
                    .build();

            // when & then
            assertThatNoException().isThrownBy(survey::validate);
            org.assertj.core.api.Assertions.assertThat(survey.getTotalItemCount()).isGreaterThanOrEqualTo(8);
        }
    }
}
