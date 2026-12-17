package com.example.demo.DTO;

import java.time.LocalDate;

public class SimulateRequest {

    private String scenario;     // clave de SCENARIOS en scenarios.py
    private LocalDate day;       // "YYYY-MM-DD"
    private Integer seed;        // opcional (el script usa 1 por defecto)
    private String incident;     // opcional: clave de INCIDENTS en incidents.py

    public String getScenario() { return scenario; }
    public void setScenario(String scenario) { this.scenario = scenario; }

    public LocalDate getDay() { return day; }
    public void setDay(LocalDate day) { this.day = day; }

    public Integer getSeed() { return seed; }
    public void setSeed(Integer seed) { this.seed = seed; }

    public String getIncident() { return incident; }
    public void setIncident(String incident) { this.incident = incident; }
}
