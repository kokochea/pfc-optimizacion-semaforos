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
    private double volume;

    private int cycleLen;
    private int m1;
    private int m2;
    private int m3;
    private int m4;
    private int m0;

}
