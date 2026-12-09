package com.whelp.aijourney.warmupapi.dto;

import lombok.Getter;
import lombok.Setter;

/**
 * 统计信息
 * StreamStat
 * @param model
 * @param elapsedMs
 * @param chunks
 * @param status
 */
@Getter
@Setter
public class StreamStat {

    public StreamStat(long elapsedStartMs){
        this.elapsedStartMs = elapsedStartMs;
    }

    private long elapsedStartMs;
    private long elapsedEndMs;
    private int elapsedMs;
    private int chunks;

    public int getElapsedStartMs(){
        return (int) (this.elapsedEndMs - this.elapsedStartMs);
    };
}
