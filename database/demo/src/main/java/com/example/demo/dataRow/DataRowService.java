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

    public DataRow dataSave(DataSaveRequest req) { // TODO: Ver si es necesario agregar algun checkeo extra
        DataRow row = new DataRow();
        row.setId(new TimeSlotId(req.getRecordDate(), req.getHour(), req.getSource().strip()));
        row.setAvgWait(req.getAvgWait());
        row.setVolume(req.getVolume());
        row.setCycleLen(req.getCycleLen());
        row.setM0(req.getM0());
        row.setM1(req.getM1());
        row.setM2(req.getM2());
        row.setM3(req.getM3());
        row.setM4(req.getM4());
        return drRepository.save(row);
    }
}