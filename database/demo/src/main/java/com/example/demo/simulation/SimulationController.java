package com.example.demo.simulation;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;
import java.util.stream.Collectors;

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

    // Se puede sobreescribir en application.properties: simulation.scenarios=A,B,C
    @Value("${simulation.scenarios:A,B,C}")
    private Set<String> allowedScenarios;

    @Value("${service-api-key}")
    private String serviceApiKey;

    @Value("${traffic.api.url:http://localhost:8081/save}")
    private String trafficApiUrl;

    @PostMapping("/simulate")
    public ResponseEntity<Void> run(@RequestBody SimulateRequest req) throws IOException {

        if (req.getScenario() == null
                || req.getDay() == null
                || !allowedScenarios.contains(req.getScenario())
                || !validHours(req.getHours())) {
            return ResponseEntity.badRequest().build();
        }

        List<String> cmd = new ArrayList<>(List.of(
                "python3", SCRIPT,
                "--escenario", req.getScenario(),
                "--day", req.getDay().toString()));

        if (req.getHours() != null && !req.getHours().isEmpty()) {
            cmd.add("--hours");
            cmd.add(req.getHours().stream().map(String::valueOf).collect(Collectors.joining(",")));
        }
        if (req.getSeed() != null) {
            cmd.add("--seed");
            cmd.add(req.getSeed().toString());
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

    private static boolean validHours(List<Integer> hours) {
        return hours == null || hours.stream().allMatch(h -> h != null && h >= 0 && h <= 23);
    }
}