package com.example.demo.DTO;

import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

@AllArgsConstructor
@NoArgsConstructor
@Getter
@Setter
public class SimulateRequest { // TODO: Hacer la reqest con lo que sumo necesita
    private String scenario;
    private String day;
}
