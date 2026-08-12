package backend;

import shared.BuildContext;
import shared.VersionInfo;

import javax.servlet.http.HttpServlet;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import java.io.IOException;

public class VersionServlet extends HttpServlet {
    private final BuildContext context;
    private final Service service;

    public VersionServlet(BuildContext context, Service service) {
        this.context = context;
        this.service = service;
    }

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        String status = service.isReady() ? "running" : "stopped";
        VersionInfo info = context.toVersionInfo(status);
        resp.setStatus(200);
        resp.setContentType("application/json;charset=UTF-8");
        resp.getWriter().write(info.toJson());
    }
}
