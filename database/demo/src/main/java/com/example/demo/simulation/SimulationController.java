package com.example.demo.simulation;

import java.io.File;
import java.io.IOException;
import java.util.Set;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import com.example.demo.DTO.SimulateRequest;

@RestController
public class SimulationController {

    // TODO: ver de deshardcodear esto
    private static final Set<String> ALLOWED_SCENARIOS = Set.of("A", "B", "C");

    @Value("${simulation.dir}")
    private String simulationDir;

    @Value("${service-api-key}")
    private String serviceApiKey;

    @PostMapping("/simulate")
    public ResponseEntity<Void> run(@RequestBody SimulateRequest req) throws IOException {

        if (req.getScenario() == null
                || req.getDay() == null
                || !ALLOWED_SCENARIOS.contains(req.getScenario())) {
            return ResponseEntity.badRequest().build();
        }

        ProcessBuilder pb = new ProcessBuilder(
                "python3", "prueba.py",
                "--escenario", req.getScenario(),
                "--day", req.getDay().toString());

        pb.directory(new File(simulationDir)); // TODO: Ver de meterlo en el .env o asegurase de que funciona el relative path que use. esta en .properties
        pb.redirectErrorStream(true);
        pb.redirectOutput(ProcessBuilder.Redirect.DISCARD); 
        pb.environment().put("SERVICE_API_KEY", serviceApiKey);
        pb.start();

        return ResponseEntity.accepted().build();
    }
}