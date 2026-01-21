package com.cihal.api.common.security;

import org.springframework.security.authentication.AbstractAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;

import java.util.Collections;

public class FirebaseAuthenticationToken extends AbstractAuthenticationToken {

    private final FirebaseUserPrincipal principal;

    public FirebaseAuthenticationToken(FirebaseUserPrincipal principal) {
        super(Collections.singletonList(new SimpleGrantedAuthority("ROLE_USER")));
        this.principal = principal;
        setAuthenticated(true);
    }

    @Override
    public Object getCredentials() {
        return null;
    }

    @Override
    public FirebaseUserPrincipal getPrincipal() {
        return principal;
    }
}
