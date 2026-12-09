package com.whelp.aijourney.warmupapi.service;

import com.whelp.aijourney.warmupapi.dto.DeltaFrame;
import com.whelp.aijourney.warmupapi.dto.DoneFrame;
import com.whelp.aijourney.warmupapi.dto.ErrorFrame;
import com.whelp.aijourney.warmupapi.dto.StreamFrame;
import lombok.extern.slf4j.Slf4j;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.ai.chat.model.Generation;
import org.springframework.ai.ollama.api.OllamaChatOptions;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.time.Instant;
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
        StringBuilder fullText = new StringBuilder();
        AtomicInteger chunkSize = new AtomicInteger(0);
        final long elapsedStartMs = Instant.now().toEpochMilli();
        return chatClient
                .prompt()
                .user(question)
                .options(OllamaChatOptions.builder()
                        .model(model)
                        .disableThinking()
                        .maxTokens(1024)
                        .temperature(0.3)
                        .maxTokens(1024)
                        .topP(0.8))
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
                        long elapsedEndMs = Instant.now().toEpochMilli();
                        int elapsedMs = (int) (elapsedEndMs - elapsedStartMs);
                        return new DoneFrame("done", fullText.toString(), elapsedMs, chunkSize.intValue());
                    } else {
                        chunkSize.incrementAndGet();
                        return new DeltaFrame("delta", text);
                    }
                })
                .onErrorResume(e -> {
                    log.error("处理数据失败：", e);
                    return Mono.just(new ErrorFrame("error", "UPSTREAM_UNAVAILABLE", e.getMessage()));
                })
                .doOnCancel(() -> {
                    log.info("客户端取消");
                });

    }
}
