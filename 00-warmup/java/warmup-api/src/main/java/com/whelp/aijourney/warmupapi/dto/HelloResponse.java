package com.whelp.aijourney.warmupapi.dto;

import java.time.Instant;

import com.fasterxml.jackson.annotation.JsonFormat;

public record HelloResponse(

        String name,

        String msesage,

        @JsonFormat(pattern = "yyyy-MM-dd HH:mm:ss", timezone = "GMT+8")
        Instant timestamp
) {}
