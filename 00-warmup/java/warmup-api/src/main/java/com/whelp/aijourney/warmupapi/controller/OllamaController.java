package com.whelp.aijourney.warmupapi.controller;

import org.springframework.web.bind.annotation.RestController;
import com.whelp.aijourney.warmupapi.dto.OllamaGenerateRequest;

import tools.jackson.databind.JsonNode;
import tools.jackson.databind.ObjectMapper;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.Map;

import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;

/**
 * Ollama模型调用
 */
@RestController
@RequestMapping("/ollama")
public class OllamaController {

    /**
     * 调用本地Ollama生成接口，传参模型服务名称和问题
     * 
     * @param req
     * @return
     * @throws Exception
     */
    @PostMapping("/classify")
    public String invokeOllamaGenerate(@RequestBody OllamaGenerateRequest req) throws Exception {

        String body = String.format("""
                {
                    "model": "%s",
                    "prompt": "%s。请对问题分类，不要任何换行和解释，仅返回JSON。",
                    "format": {
                        "type": "object",
                        "properties": {
                            "category": {
                                "type": "string",
                                "enum": ["故障", "其他"]
                            }
                        },
                        "required": ["category"]
                    },
                    "options": {"temperature": 0, "num_predict": 128},
                    "stream": false,
                    "think": false
                }
                """, req.modelName(), req.question().replace("\"", "\\\""));

        // 新建HTTP连接客户端
        HttpClient httpClient = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(5))
                .build();

        String ollamaGenerateApiUrl = "http://172.17.144.1:11434/api/generate";
        // 构造Ollama生成服务的请求
        HttpRequest httpRequest = HttpRequest.newBuilder()
                .uri(URI.create(ollamaGenerateApiUrl))
                .timeout(Duration.ofSeconds(300))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(body))
                .build();

        HttpResponse<String> httpResponse = httpClient.send(httpRequest, HttpResponse.BodyHandlers.ofString());

        if (httpResponse.statusCode() < 200 || httpResponse.statusCode() >= 300) {
            throw new IllegalStateException(
                    "调用失败，响应码：" + httpResponse.statusCode() + " -> Body：" + httpResponse.body());
        }

        JsonNode respMap = new ObjectMapper().readTree(httpResponse.body());
        if (respMap.has("response")) {
            return respMap.get("response").asString();
        } else {
            throw new IllegalArgumentException("没有response参数 -> " + httpResponse.body());
        }
    }
}
