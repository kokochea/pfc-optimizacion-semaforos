package com.example.demo;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication(scanBasePackages = {"com.example.demo", "com.exceptions"})
public class MyJavaAppApplication {

	public static void main(String[] args) {
		SpringApplication.run(MyJavaAppApplication.class, args);
	}

}

//TODO: Sacarle manager para generalizar esta wea

//TODO: Hacer las funciones de el user service (crear user, etc)