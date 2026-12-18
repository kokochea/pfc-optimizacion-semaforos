package com.example.demo.simulation;

import java.io.File;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import com.example.demo.DTO.SimulateRequest;

@RestController
public class SimulationController {

    private static final Logger log = LoggerFactory.getLogger(SimulationController.class);

    private static final String SCRIPT = "run_day.py";
    // Python del venv, relativo a simulation.dir. En Windows seria ".venv/Scripts/python.exe".
    private static final String VENV_PYTHON = ".venv/bin/python";

    @Value("${simulation.dir}")
    private String simulationDir;

    // Deben coincidir con las claves de SCENARIOS (scenarios.py) e INCIDENTS (incidents.py).
    @Value("${simulation.scenarios}")
    private Set<String> allowedScenarios;

    @Value("${simulation.incidents}")
    private Set<String> allowedIncidents;

    @Value("${service-api-key}")
    private String serviceApiKey;

    @Value("${traffic.api.url}")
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

        File dir = new File(simulationDir).getCanonicalFile();
        File python = new File(dir, VENV_PYTHON);
        if (!python.canExecute()) {
            log.error("No se encontro el Python del venv: {}", python);
            return ResponseEntity.internalServerError().build();
        }

        List<String> cmd = new ArrayList<>(List.of(
                python.getPath(), SCRIPT,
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

        log.info("Launching simulation: {} (cwd: {})", String.join(" ", cmd), dir);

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
