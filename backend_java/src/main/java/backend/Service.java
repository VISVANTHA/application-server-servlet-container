package backend;

import shared.RequestInfo;
import shared.ResponseInfo;

import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Minimal service + in-memory persistence.
 */
public class Service {
    private final Map<String, String> store = new ConcurrentHashMap<String, String>();
    private final AtomicLong requestCount = new AtomicLong();
    private volatile boolean ready = true;

    public ResponseInfo health() {
        String body = "{"
                + "\"status\":\"healthy\","
                + "\"server\":\"available\","
                + "\"container\":\"" + (ready ? "running" : "stopped") + "\""
                + "}";
        return new ResponseInfo(200, body);
    }

    public ResponseInfo status() {
        String body = "{"
                + "\"server\":\"RUNNING\","
                + "\"container\":\"READY\","
                + "\"requests\":" + requestCount.get() + ","
                + "\"entries\":" + store.size()
                + "}";
        return new ResponseInfo(200, body);
    }

    public ResponseInfo application() {
        String body = "{"
                + "\"name\":\"Java Application Server / Servlet Container\","
                + "\"layer\":\"service\","
                + "\"ready\":" + ready
                + "}";
        return new ResponseInfo(200, body);
    }

    public ResponseInfo handleRequest(RequestInfo request) {
        if (request == null || request.getBody() == null || request.getBody().trim().isEmpty()) {
            throw new IllegalArgumentException("Invalid request body");
        }
        long id = requestCount.incrementAndGet();
        String key = "req-" + id;
        store.put(key, request.getBody());
        String body = "{"
                + "\"id\":\"" + key + "\","
                + "\"accepted\":true,"
                + "\"echo\":" + request.getBody()
                + "}";
        return new ResponseInfo(200, body);
    }

    public void setReady(boolean ready) {
        this.ready = ready;
    }

    public boolean isReady() {
        return ready;
    }

    public long getRequestCount() {
        return requestCount.get();
    }
}
