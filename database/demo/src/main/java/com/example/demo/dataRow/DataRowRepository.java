package com.example.demo.dataRow;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

@Repository
public interface DataRowRepository extends JpaRepository<DataRow, TimeSlotId> {
    public Optional<DataRow> findById(TimeSlotId id);
    public List<DataRow> findByIdRecordDateAndIdSource(LocalDate recordDate, String source);

    @Query("SELECT DISTINCT r.id.source FROM DataRow r")
    List<String> findDistinctSources();
}
