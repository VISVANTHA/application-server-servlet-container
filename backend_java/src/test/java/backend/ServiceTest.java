package backend;

import org.junit.Test;
import shared.RequestInfo;
import shared.ResponseInfo;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

public class ServiceTest {

    @Test
    public void healthAndHandleRequest() {
        Service service = new Service();
        ResponseInfo health = service.health();
        assertEquals(200, health.getStatusCode());
        assertTrue(health.getBody().contains("\"status\":\"healthy\""));

        ResponseInfo accepted = service.handleRequest(
                new RequestInfo("POST", "/api/request", "{\"ping\":true}"));
        assertEquals(200, accepted.getStatusCode());
        assertTrue(accepted.getBody().contains("accepted"));
        assertEquals(1L, service.getRequestCount());
    }
}
