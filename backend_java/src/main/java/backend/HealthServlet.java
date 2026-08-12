package backend;

import shared.ResponseInfo;

import javax.servlet.ServletException;
import javax.servlet.http.HttpServlet;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import java.io.IOException;

public class HealthServlet extends HttpServlet {
    private final Service service;

    public HealthServlet(Service service) {
        this.service = service;
    }

    @Override
    public void init() throws ServletException {
        super.init();
        service.setReady(true);
    }

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        write(resp, service.health());
    }

    @Override
    public void destroy() {
        service.setReady(false);
        super.destroy();
    }

    static void write(HttpServletResponse resp, ResponseInfo info) throws IOException {
        resp.setStatus(info.getStatusCode());
        resp.setContentType("application/json;charset=UTF-8");
        resp.getWriter().write(info.getBody());
    }
}
