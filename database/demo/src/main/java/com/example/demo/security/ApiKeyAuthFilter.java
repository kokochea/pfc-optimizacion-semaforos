package com.example.demo.security;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.List;

import org.springframework.lang.NonNull;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.filter.OncePerRequestFilter;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/**
 * Lets a trusted backend (the simulation script) call POST /data/save with a shared secret
 * in the X-API-Key header instead of logging in.
 *
 * Deliberately NOT a @Component: SecurityConfig creates it, so Spring Boot does not also
 * register it as a plain servlet filter for every URL.
 */
public class ApiKeyAuthFilter extends OncePerRequestFilter {

    static final String HEADER = "X-API-Key";

    private final byte[] expectedKey;

    public ApiKeyAuthFilter(String expectedKey) {
        if (expectedKey == null || expectedKey.isBlank()) {
            throw new IllegalArgumentException("app.service-api-key must not be empty");
        }
        this.expectedKey = expectedKey.getBytes(StandardCharsets.UTF_8);
    }

    // An API key is only accepted for POST /data/save. Every other endpoint still needs a JWT.
    @Override
    protected boolean shouldNotFilter(@NonNull HttpServletRequest request) {
        return !("POST".equals(request.getMethod()) && "/data/save".equals(request.getServletPath()));
    }

    @Override
    protected void doFilterInternal(@NonNull HttpServletRequest request,
                                    @NonNull HttpServletResponse response,
                                    @NonNull FilterChain filterChain) throws ServletException, IOException {

        String provided = request.getHeader(HEADER);

        // No key sent: carry on, a normal JWT user may still call this endpoint.
        if (provided == null) {
            filterChain.doFilter(request, response);
            return;
        }

        // Constant-time comparison, so response timing doesn't leak how much of the key matched.
        boolean valid = MessageDigest.isEqual(provided.getBytes(StandardCharsets.UTF_8), expectedKey);

        if (!valid) {
            // Write the response directly. response.sendError() would forward to /error,
            // which the security config blocks, and the client would see a 403.
            response.setStatus(HttpServletResponse.SC_UNAUTHORIZED);
            response.setContentType("application/json");
            response.getWriter().write("{\"status\":401,\"error\":\"Unauthorized\",\"message\":\"Invalid API key\"}");
            return;
        }

        SecurityContextHolder.getContext().setAuthentication(
                new UsernamePasswordAuthenticationToken(
                        "simulation-service", null, List.of(new SimpleGrantedAuthority("ROLE_SERVICE"))));

        filterChain.doFilter(request, response);
    }
}
