package com.exceptions;


import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.Map;
import java.util.stream.Collectors;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice
public class GlobalExceptionHandler {
    
        @ExceptionHandler(LoginException.class)
        public ResponseEntity<Map<String,Object>> handleLoginException(LoginException ex){
                Map<String,Object> body = new HashMap<>();
                body.put("timestamp", LocalDateTime.now());
                body.put("status",HttpStatus.UNAUTHORIZED.value());
                body.put("error", HttpStatus.UNAUTHORIZED.getReasonPhrase());
                body.put("message", ex.getMessage());
                return ResponseEntity.status(401).body(body);               
        }

        @ExceptionHandler(CreateUserException.class)
        public ResponseEntity<Map<String,Object>> handleCreateUserException(CreateUserException ex){
                Map<String,Object> body = new HashMap<>();
                body.put("timestamp", LocalDateTime.now());
                body.put("status",HttpStatus.BAD_REQUEST.value());
                body.put("error", HttpStatus.BAD_REQUEST.getReasonPhrase());
                body.put("message", ex.getMessage());
                return ResponseEntity.status(400).body(body);   
        }

        @ExceptionHandler(NoDataFoundException.class)
        public ResponseEntity<Map<String,Object>> handleNoDataFoundException(NoDataFoundException ex){
                Map<String,Object> body = new HashMap<>();
                body.put("timestamp", LocalDateTime.now());
                body.put("status",HttpStatus.NOT_FOUND.value());
                body.put("error", HttpStatus.NOT_FOUND.getReasonPhrase());
                body.put("message", ex.getMessage());
                return ResponseEntity.status(404).body(body);   
        }

        @ExceptionHandler(MethodArgumentNotValidException.class)
        public ResponseEntity<Map<String,Object>> handleValidation(MethodArgumentNotValidException ex) {
                String message = ex.getBindingResult().getFieldErrors().stream()
                        .map(e -> e.getField() + " " + e.getDefaultMessage())
                        .collect(Collectors.joining("; "));
                Map<String,Object> body = new HashMap<>();
                body.put("timestamp", LocalDateTime.now());
                body.put("status", HttpStatus.BAD_REQUEST.value());
                body.put("error", HttpStatus.BAD_REQUEST.getReasonPhrase());
                body.put("message", message);
                return ResponseEntity.status(400).body(body);
        }

        @ExceptionHandler(HttpMessageNotReadableException.class)
        public ResponseEntity<Map<String,Object>> handleUnreadable(HttpMessageNotReadableException ex) {
                Map<String,Object> body = new HashMap<>();
                body.put("timestamp", LocalDateTime.now());
                body.put("status", HttpStatus.BAD_REQUEST.value());
                body.put("error", HttpStatus.BAD_REQUEST.getReasonPhrase());
                body.put("message", "Malformed JSON or invalid value (dates must be YYYY-MM-DD)");
                return ResponseEntity.status(400).body(body);
        }
}
