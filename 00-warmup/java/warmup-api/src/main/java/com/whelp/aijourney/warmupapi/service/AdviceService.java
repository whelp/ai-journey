package com.whelp.aijourney.warmupapi.service;

import com.whelp.aijourney.warmupapi.dto.DeltaFrame;
import com.whelp.aijourney.warmupapi.dto.DoneFrame;
import com.whelp.aijourney.warmupapi.dto.ErrorFrame;
import com.whelp.aijourney.warmupapi.dto.StreamFrame;
import com.whelp.aijourney.warmupapi.dto.StreamStat;

import lombok.extern.slf4j.Slf4j;

import org.apache.commons.lang3.StringUtils;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.ai.chat.model.Generation;
import org.springframework.ai.ollama.api.OllamaChatOptions;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.time.Instant;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.function.Function;

/**
 * 大模型建议服务
 * AdviceService
 */
@Service
@Slf4j
public class AdviceService {

    private final ChatClient chatClient;

    public AdviceService(ChatClient.Builder chatClientBuilder) {
        this.chatClient = chatClientBuilder.build();
    }

    /**
     * 流式建议
     *
     * @param model
     * @param question
     * @return
     */
    public Flux<StreamFrame> streamAdvice(String model, String question) {
        log.info("处理问题建议：「{}」", question);
        StringBuilder fullText = new StringBuilder();
        StreamStat streamStat = new StreamStat(System.currentTimeMillis());
        OllamaChatOptions.Builder chatOptions = OllamaChatOptions.builder();
        if(StringUtils.isNotBlank(fullText)){
            chatOptions.model(model);
        }
        return chatClient
                .prompt()
                .user(question)
                .options(chatOptions)
                .stream()
                .chatResponse()
                .map((Function<ChatResponse, StreamFrame>) chatResponse -> {
                    Generation result = chatResponse.getResult();
                    if (result == null) {
                        return new ErrorFrame("error", "UPSTREAM_UNAVAILABLE", "读取数据流失败");
                    }
                    String finishReason = result.getMetadata().getFinishReason();
                    String text = result.getOutput().getText();
                    fullText.append(text);
                    if ("stop".equals(finishReason)) {
                        streamStat.setElapsedEndMs(System.currentTimeMillis());
                        return new DoneFrame("done", fullText.toString(), streamStat.getElapsedMs(), streamStat.getChunks());
                    } else {
                        streamStat.setChunks(streamStat.getChunks() + 1);
                        return new DeltaFrame("delta", text);
                    }
                })
                .onErrorResume(e -> {
                    log.error("处理数据失败：", e);
                    return Mono.just(new ErrorFrame("error", "UPSTREAM_UNAVAILABLE", e.getMessage()));
                })
                .doOnCancel(() -> {
                    log.info("客户端取消");
                })
                .doFinally(s -> {
                    streamStat.setElapsedEndMs(System.currentTimeMillis());
                    log.info("处理问题结束，模型: {}, 帧数: {}, 耗时: {}结束状态, 耗时：",
                        chatOptions.build().getModel(),
                        streamStat.getChunks(),
                        streamStat.getElapsedMs(),
                        s.name());
                });

    }
}
