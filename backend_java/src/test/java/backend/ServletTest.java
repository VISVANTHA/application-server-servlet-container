package backend;

import org.junit.Test;
import shared.BuildContext;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

public class ServletTest {

    @Test
    public void healthServletLifecycleTogglesReady() throws Exception {
        Service service = new Service();
        HealthServlet servlet = new HealthServlet(service);
        servlet.init();
        assertTrue(service.isReady());
        servlet.destroy();
        assertFalse(service.isReady());
    }

    @Test
    public void versionInfoUsesBuildContext() {
        BuildContext ctx = new BuildContext("8", "11", "Java_FE8_BE11",
                "127.0.0.1", 18080, "");
        assertTrue(ctx.toVersionInfo("running").toJson().contains("Java_FE8_BE11"));
    }
}