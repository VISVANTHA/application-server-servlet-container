package shared;

import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

/**
 * Loads branch / FE / BE versions and server configuration.
 */
public final class BuildContext {
    public static final String APPLICATION_NAME = "Java Application Server / Servlet Container";

    private final String frontendJava;
    private final String backendJava;
    private final String branch;
    private final String host;
    private final int port;
    private final String contextPath;

    public BuildContext(String frontendJava, String backendJava, String branch,
                        String host, int port, String contextPath) {
        this.frontendJava = frontendJava;
        this.backendJava = backendJava;
        this.branch = branch;
        this.host = host;
        this.port = port;
        this.contextPath = contextPath == null || contextPath.isEmpty() ? "" : contextPath;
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

    public String getHost() {
        return host;
    }

    public int getPort() {
        return port;
    }

    public String getContextPath() {
        return contextPath;
    }

    public String baseUrl() {
        return "http://" + host + ":" + port + contextPath;
    }

    public VersionInfo toVersionInfo(String status) {
        return new VersionInfo(APPLICATION_NAME, frontendJava, backendJava, branch, status);
    }

    public static BuildContext load(String projectRoot) throws IOException {
        Properties pomProps = new Properties();
        InputStream pomStream = BuildContext.class.getClassLoader()
                .getResourceAsStream("build-context.properties");
        if (pomStream != null) {
            try {
                pomProps.load(pomStream);
            } finally {
                pomStream.close();
            }
        }

        Properties serverProps = new Properties();
        String configPath = projectRoot + "/config/server.properties";
        FileInputStream fis = new FileInputStream(configPath);
        try {
            serverProps.load(fis);
        } finally {
            fis.close();
        }

        String fe = firstNonEmpty(System.getProperty("frontend.java.version"),
                pomProps.getProperty("frontend.java.version"), "8");
        String be = firstNonEmpty(System.getProperty("backend.java.version"),
                pomProps.getProperty("backend.java.version"), "11");
        String branch = firstNonEmpty(System.getProperty("project.branch.name"),
                System.getenv("GIT_BRANCH"),
                pomProps.getProperty("project.branch.name"), "Java_FE8_BE11");
        String host = serverProps.getProperty("server.host", "127.0.0.1");
        int port = Integer.parseInt(serverProps.getProperty("server.port", "18080"));
        String context = serverProps.getProperty("server.context-path", "");
        return new BuildContext(fe, be, branch, host, port, context);
    }

    private static String firstNonEmpty(String... values) {
        for (int i = 0; i < values.length; i++) {
            if (values[i] != null && !values[i].trim().isEmpty()) {
                return values[i].trim();
            }
        }
        return "";
    }
}
