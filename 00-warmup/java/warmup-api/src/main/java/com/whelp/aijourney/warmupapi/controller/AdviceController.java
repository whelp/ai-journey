package com.whelp.aijourney.warmupapi.controller;

import jakarta.validation.Valid;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

import com.whelp.aijourney.warmupapi.dto.AdviceRequest;
import com.whelp.aijourney.warmupapi.dto.StreamFrame;
import com.whelp.aijourney.warmupapi.service.AdviceService;

import reactor.core.publisher.Flux;

/**
 * 大模型建议控制器
 * AdviceController
 */
@RestController
public class AdviceController {

    private final AdviceService adviceService;

    public AdviceController(AdviceService adviceService){
        this.adviceService = adviceService;
    }

    @PostMapping(value = "/ollama/advice/stream", produces=MediaType.TEXT_EVENT_STREAM_VALUE)
    public Flux<StreamFrame> adviceStream(@Valid @RequestBody AdviceRequest adviceRequest){
        return this.adviceService.streamAdvice(adviceRequest.modelName(), adviceRequest.question());
    }
}
