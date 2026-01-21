package com.cihal.api.user.application.service;

import com.cihal.api.common.exception.UserNotFoundException;
import com.cihal.api.user.application.port.in.GetSurveyUseCase;
import com.cihal.api.user.application.port.in.SaveSurveyUseCase;
import com.cihal.api.user.application.port.in.dto.SurveyCommand;
import com.cihal.api.user.application.port.in.dto.SurveyInfo;
import com.cihal.api.user.application.port.out.SurveyRepository;
import com.cihal.api.user.application.port.out.UserRepository;
import com.cihal.api.user.domain.model.User;
import com.cihal.api.user.domain.model.UserSurvey;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Optional;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class SurveyService implements SaveSurveyUseCase, GetSurveyUseCase {

    private final SurveyRepository surveyRepository;
    private final UserRepository userRepository;

    @Override
    @Transactional
    public SurveyInfo saveSurvey(Long userId, SurveyCommand command) {
        User user = userRepository.findById(userId)
                .orElseThrow(() -> new UserNotFoundException(userId));

        UserSurvey newSurvey = command.toEntity(user);
        newSurvey.validate();

        Optional<UserSurvey> existingSurvey = surveyRepository.findByUserId(userId);

        UserSurvey surveyToSave;
        if (existingSurvey.isPresent()) {
            surveyToSave = existingSurvey.get();
            surveyToSave.updateFrom(newSurvey);
        } else {
            surveyToSave = newSurvey;
        }

        return SurveyInfo.from(surveyRepository.save(surveyToSave));
    }

    @Override
    public Optional<SurveyInfo> getSurvey(Long userId) {
        return surveyRepository.findByUserId(userId)
                .map(SurveyInfo::from);
    }
}
