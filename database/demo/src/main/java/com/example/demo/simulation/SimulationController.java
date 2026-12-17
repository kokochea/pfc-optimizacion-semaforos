package com.example.demo.simulation;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import com.example.demo.DTO.SimulateRequest;

@RestController
public class SimulationController {

    private static final String SCRIPT = "run_day.py";

    @Value("${simulation.dir}")
    private String simulationDir;

    // Deben coincidir con las claves de SCENARIOS (scenarios.py) e INCIDENTS (incidents.py).
    @Value("${simulation.scenarios}")
    private Set<String> allowedScenarios;

    @Value("${simulation.incidents}")
    private Set<String> allowedIncidents;

    @Value("${service-api-key}")
    private String serviceApiKey;

    @Value("${traffic.api.url:http://localhost:8081/save}")
    private String trafficApiUrl;

    @PostMapping("/simulate")
    public ResponseEntity<Void> run(@RequestBody SimulateRequest req) throws IOException {

        boolean hasIncident = req.getIncident() != null && !req.getIncident().isBlank();

        if (req.getScenario() == null
                || req.getDay() == null
                || !allowedScenarios.contains(req.getScenario())
                || (req.getSeed() != null && req.getSeed() < 0)
                || (hasIncident && !allowedIncidents.contains(req.getIncident()))) {
            return ResponseEntity.badRequest().build();
        }

        List<String> cmd = new ArrayList<>(List.of(
                "python3", SCRIPT,
                "--escenario", req.getScenario(),
                "--day", req.getDay().toString()));

        if (req.getSeed() != null) {
            cmd.add("--seed");
            cmd.add(req.getSeed().toString());
        }
        if (hasIncident) {
            cmd.add("--incidente");
            cmd.add(req.getIncident());
        }

        File dir = new File(simulationDir).getCanonicalFile();

        ProcessBuilder pb = new ProcessBuilder(cmd);
        pb.directory(dir);
        pb.redirectErrorStream(true);
        pb.redirectOutput(ProcessBuilder.Redirect.appendTo(new File(dir, "run_day.log")));
        pb.environment().put("SERVICE_API_KEY", serviceApiKey);
        pb.environment().put("TRAFFIC_API_URL", trafficApiUrl);
        pb.start();

        return ResponseEntity.accepted().build();
    }
}