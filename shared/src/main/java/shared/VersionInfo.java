package shared;

/**
 * Shared version / branch context for FE and BE.
 */
public final class VersionInfo {
    private final String application;
    private final String frontendJava;
    private final String backendJava;
    private final String branch;
    private final String status;

    public VersionInfo(String application, String frontendJava, String backendJava,
                       String branch, String status) {
        this.application = application;
        this.frontendJava = frontendJava;
        this.backendJava = backendJava;
        this.branch = branch;
        this.status = status;
    }

    public String getApplication() {
        return application;
    }

    public String getFrontendJava() {
        return frontendJava;
    }

    public String getBackendJava() {
        return backendJava;
    }

    public String getBranch() {
        return branch;
    }

    public String getStatus() {
        return status;
    }

    public String toJson() {
        return "{"
                + "\"application\":\"" + escape(application) + "\","
                + "\"frontend_java\":\"" + escape(frontendJava) + "\","
                + "\"backend_java\":\"" + escape(backendJava) + "\","
                + "\"branch\":\"" + escape(branch) + "\","
                + "\"status\":\"" + escape(status) + "\""
                + "}";
    }

    private static String escape(String value) {
        if (value == null) {
            return "";
        }
        return value.replace("\\", "\\\\").replace("\"", "\\\"");
    }
}
