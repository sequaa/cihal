package com.cihal.api.common.security;

import lombok.AllArgsConstructor;
import lombok.Getter;

import java.security.Principal;

@Getter
@AllArgsConstructor
public class FirebaseUserPrincipal implements Principal {
    private final String uid;
    private final String email;
    private final String name;
    private final String picture;

    @Override
    public String getName() {
        return name;
    }

    public String getUid() {
        return uid;
    }
}
