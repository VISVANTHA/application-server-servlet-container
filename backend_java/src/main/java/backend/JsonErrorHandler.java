package backend;

import org.eclipse.jetty.server.Request;
import org.eclipse.jetty.server.handler.ErrorHandler;

import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import java.io.IOException;

/**
 * Centralized JSON error responses for the container.
 */
public class JsonErrorHandler extends ErrorHandler {
    @Override
    public void handle(String target, Request baseRequest, HttpServletRequest request,
                       HttpServletResponse response) throws IOException {
        int code = response.getStatus();
        if (code < 400) {
            code = 500;
        }
        String message;
        if (code == 404) {
            message = "Invalid route";
        } else if (code == 400) {
            message = "Invalid request";
        } else {
            message = "Server exception";
        }
        response.setContentType("application/json;charset=UTF-8");
        response.setStatus(code);
        response.getWriter().write(RequestRouter.error(code, message).getBody());
        baseRequest.setHandled(true);
    }
}
