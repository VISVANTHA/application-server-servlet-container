package backend;

import shared.RequestInfo;
import shared.ResponseInfo;

import javax.servlet.ServletException;
import javax.servlet.http.HttpServlet;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import java.io.BufferedReader;
import java.io.IOException;

public class ApplicationServlet extends HttpServlet {
    private final Service service;
    private final RequestRouter router;

    public ApplicationServlet(Service service, RequestRouter router) {
        this.service = service;
        this.router = router;
    }

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        String path = req.getRequestURI();
        ResponseInfo info = router.route(new RequestInfo("GET", path, ""), service);
        HealthServlet.write(resp, info);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        String body = readBody(req);
        ResponseInfo info = router.route(
                new RequestInfo("POST", req.getRequestURI(), body), service);
        HealthServlet.write(resp, info);
    }

    private static String readBody(HttpServletRequest req) throws IOException {
        StringBuilder sb = new StringBuilder();
        BufferedReader reader = req.getReader();
        String line;
        while ((line = reader.readLine()) != null) {
            sb.append(line);
        }
        return sb.toString();
    }
}