package frontend;

import org.junit.Test;
import shared.ResponseInfo;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

public class ServerClientTest {

    @Test
    public void rejectsEmptyBaseUrl() {
        try {
            new ServerClient(" ");
        } catch (IllegalArgumentException ex) {
            assertTrue(ex.getMessage().contains("baseUrl"));
            return;
        }
        throw new AssertionError("expected IllegalArgumentException");
    }

    @Test
    public void stripsTrailingSlash() throws Exception {
        // Exercise constructor normalization without network.
        ServerClient client = new ServerClient("http://127.0.0.1:18080/");
        assertEquals("http://127.0.0.1:18080", clientBase(client));
    }

    private static String clientBase(ServerClient client) throws Exception {
        java.lang.reflect.Field field = ServerClient.class.getDeclaredField("baseUrl");
        field.setAccessible(true);
        return (String) field.get(client);
    }

    @Test
    public void responseInfoSuccessHelper() {
        assertTrue(new ResponseInfo(200, "{}").isSuccess());
    }
}
