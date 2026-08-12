package backend;

import shared.BuildContext;

import java.io.File;

public final class BackendApplication {
    private BackendApplication() {
    }

    public static void main(String[] args) throws Exception {
        String root = findProjectRoot();
        BuildContext context = BuildContext.load(root);
        overrideFromArgs(context, args);
        // Rebuild with possible system props set by build
        context = BuildContext.load(root);
        Server server = new Server(context);
        server.start();
        System.out.println("Backend listening on " + context.baseUrl());
        System.out.println("Frontend Java: " + context.getFrontendJava());
        System.out.println("Backend Java: " + context.getBackendJava());
        System.out.println("Branch: " + context.getBranch());
        System.out.println("UI: " + context.baseUrl() + "/");
        Runtime.getRuntime().addShutdownHook(new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    server.stop();
                } catch (Exception ignored) {
                    // ignore
                }
            }
        }));
        Thread.currentThread().join();
    }

    private static void overrideFromArgs(BuildContext ignored, String[] args) {
        for (int i = 0; i < args.length; i++) {
            if (args[i].startsWith("-D") && args[i].contains("=")) {
                String pair = args[i].substring(2);
                int eq = pair.indexOf('=');
                System.setProperty(pair.substring(0, eq), pair.substring(eq + 1));
            }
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