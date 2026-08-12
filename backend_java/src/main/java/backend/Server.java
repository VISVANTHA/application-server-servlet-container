package backend;

import org.eclipse.jetty.server.ServerConnector;
import org.eclipse.jetty.servlet.DefaultServlet;
import org.eclipse.jetty.servlet.ServletContextHandler;
import org.eclipse.jetty.servlet.ServletHolder;
import shared.BuildContext;

import java.io.File;

/**
 * Embedded Jetty servlet container: receive → route → lifecycle → respond.
 */
public class Server {
    private final BuildContext context;
    private final Service service;
    private final RequestRouter router;
    private org.eclipse.jetty.server.Server jetty;

    public Server(BuildContext context) {
        this.context = context;
        this.service = new Service();
        this.router = new RequestRouter();
    }

    public Service getService() {
        return service;
    }

    public RequestRouter getRouter() {
        return router;
    }

    public void start() throws Exception {
        jetty = new org.eclipse.jetty.server.Server();
        ServerConnector connector = new ServerConnector(jetty);
        connector.setHost(context.getHost());
        connector.setPort(context.getPort());
        jetty.addConnector(connector);

        ServletContextHandler handler = new ServletContextHandler(ServletContextHandler.SESSIONS);
        handler.setContextPath(context.getContextPath().isEmpty() ? "/" : context.getContextPath());

        HealthServlet healthServlet = new HealthServlet(service);
        VersionServlet versionServlet = new VersionServlet(context, service);
        ApplicationServlet applicationServlet = new ApplicationServlet(service, router);

        router.register("GET", "/health", healthServlet);
        router.register("GET", "/version", versionServlet);
        router.register("GET", "/api/status", applicationServlet);
        router.register("GET", "/api/application", applicationServlet);
        router.register("POST", "/api/request", applicationServlet);

        handler.addServlet(new ServletHolder(healthServlet), "/health");
        handler.addServlet(new ServletHolder(versionServlet), "/version");
        handler.addServlet(new ServletHolder(applicationServlet), "/api/*");
        ServletHolder uiHolder = new ServletHolder(new UiServlet(context, service));
        handler.addServlet(uiHolder, "/ui");
        handler.addServlet(uiHolder, "");

        String staticDir = findStaticDir();
        if (staticDir != null) {
            ServletHolder def = new ServletHolder("default", DefaultServlet.class);
            def.setInitParameter("resourceBase", staticDir);
            def.setInitParameter("dirAllowed", "false");
            def.setInitParameter("pathInfoOnly", "true");
            handler.addServlet(def, "/static/*");
        }

        handler.setErrorHandler(new JsonErrorHandler());

        jetty.setHandler(handler);
        jetty.start();
        service.setReady(true);
    }

    public void stop() throws Exception {
        if (jetty != null) {
            jetty.stop();
            jetty.destroy();
            jetty = null;
        }
        service.setReady(false);
    }

    public boolean isRunning() {
        return jetty != null && jetty.isRunning();
    }

    private static String findStaticDir() {
        String[] candidates = new String[] {
                "frontend_java/src/main/resources/static",
                "../frontend_java/src/main/resources/static"
        };
        for (int i = 0; i < candidates.length; i++) {
            File f = new File(candidates[i]);
            if (f.isDirectory()) {
                return f.getAbsolutePath();
            }
        }
        return null;
    }
}
