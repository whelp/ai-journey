package com.whelp.aijourney.warmupapi.dto;

public sealed interface StreamFrame permits DeltaFrame, DoneFrame, ErrorFrame{}