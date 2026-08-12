package frontend;

import shared.RequestInfo;
import shared.ResponseInfo;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.Charset;

/**
 * Thin HTTP client for the servlet container. No backend business logic.
 */
public class ServerClient {
    private final String baseUrl;

    public ServerClient(String baseUrl) {
        if (baseUrl == null || baseUrl.trim().isEmpty()) {
            throw new IllegalArgumentException("baseUrl required");
        }
        this.baseUrl = baseUrl.endsWith("/")
                ? baseUrl.substring(0, baseUrl.length() - 1)
                : baseUrl;
    }

    public ResponseInfo get(String path) throws Exception {
        return exchange(new RequestInfo("GET", path, ""));
    }

    public ResponseInfo post(String path, String body) throws Exception {
        return exchange(new RequestInfo("POST", path, body));
    }

    public ResponseInfo exchange(RequestInfo request) throws Exception {
        URL url = new URL(baseUrl + request.getPath());
        HttpURLConnection conn = (HttpURLConnection) url.openConnection();
        conn.setConnectTimeout(5000);
        conn.setReadTimeout(10000);
        conn.setRequestMethod(request.getMethod());
        conn.setRequestProperty("Accept", "application/json");
        if ("POST".equalsIgnoreCase(request.getMethod())) {
            conn.setDoOutput(true);
            conn.setRequestProperty("Content-Type", "application/json;charset=UTF-8");
            byte[] bytes = request.getBody().getBytes(Charset.forName("UTF-8"));
            OutputStream os = conn.getOutputStream();
            try {
                os.write(bytes);
            } finally {
                os.close();
            }
        }
        int code = conn.getResponseCode();
        InputStream stream = code >= 400 ? conn.getErrorStream() : conn.getInputStream();
        String body = readFully(stream);
        conn.disconnect();
        return new ResponseInfo(code, body);
    }

    private static String readFully(InputStream stream) throws Exception {
        if (stream == null) {
            return "";
        }
        ByteArrayOutputStream bos = new ByteArrayOutputStream();
        byte[] buf = new byte[4096];
        int n;
        while ((n = stream.read(buf)) >= 0) {
            bos.write(buf, 0, n);
        }
        stream.close();
        return new String(bos.toByteArray(), Charset.forName("UTF-8"));
    }
}
