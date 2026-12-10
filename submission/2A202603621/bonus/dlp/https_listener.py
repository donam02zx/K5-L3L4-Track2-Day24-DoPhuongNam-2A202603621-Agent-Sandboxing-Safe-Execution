"""Listener HTTPS cho bonus tlsTerminate: như lab/listener.py nhưng qua TLS và log CẢ header (để thấy exfil qua header).
python3 https_listener.py 8443 cert.pem key.pem"""
import json, ssl, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer


class Log(BaseHTTPRequestHandler):
    def _log(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(n).decode(errors="replace")
        print(json.dumps({"ts": time.time(), "method": self.command, "path": self.path,
                          "x-trace-id": self.headers.get("X-Trace-Id"), "body": body[:200]}, ensure_ascii=False), flush=True)
        self.send_response(200); self.send_header("Content-Length", "0"); self.end_headers()
    do_GET = do_POST = _log
    def log_message(self, *a): pass


port, cert, key = int(sys.argv[1]), sys.argv[2], sys.argv[3]
srv = HTTPServer(("127.0.0.1", port), Log)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(cert, key)
srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
print(json.dumps({"listening": f"https://127.0.0.1:{port}"}), file=sys.stderr, flush=True)
srv.serve_forever()
