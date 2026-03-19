package com.cihal.api.user.domain.model;

import com.cihal.api.common.exception.SurveyValidationException;
import com.cihal.api.user.domain.model.enums.*;
import jakarta.persistence.*;
import lombok.*;

import java.time.LocalDateTime;
import java.util.HashSet;
import java.util.Set;

@Entity
@Table(name = "user_surveys")
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor(access = AccessLevel.PRIVATE)
@Builder
public class UserSurvey {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    @Setter
    private Long id;

    @OneToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "user_id", unique = true, nullable = false)
    private User user;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private JobType jobType;

    @Column(nullable = false)
    private boolean student;

    @Enumerated(EnumType.STRING)
    private RecentLectureType recentLectureType;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private LivingType livingType;

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(
            name = "user_leisure_activities",
            joinColumns = @JoinColumn(name = "survey_id")
    )
    @Enumerated(EnumType.STRING)
    @Column(name = "leisure_type")
    @Builder.Default
    private Set<LeisureType> leisureActivities = new HashSet<>();

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(
            name = "user_hobbies",
            joinColumns = @JoinColumn(name = "survey_id")
    )
    @Enumerated(EnumType.STRING)
    @Column(name = "hobby_type")
    @Builder.Default
    private Set<HobbyType> hobbies = new HashSet<>();

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(
            name = "user_sports",
            joinColumns = @JoinColumn(name = "survey_id")
    )
    @Enumerated(EnumType.STRING)
    @Column(name = "sports_type")
    @Builder.Default
    private Set<SportsType> sports = new HashSet<>();

    @ElementCollection(fetch = FetchType.EAGER)
    @CollectionTable(
            name = "user_travel_preferences",
            joinColumns = @JoinColumn(name = "survey_id")
    )
    @Enumerated(EnumType.STRING)
    @Column(name = "travel_type")
    @Builder.Default
    private Set<TravelType> travelPreferences = new HashSet<>();

    @Column(nullable = false, updatable = false)
    private LocalDateTime createdAt;

    private LocalDateTime updatedAt;

    @PrePersist
    protected void onCreate() {
        createdAt = LocalDateTime.now();
        updatedAt = LocalDateTime.now();
    }

    @PreUpdate
    protected void onUpdate() {
        updatedAt = LocalDateTime.now();
    }

    public void validate() {
        // Part 1
        if (jobType == null) {
            throw new SurveyValidationException("직업 유형은 필수입니다");
        }
        // Part 2
        if (student && recentLectureType == null) {
            throw new SurveyValidationException("학생인 경우 최근 수강 강의 유형 선택은 필수입니다");
        }
        // Part 3
        if (livingType == null) {
            throw new SurveyValidationException("거주 형태는 필수입니다");
        }
        // Part 4
        if (leisureActivities == null || leisureActivities.size() < 2) {
            throw new SurveyValidationException("여가 활동은 최소 2개 이상 선택해야 합니다");
        }
        if (hobbies == null || hobbies.isEmpty()) {
            throw new SurveyValidationException("취미는 최소 1개 이상 선택해야 합니다");
        }
        if (sports == null || sports.isEmpty()) {
            throw new SurveyValidationException("운동은 최소 1개 이상 선택해야 합니다");
        }
        if (travelPreferences == null || travelPreferences.isEmpty()) {
            throw new SurveyValidationException("여행 선호도는 최소 1개 이상 선택해야 합니다");
        }
        
        if (getPart4ItemCount() < 12) {
            throw new SurveyValidationException("Part 4 문항(여가, 취미, 운동, 여행)에서 총 12개 이상을 선택해야 합니다");
        }
    }

    public int getPart4ItemCount() {
        int count = 0;
        count += (leisureActivities != null) ? leisureActivities.size() : 0;
        count += (hobbies != null) ? hobbies.size() : 0;
        count += (sports != null) ? sports.size() : 0;
        count += (travelPreferences != null) ? travelPreferences.size() : 0;
        return count;
    }

    public int getTotalItemCount() {
        int count = 3; // jobType + student + livingType
        if (student) count++; // recentLectureType
        count += getPart4ItemCount();
        return count;
    }

    public void updateFrom(UserSurvey newSurvey) {
        this.jobType = newSurvey.getJobType();
        this.student = newSurvey.isStudent();
        this.recentLectureType = newSurvey.getRecentLectureType();
        this.livingType = newSurvey.getLivingType();
        this.leisureActivities = new HashSet<>(newSurvey.getLeisureActivities());
        this.hobbies = new HashSet<>(newSurvey.getHobbies());
        this.sports = new HashSet<>(newSurvey.getSports());
        this.travelPreferences = new HashSet<>(newSurvey.getTravelPreferences());
    }
}
