package frontend;

import shared.BuildContext;
import shared.ResponseInfo;
import shared.VersionInfo;

import java.io.File;

/**
 * Frontend entrypoint: call backend, display versions and status.
 */
public final class FrontendApplication {
    private FrontendApplication() {
    }

    public static void main(String[] args) throws Exception {
        String root = findProjectRoot();
        BuildContext context = BuildContext.load(root);
        String base = args.length > 0 ? args[0] : context.baseUrl();
        ServerClient client = new ServerClient(base);

        System.out.println("=========================================");
        System.out.println(BuildContext.APPLICATION_NAME);
        System.out.println("=========================================");
        System.out.println("Branch:");
        System.out.println(context.getBranch());
        System.out.println();
        System.out.println("Frontend Java:");
        System.out.println(context.getFrontendJava());
        System.out.println();
        System.out.println("Backend Java:");
        System.out.println(context.getBackendJava());
        System.out.println();

        ResponseInfo health = client.get("/health");
        ResponseInfo version = client.get("/version");
        ResponseInfo status = client.get("/api/status");

        System.out.println("Server:");
        System.out.println(health.isSuccess() ? "RUNNING" : "DOWN");
        System.out.println();
        System.out.println("Container:");
        System.out.println(status.isSuccess() ? "READY" : "DOWN");
        System.out.println();
        System.out.println("Health:");
        System.out.println(health.getBody());
        System.out.println();
        System.out.println("Version:");
        System.out.println(version.getBody());
        System.out.println();
        System.out.println("Status:");
        System.out.println(status.getBody());

        if (!health.isSuccess() || !version.isSuccess() || !status.isSuccess()) {
            System.exit(1);
        }

        VersionInfo expected = context.toVersionInfo("running");
        if (!version.getBody().contains("\"frontend_java\":\"" + expected.getFrontendJava() + "\"")
                || !version.getBody().contains("\"backend_java\":\"" + expected.getBackendJava() + "\"")) {
            System.err.println("Version endpoint did not match BuildContext FE/BE");
            System.exit(1);
        }
    }

    static String findProjectRoot() {
        File dir = new File(".").getAbsoluteFile();
        while (dir != null) {
            if (new File(dir, "config/server.properties").isFile()
                    && new File(dir, "pom.xml").isFile()) {
                return dir.getAbsolutePath();
            }
            dir = dir.getParentFile();
        }
        return new File(".").getAbsolutePath();
    }
}
