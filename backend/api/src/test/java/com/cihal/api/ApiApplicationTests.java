package com.cihal.api;

import com.cihal.api.common.config.TestSecurityConfig;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.context.ActiveProfiles;

@Import(TestSecurityConfig.class)
class ApiApplicationTests extends BaseIntegrationTest {

	@Test
	void contextLoads() {
	}

}
