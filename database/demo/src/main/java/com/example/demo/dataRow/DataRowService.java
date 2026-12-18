package com.example.demo.dataRow;

import java.time.LocalDate;
import java.util.List;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import com.example.demo.DTO.DataSaveRequest;
import com.exceptions.NoDataFoundException;

@Service
public class DataRowService {

    @Autowired 
    DataRowRepository drRepository;

 
    public List<DataRow> getDataRowsByDateAndSource(LocalDate date, String source) throws NoDataFoundException {
        List<DataRow> rows = drRepository.findByIdRecordDateAndIdSource(date, source);
    
        if (rows.isEmpty()) {
            throw new NoDataFoundException("No data found for the specified date/hour/source");
        }
        
        return rows;
    }

    public DataRow getDataRowsByDId(TimeSlotId id) throws NoDataFoundException {
        return drRepository.findById(id).orElseThrow(() -> new NoDataFoundException("No data found for the specified date/hour"));
    }

    public List<String> getSources(){
        return drRepository.findDistinctSources();
    }

    private DataRow toEntity(DataSaveRequest req) {
    DataRow row = new DataRow();
    row.setId(new TimeSlotId(req.getDay(), req.getHour(), req.getScenario().strip()));
    row.setAvgWait(req.getAvg_wait_s());
    row.setAvgDelay(req.getAvg_delay_s());
    row.setVolume(req.getVehicles_per_hour());
    row.setCycleLen(req.getAvg_cycle_s());
    row.setM1(req.getGreen_s1_s());
    row.setM2(req.getGreen_s2_s());
    row.setM3(req.getGreen_s3_s());
    row.setM4(req.getGreen_s4_s());
    return row;
    }

    public DataRow dataSave(DataSaveRequest req) {
        return drRepository.save(toEntity(req));
    }

    public List<DataRow> dataSaveAll(List<DataSaveRequest> reqs) {
        return drRepository.saveAll(reqs.stream().map(this::toEntity).toList());
    }
}