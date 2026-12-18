package com.example.demo.DTO;

import java.time.LocalDate;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

@AllArgsConstructor
@NoArgsConstructor
@Getter
@Setter
public class DataSaveRequest {

    private LocalDate day;
    private int hour;

    private double vehicles_per_hour;
    private double avg_cycle_s;
    private double green_s1_s;
    private double green_s2_s;
    private double green_s3_s;
    private double green_s4_s;
    private double avg_wait_s;
    private double avg_delay_s;
    private String scenario;
    
}
