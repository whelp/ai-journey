package com.whelp.aijourney.warmupapi.dto;

import jakarta.validation.constraints.NotBlank;

public record AdviceRequest(String modelName,
        @NotBlank(message = "问题不可为空") String question
) {}



