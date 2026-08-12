package backend;

import shared.BuildContext;

import javax.servlet.http.HttpServlet;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import java.io.IOException;

/**
 * Minimal HTML UI for visual FE/BE health and version validation.
 */
public class UiServlet extends HttpServlet {
    private final BuildContext context;
    private final Service service;

    public UiServlet(BuildContext context, Service service) {
        this.context = context;
        this.service = service;
    }

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp) throws IOException {
        String path = req.getRequestURI();
        if (path != null && path.startsWith("/api")) {
            resp.sendError(404);
            return;
        }
        if ("/health".equals(path) || "/version".equals(path)) {
            resp.sendError(404);
            return;
        }
        resp.setContentType("text/html;charset=UTF-8");
        resp.setStatus(200);
        resp.getWriter().write(render());
    }

    private String render() {
        String fe = context.getFrontendJava();
        String be = context.getBackendJava();
        String branch = context.getBranch();
        String server = service.isReady() ? "RUNNING" : "STOPPED";
        String container = service.isReady() ? "READY" : "DOWN";
        return "<!DOCTYPE html>\n"
                + "<html lang=\"en\"><head><meta charset=\"UTF-8\"/>"
                + "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"/>"
                + "<title>Java Application Server / Servlet Container</title>"
                + "<style>"
                + "body{margin:0;font-family:Georgia,'Times New Roman',serif;"
                + "background:linear-gradient(160deg,#0f2a24 0%,#1c4a3d 45%,#d9e8df 100%);"
                + "color:#10231c;min-height:100vh}"
                + "main{max-width:720px;margin:0 auto;padding:3rem 1.25rem}"
                + "h1{font-size:clamp(1.8rem,4vw,2.6rem);color:#f4fff8;margin:0 0 .5rem;"
                + "letter-spacing:.02em}"
                + "p.lead{color:#d7efe4;margin:0 0 2rem;max-width:36rem}"
                + ".panel{background:rgba(255,255,255,.92);padding:1.5rem;border-radius:2px}"
                + "dl{display:grid;grid-template-columns:10rem 1fr;gap:.5rem 1rem;margin:0}"
                + "dt{font-weight:700;color:#245043}dd{margin:0}"
                + "button{margin-top:1.25rem;margin-right:.5rem;background:#0f2a24;color:#f4fff8;"
                + "border:0;padding:.65rem 1rem;cursor:pointer}"
                + "pre{background:#0f2a24;color:#d7efe4;padding:1rem;overflow:auto;"
                + "min-height:6rem}"
                + "</style></head><body><main>"
                + "<h1>Java Application Server / Servlet Container</h1>"
                + "<p class=\"lead\">Frontend talks to the servlet container over HTTP. "
                + "Values below come from the live process.</p>"
                + "<div class=\"panel\">"
                + "<dl>"
                + "<dt>Branch</dt><dd id=\"branch\">" + branch + "</dd>"
                + "<dt>Frontend Java</dt><dd id=\"fe\">" + fe + "</dd>"
                + "<dt>Backend Java</dt><dd id=\"be\">" + be + "</dd>"
                + "<dt>Server</dt><dd id=\"server\">" + server + "</dd>"
                + "<dt>Container</dt><dd id=\"container\">" + container + "</dd>"
                + "</dl>"
                + "<button type=\"button\" onclick=\"probe('/health')\">GET /health</button>"
                + "<button type=\"button\" onclick=\"probe('/version')\">GET /version</button>"
                + "<button type=\"button\" onclick=\"probe('/api/status')\">GET /api/status</button>"
                + "<pre id=\"out\">Ready.</pre>"
                + "</div></main>"
                + "<script>"
                + "async function probe(path){"
                + "const out=document.getElementById('out');"
                + "out.textContent='Loading '+path+'...';"
                + "try{const r=await fetch(path);const t=await r.text();"
                + "out.textContent=r.status+' '+path+'\\n'+t;"
                + "if(path==='/version'){try{const j=JSON.parse(t);"
                + "document.getElementById('fe').textContent=j.frontend_java;"
                + "document.getElementById('be').textContent=j.backend_java;"
                + "document.getElementById('branch').textContent=j.branch;"
                + "document.getElementById('server').textContent="
                + "(j.status==='running'?'RUNNING':'STOPPED');"
                + "document.getElementById('container').textContent="
                + "(j.status==='running'?'READY':'DOWN');}catch(e){}}"
                + "}catch(e){out.textContent=String(e);}}"
                + "</script></body></html>";
    }
}
