package com.cihal.api.exam.application.service;

import com.cihal.api.common.exception.BusinessException;
import com.cihal.api.common.exception.ErrorCode;
import com.cihal.api.exam.application.port.in.ExamUseCase;
import com.cihal.api.exam.application.port.in.dto.ExamSetInfo;
import com.cihal.api.exam.application.port.out.AIServerClient;
import com.cihal.api.exam.application.port.out.AIServerClient.GeneratedQuestionDto;
import com.cihal.api.exam.application.port.out.ExamSetRepository;
import com.cihal.api.exam.application.port.out.QuestionRepository;
import com.cihal.api.exam.domain.model.*;
import com.cihal.api.user.application.port.out.SurveyRepository;
import com.cihal.api.user.domain.model.UserSurvey;
import com.cihal.api.user.domain.model.enums.*;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.*;

@Slf4j
@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class ExamService implements ExamUseCase {

    private static final int EXAM_QUESTION_COUNT = 15;
    private static final int QUESTIONS_PER_TOPIC = 2;
    private static final int UNEXPECTED_QUESTION_COUNT = 3;

    private final QuestionRepository questionRepository;
    private final ExamSetRepository examSetRepository;
    private final SurveyRepository surveyRepository;
    private final AIServerClient aiServerClient;

    @Override
    @Transactional
    public ExamSetInfo createExamSet(Long userId, DifficultyLevel level) {
        log.info("Creating exam set for userId={}, level={}", userId, level);

        List<String> userTopics = getUserTopics(userId);
        List<Question> selectedQuestions = new ArrayList<>();

        // 1. Select questions from user's topics
        for (String topic : userTopics) {
            List<Question> topicQuestions = questionRepository
                    .findRandomUnusedByTopicAndLevel(topic, level, QUESTIONS_PER_TOPIC);

            if (topicQuestions.size() < QUESTIONS_PER_TOPIC) {
                topicQuestions = questionRepository
                        .findRandomByTopicAndLevel(topic, level, QUESTIONS_PER_TOPIC);
            }

            selectedQuestions.addAll(topicQuestions);
        }

        // 2. Add unexpected questions
        List<Question> unexpectedQuestions = questionRepository
                .findRandomByTopicCategoryAndLevel(TopicCategory.UNEXPECTED, level, UNEXPECTED_QUESTION_COUNT);
        selectedQuestions.addAll(unexpectedQuestions);

        // 3. Fallback: Generate questions from AI if not enough
        if (selectedQuestions.size() < EXAM_QUESTION_COUNT) {
            int needed = EXAM_QUESTION_COUNT - selectedQuestions.size();
            log.info("Not enough questions in DB ({}), generating {} from AI",
                    selectedQuestions.size(), needed);
            selectedQuestions.addAll(generateFallbackQuestions(level, needed, userTopics));
        }

        // Shuffle and limit to exact count
        Collections.shuffle(selectedQuestions);
        List<Question> finalQuestions = selectedQuestions.subList(
                0, Math.min(selectedQuestions.size(), EXAM_QUESTION_COUNT));

        // Mark questions as used
        finalQuestions.forEach(Question::markAsUsed);
        questionRepository.saveAll(finalQuestions);

        // Create and save exam set
        ExamSet examSet = ExamSet.builder()
                .userId(userId)
                .difficultyLevel(level)
                .questions(new ArrayList<>(finalQuestions))
                .build();

        examSet = examSetRepository.save(examSet);
        log.info("Created exam set: id={}, questionCount={}", examSet.getId(), examSet.getQuestionCount());

        return ExamSetInfo.from(examSet);
    }

    @Override
    public ExamSetInfo getExamSet(Long examSetId) {
        ExamSet examSet = examSetRepository.findById(examSetId)
                .orElseThrow(() -> new BusinessException(ErrorCode.EXAM_NOT_FOUND));
        return ExamSetInfo.from(examSet);
    }

    @Override
    public List<ExamSetInfo> getExamSetsByUser(Long userId) {
        return examSetRepository.findByUserIdOrderByCreatedAtDesc(userId)
                .stream()
                .map(ExamSetInfo::from)
                .toList();
    }

    @Override
    @Transactional
    public void completeExamSet(Long examSetId) {
        ExamSet examSet = examSetRepository.findById(examSetId)
                .orElseThrow(() -> new BusinessException(ErrorCode.EXAM_NOT_FOUND));
        examSet.complete();
        examSetRepository.save(examSet);
    }

    private List<String> getUserTopics(Long userId) {
        Optional<UserSurvey> surveyOpt = surveyRepository.findByUserId(userId);

        if (surveyOpt.isEmpty()) {
            return getDefaultTopics();
        }

        UserSurvey survey = surveyOpt.get();
        Set<String> topics = new HashSet<>();

        // Map survey selections to question topics
        for (LeisureType leisure : survey.getLeisureActivities()) {
            topics.add(mapLeisureToTopic(leisure));
        }
        for (HobbyType hobby : survey.getHobbies()) {
            topics.add(mapHobbyToTopic(hobby));
        }
        for (SportsType sport : survey.getSports()) {
            topics.add(mapSportToTopic(sport));
        }
        for (TravelType travel : survey.getTravelPreferences()) {
            topics.add(mapTravelToTopic(travel));
        }

        // Add job/living related topics
        topics.add(survey.isStudent() ? "직장/학교" : mapJobToTopic(survey.getJobType()));
        topics.add(mapLivingToTopic(survey.getLivingType()));

        return new ArrayList<>(topics);
    }

    private List<String> getDefaultTopics() {
        return List.of("여행", "음악", "영화", "취미", "건강");
    }

    private String mapLeisureToTopic(LeisureType type) {
        return switch (type) {
            case LEISURE_MOVIE -> "영화";
            case LEISURE_CLUB, LEISURE_CONCERT -> "음악";
            case LEISURE_PARK, LEISURE_BEACH, LEISURE_OUTDOOR -> "공원";
            case LEISURE_CAFE -> "카페/레스토랑";
            case LEISURE_SHOPPING -> "쇼핑";
            case LEISURE_SPORTS_WATCHING -> "운동/헬스";
        };
    }

    private String mapHobbyToTopic(HobbyType type) {
        return switch (type) {
            case HOBBY_MUSIC -> "음악";
            case HOBBY_READING -> "독서";
            case HOBBY_COOKING -> "요리";
            case HOBBY_GAMING -> "기술/인터넷";
            case HOBBY_GARDENING -> "집/주거";
            case HOBBY_PHOTOGRAPHY, HOBBY_CRAFTS -> "취미";
        };
    }

    private String mapSportToTopic(SportsType type) {
        return switch (type) {
            case SPORTS_JOGGING, SPORTS_HIKING, SPORTS_SWIMMING, SPORTS_CYCLING,
                    SPORTS_GYM, SPORTS_YOGA, SPORTS_TEAM ->
                "운동/헬스";
        };
    }

    private String mapTravelToTopic(TravelType type) {
        return switch (type) {
            case TRAVEL_DOMESTIC_VACATION, TRAVEL_OVERSEAS_TRIP,
                    TRAVEL_BUSINESS_TRIP, TRAVEL_CAMPING ->
                "여행";
        };
    }

    private String mapJobToTopic(JobType type) {
        return "직장/학교";
    }

    private String mapLivingToTopic(LivingType type) {
        return "집/주거";
    }

    private List<Question> generateFallbackQuestions(DifficultyLevel level, int count, List<String> topics) {
        List<Question> generated = new ArrayList<>();

        try {
            String topic = topics.isEmpty() ? "여행" : topics.get(0);
            List<GeneratedQuestionDto> dtos = aiServerClient.generateBatch(topic, level, count);

            for (GeneratedQuestionDto dto : dtos) {
                Question question = Question.builder()
                        .questionText(dto.questionText())
                        .questionTextKo(dto.questionTextKo())
                        .topicCategory(dto.topicCategory() != null ? TopicCategory.fromValue(dto.topicCategory())
                                : TopicCategory.UNEXPECTED)
                        .topic(dto.topic())
                        .questionType(QuestionType.fromValue(dto.questionType()))
                        .difficultyLevel(level)
                        .followUpQuestions(dto.followUpQuestions() != null ? dto.followUpQuestions() : List.of())
                        .keyExpressions(dto.keyExpressions() != null ? dto.keyExpressions() : List.of())
                        .sampleAnswerOutline(dto.sampleAnswerOutline())
                        .build();
                generated.add(questionRepository.save(question));
            }
        } catch (Exception e) {
            log.error("Failed to generate fallback questions from AI server", e);
        }

        return generated;
    }
}
