package com.whelp.aijourney.warmupapi.service;

import com.whelp.aijourney.warmupapi.dto.*;
import io.netty.channel.ConnectTimeoutException;
import lombok.extern.slf4j.Slf4j;
import org.apache.commons.lang3.StringUtils;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.model.ChatResponse;
import org.springframework.ai.chat.model.Generation;
import org.springframework.ai.ollama.api.OllamaChatOptions;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClientRequestException;
import org.springframework.web.reactive.function.client.WebClientResponseException;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

import java.util.function.Function;
import java.util.function.Predicate;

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
        if (StringUtils.isNotBlank(model)) {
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
                        return new DeltaFrame("delta", null);
                    }
                    String text = result.getOutput().getText();
                    if (StringUtils.isNotBlank(text)) {
                        fullText.append(text);
                        streamStat.setChunks(streamStat.getChunks() + 1);
                    }
                    return new DeltaFrame("delta", text);
                })
                .filter(streamFrame -> {
                    if (streamFrame instanceof DeltaFrame) {
                        return StringUtils.isNotBlank(((DeltaFrame) streamFrame).content());
                    }
                    return true;
                })
                .concatWith(Mono.fromSupplier(() -> {
                            streamStat.setElapsedEndMs(System.currentTimeMillis());
                            return new DoneFrame("done", fullText.toString(),
                                    streamStat.getElapsedMs(), streamStat.getChunks());
                        }))
                .onErrorResume(e -> {
                    if (hasConnectTimeoutException(e)) {
                        return Mono.just(new ErrorFrame("error", "UPSTREAM_TIMEOUT", "连接大模型超时"));
                    }else if(e instanceof WebClientResponseException){
                        return Mono.just(new ErrorFrame("error", "UPSTREAM_ERROR", "大模型响应异常"));
                    }
                    return Mono.just(new ErrorFrame("error", "UPSTREAM_UNAVAILABLE", "读取数据失败"));
                })
                .doOnCancel(() -> {
                    log.info("客户端取消");
                })
                .doFinally(s -> {
                    streamStat.setElapsedEndMs(System.currentTimeMillis());
                    log.info("处理问题结束，模型: {}, 帧数: {}, 耗时: {}，结束状态：{}",
                            chatOptions.build().getModel(),
                            streamStat.getChunks(),
                            streamStat.getElapsedMs(),
                            s.name());
                });

    }

    /**
     * 判断异常是否为超时异常
     * @param e
     * @return
     */
    private boolean hasConnectTimeoutException(Throwable e) {
        if (e instanceof ConnectTimeoutException) {
            return true;
        } else if (e.getCause() != null) {
            return hasConnectTimeoutException(e.getCause());
        } else {
            return false;
        }
    }
}
