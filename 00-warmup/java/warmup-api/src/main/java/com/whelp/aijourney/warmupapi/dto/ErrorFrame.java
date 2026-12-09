package com.whelp.aijourney.warmupapi.dto;

public record ErrorFrame(String type, String code, String message) implements StreamFrame{}