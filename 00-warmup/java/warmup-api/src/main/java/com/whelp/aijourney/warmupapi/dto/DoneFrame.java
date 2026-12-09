package com.whelp.aijourney.warmupapi.dto;

public record DoneFrame(String type, String content, Integer elapsedMs, Integer chunks) implements StreamFrame{}