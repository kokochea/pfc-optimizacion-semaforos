package com.example.demo.dataRow;

import jakarta.persistence.Entity;
import jakarta.persistence.Table;
import jakarta.persistence.EmbeddedId;
import lombok.AllArgsConstructor;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

@Entity
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Table(name="data_row")
public class DataRow {
    
    @EmbeddedId
    private TimeSlotId id;
    
    private double avgWait;
    private double avgDelay;
    private double volume;

    private double cycleLen;
    private double m1;
    private double m2;
    private double m3;
    private double m4;

}
