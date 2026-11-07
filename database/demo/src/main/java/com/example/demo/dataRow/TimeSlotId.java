package com.example.demo.dataRow;
import jakarta.persistence.Embeddable;
import lombok.Getter;

import java.io.Serializable;
import java.time.LocalDate;
import java.util.Objects;

@Getter 
@Embeddable
public class TimeSlotId implements Serializable {

    private LocalDate recordDate;
    private int hour;
    private String source;

    public TimeSlotId() {}

    public TimeSlotId(LocalDate recordDate, int hour, String source) {
        this.recordDate = recordDate;
        this.hour = hour;
        this.source = source;
    }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (o == null || getClass() != o.getClass()) return false;
        TimeSlotId that = (TimeSlotId) o;
        return hour == that.hour && 
            Objects.equals(source, that.source) &&
               Objects.equals(recordDate, that.recordDate);
    }

    @Override
    public int hashCode() {
        return Objects.hash(recordDate, hour, source);
    }
}