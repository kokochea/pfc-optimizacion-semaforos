package com.example.demo.dataRow;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.example.demo.DTO.DataSaveRequest;
import com.example.demo.DTO.InquiryRequest;
import com.exceptions.NoDataFoundException;

@RestController
@RequestMapping("/data")
public class DataRowController {
    
    @Autowired 
    DataRowService drService;


    @PostMapping("/wazzat")
    public ResponseEntity<Map<String, List<DataRow>>> inquire(@RequestBody InquiryRequest inquiryRequest) throws NoDataFoundException{

        LocalDate recordDate = inquiryRequest.getRecordDate();
        String source = inquiryRequest.getSource();

        List<DataRow> rows = drService.getDataRowsByDateAndSource(recordDate, source);
        
        Map<String, List<DataRow>> res = rows.stream()
        .collect(Collectors.groupingBy( row ->(String) row.getId().getSource() ));

        return ResponseEntity.ok(res);

    }

    @GetMapping("/sources")
    public ResponseEntity<List<String>> sources(){
        List<String> res = drService.getSources();
        return ResponseEntity.ok(res);
    }

    @PostMapping("/save")
    public ResponseEntity<List<DataRow>> save(@RequestBody List<DataSaveRequest> requests) {
        return ResponseEntity.ok(drService.dataSaveAll(requests));
    }
}
