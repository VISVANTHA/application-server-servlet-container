package backend;

import shared.RequestInfo;
import shared.ResponseInfo;

import javax.servlet.http.HttpServlet;
import java.util.HashMap;
import java.util.Map;

/**
 * Maps method+path to servlet handlers with centralized errors.
 */
public class RequestRouter {
    private final Map<String, HttpServlet> routes = new HashMap<String, HttpServlet>();

    public void register(String method, String path, HttpServlet servlet) {
        routes.put(key(method, path), servlet);
    }

    public HttpServlet resolve(String method, String path) {
        return routes.get(key(method, normalize(path)));
    }

    public ResponseInfo route(RequestInfo request, Service service) {
        try {
            if (request == null || request.getMethod() == null || request.getPath() == null) {
                return error(400, "Invalid request");
            }
            String path = normalize(request.getPath());
            String method = request.getMethod().toUpperCase();
            HttpServlet servlet = resolve(method, path);
            if (servlet == null) {
                return error(404, "Invalid route: " + method + " " + path);
            }
            if ("GET".equals(method) && "/health".equals(path)) {
                return service.health();
            }
            if ("GET".equals(method) && "/api/status".equals(path)) {
                return service.status();
            }
            if ("GET".equals(method) && "/api/application".equals(path)) {
                return service.application();
            }
            if ("POST".equals(method) && "/api/request".equals(path)) {
                return service.handleRequest(request);
            }
            if ("GET".equals(method) && "/version".equals(path)) {
                return new ResponseInfo(200, "{\"routed\":true}");
            }
            return error(500, "Server exception: unhandled mapped route");
        } catch (IllegalArgumentException ex) {
            return error(400, "Invalid request: " + ex.getMessage());
        } catch (RuntimeException ex) {
            return error(500, "Service exception: " + ex.getMessage());
        }
    }

    public static ResponseInfo error(int code, String message) {
        String body = "{\"error\":\"" + message.replace("\"", "'") + "\"}";
        return new ResponseInfo(code, body);
    }

    private static String key(String method, String path) {
        return method.toUpperCase() + " " + normalize(path);
    }

    private static String normalize(String path) {
        if (path == null || path.isEmpty()) {
            return "/";
        }
        int q = path.indexOf('?');
        if (q >= 0) {
            path = path.substring(0, q);
        }
        if (path.length() > 1 && path.endsWith("/")) {
            path = path.substring(0, path.length() - 1);
        }
        return path;
    }
}
