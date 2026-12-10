package com.whelp.aijourney.warmupapi;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import reactor.core.publisher.Hooks;

@SpringBootApplication
public class AiJourneyWarmupApiApplication {

	public static void main(String[] args) {
		Hooks.enableAutomaticContextPropagation();   // reactor.core.publisher.Hooks
		SpringApplication.run(AiJourneyWarmupApiApplication.class, args);
	}

}
