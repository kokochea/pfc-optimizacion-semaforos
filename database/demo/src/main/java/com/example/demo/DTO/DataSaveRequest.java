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

    private LocalDate recordDate;
    private int hour;
    private String source;

    private double avgWait;
    private double volume;
    private int cycleLen;
    private int m1;
    private int m2;
    private int m3;
    private int m4;
    private int m0;
}
