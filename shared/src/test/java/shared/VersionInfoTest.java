package shared;

import org.junit.Test;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

public class VersionInfoTest {

    @Test
    public void toJsonContainsAssignedVersions() {
        VersionInfo info = new VersionInfo(
                BuildContext.APPLICATION_NAME, "8", "11", "Java_FE8_BE11", "running");
        String json = info.toJson();
        assertTrue(json.contains("\"frontend_java\":\"8\""));
        assertTrue(json.contains("\"backend_java\":\"11\""));
        assertTrue(json.contains("\"branch\":\"Java_FE8_BE11\""));
        assertEquals("8", info.getFrontendJava());
        assertEquals("11", info.getBackendJava());
    }
}