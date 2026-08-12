package backend;

import org.junit.Test;
import shared.RequestInfo;
import shared.ResponseInfo;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

public class RequestRouterTest {

    @Test
    public void routesHealthAndRejectsUnknown() {
        Service service = new Service();
        RequestRouter router = new RequestRouter();
        router.register("GET", "/health", new HealthServlet(service));

        ResponseInfo health = router.route(new RequestInfo("GET", "/health", ""), service);
        assertEquals(200, health.getStatusCode());
        assertTrue(health.getBody().contains("healthy"));

        ResponseInfo missing = router.route(new RequestInfo("GET", "/nope", ""), service);
        assertEquals(404, missing.getStatusCode());
    }

    @Test
    public void invalidBodyReturns400() {
        Service service = new Service();
        RequestRouter router = new RequestRouter();
        router.register("POST", "/api/request", new ApplicationServlet(service, router));
        ResponseInfo bad = router.route(new RequestInfo("POST", "/api/request", ""), service);
        assertEquals(400, bad.getStatusCode());
    }
}
