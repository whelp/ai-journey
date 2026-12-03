package com.whelp.aijourney.warmupapi.controller;

import java.time.Instant;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

import com.whelp.aijourney.warmupapi.dto.HelloResponse;

@RestController 
public class HelloController {


    @GetMapping(path = "/hello")
    public HelloResponse hello() {
        HelloResponse baseResponse = new HelloResponse("test", "This is a test", Instant.now());
        return baseResponse;
    }
}
