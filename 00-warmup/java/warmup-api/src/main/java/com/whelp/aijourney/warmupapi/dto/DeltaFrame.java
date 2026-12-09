package com.whelp.aijourney.warmupapi.dto;

public record DeltaFrame(String type, String content) implements StreamFrame{}