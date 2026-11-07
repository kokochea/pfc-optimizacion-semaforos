package com.example.demo.dataRow;

import java.time.LocalDate;
import java.util.List;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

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
    
}