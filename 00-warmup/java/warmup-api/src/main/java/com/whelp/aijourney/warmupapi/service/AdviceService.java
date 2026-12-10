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
import org.springframework.web.reactive.function.client.WebClientResponseException;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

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
        if (StringUtils.isNotBlank(model)) {
            chatOptions.model(model);
        }
        return chatClient
                .prompt()
                .user(question)
                .options(chatOptions)
                .stream()
                .chatResponse()
                // 将官方API的响应信息转化为业务数据格式StreamFrame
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
                // 剔除每一帧中空文本的数据
                .filter(streamFrame -> {
                    if (streamFrame instanceof DeltaFrame) {
                        return StringUtils.isNotBlank(((DeltaFrame) streamFrame).content());
                    }
                    return true;
                })
                // 只会在正常onComplete执行完后调用此处逻辑，异常不会走，相当于for循环最后追加汇总数据。
                .concatWith(Mono.fromSupplier(() ->
                        new DoneFrame("done", fullText.toString(),
                                streamStat.getElapsedMs(), streamStat.getChunks())))
                // 相当于try-catch捕获的异常处理。
                .onErrorResume(e -> {
                    if (hasConnectTimeoutException(e)) {
                        return Mono.just(new ErrorFrame("error", "UPSTREAM_TIMEOUT", "连接大模型超时"));
                    }else if(e instanceof WebClientResponseException){
                        return Mono.just(new ErrorFrame("error", "UPSTREAM_ERROR", "大模型响应异常"));
                    }
                    return Mono.just(new ErrorFrame("error", "UPSTREAM_UNAVAILABLE", "读取数据失败"));
                })
                // 相当于外部取消事件触发。
                .doOnCancel(() -> {
                    log.info("客户端取消");
                })
                // 不管什么情况，最后都会执行，异常或者正常处理完都会打印日志，相当于try-catch-finally中的finally兜底操作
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
