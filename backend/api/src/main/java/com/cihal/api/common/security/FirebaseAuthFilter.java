package com.cihal.api.common.security;

import com.google.firebase.auth.FirebaseAuth;
import com.google.firebase.auth.FirebaseAuthException;
import com.google.firebase.auth.FirebaseToken;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;

@Slf4j
@Component
public class FirebaseAuthFilter extends OncePerRequestFilter {

    private final FirebaseAuth firebaseAuth;
    private final boolean devMode;

    @Autowired
    public FirebaseAuthFilter(
            @Autowired(required = false) FirebaseAuth firebaseAuth,
            @Value("${app.dev-mode:false}") boolean devMode) {
        this.firebaseAuth = firebaseAuth;
        this.devMode = devMode;
        if (firebaseAuth == null) {
            log.warn("FirebaseAuth is not available. Authentication will be skipped.");
        }
        if (devMode) {
            log.warn("Running in DEV MODE. Using development user for authentication.");
        }
    }

    private static final String AUTHORIZATION_HEADER = "Authorization";
    private static final String BEARER_PREFIX = "Bearer ";
    private static final String DEV_HEADER = "X-Dev-User";

    @Override
    protected void doFilterInternal(HttpServletRequest request,
                                    HttpServletResponse response,
                                    FilterChain filterChain) throws ServletException, IOException {

        // Dev mode: authenticate with X-Dev-User header
        if (devMode) {
            String devUserId = request.getHeader(DEV_HEADER);
            if (StringUtils.hasText(devUserId)) {
                FirebaseUserPrincipal principal = new FirebaseUserPrincipal(
                        devUserId,
                        devUserId + "@dev.local",
                        "Dev User",
                        null
                );
                FirebaseAuthenticationToken authentication = new FirebaseAuthenticationToken(principal);
                SecurityContextHolder.getContext().setAuthentication(authentication);
                log.debug("Dev mode: authenticated as user: {}", devUserId);
                filterChain.doFilter(request, response);
                return;
            }
        }

        String token = extractToken(request);

        if (StringUtils.hasText(token) && firebaseAuth != null) {
            try {
                FirebaseToken decodedToken = firebaseAuth.verifyIdToken(token);

                FirebaseUserPrincipal principal = new FirebaseUserPrincipal(
                        decodedToken.getUid(),
                        decodedToken.getEmail(),
                        decodedToken.getName(),
                        decodedToken.getPicture()
                );

                FirebaseAuthenticationToken authentication = new FirebaseAuthenticationToken(principal);
                SecurityContextHolder.getContext().setAuthentication(authentication);

                log.debug("Authenticated user: {}", decodedToken.getUid());
            } catch (FirebaseAuthException e) {
                log.warn("Firebase token verification failed: {}", e.getMessage());
                SecurityContextHolder.clearContext();
            }
        }

        filterChain.doFilter(request, response);
    }

    private String extractToken(HttpServletRequest request) {
        String bearerToken = request.getHeader(AUTHORIZATION_HEADER);
        if (StringUtils.hasText(bearerToken) && bearerToken.startsWith(BEARER_PREFIX)) {
            return bearerToken.substring(BEARER_PREFIX.length());
        }
        return null;
    }
}
