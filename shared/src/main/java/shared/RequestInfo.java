package shared;

/**
 * Shared HTTP request DTO.
 */
public final class RequestInfo {
    private final String method;
    private final String path;
    private final String body;

    public RequestInfo(String method, String path, String body) {
        this.method = method;
        this.path = path;
        this.body = body == null ? "" : body;
    }

    public String getMethod() {
        return method;
    }

    public String getPath() {
        return path;
    }

    public String getBody() {
        return body;
    }
}
