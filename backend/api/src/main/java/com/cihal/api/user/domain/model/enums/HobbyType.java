package com.cihal.api.user.domain.model.enums;

import lombok.Getter;
import lombok.RequiredArgsConstructor;

@Getter
@RequiredArgsConstructor
public enum HobbyType {
    HOBBY_MUSIC("Listening to Music/Playing Instruments"),
    HOBBY_READING("Reading"),
    HOBBY_COOKING("Cooking"),
    HOBBY_GAMING("Playing Video Games"),
    HOBBY_GARDENING("Gardening"),
    HOBBY_PHOTOGRAPHY("Photography"),
    HOBBY_CRAFTS("Arts and Crafts");

    private final String description;
}
