import json
import urllib.request
import urllib.parse
import os
from http.server import HTTPServer, BaseHTTPRequestHandler

# Yandex Cloud Translate API
YANDEX_API_KEY = os.environ.get("YANDEX_API_KEY", "")
YANDEX_FOLDER_ID = os.environ.get("YANDEX_FOLDER_ID", "")


def translate_via_yandex(text, source="es", target="ru"):
    if not YANDEX_API_KEY or not YANDEX_FOLDER_ID:
        return None, "нужны YANDEX_API_KEY и YANDEX_FOLDER_ID"
    
    body = json.dumps({
        "folderId": YANDEX_FOLDER_ID,
        "texts": [text],
        "sourceLanguageCode": source,
        "targetLanguageCode": target,
    }).encode("utf-8")
    
    req = urllib.request.Request(
        "https://translate.api.cloud.yandex.net/translate/v2/translate",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Api-Key {YANDEX_API_KEY}",
        },
        method="POST",
    )
    
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            translations = data.get("translations", [])
            if translations and translations[0].get("text"):
                return translations[0]["text"], None
            return None, "пустой ответ от Яндекса"
    except Exception as e:
        return None, str(e)


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
        self.end_headers()
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send(204, b"", "text/plain")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open("index.html", "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        else:
            self._send(404, json.dumps({"error": "not found"}, ensure_ascii=False).encode("utf-8"))

    def do_POST(self):
        if self.path != "/api/translate":
            self._send(404, json.dumps({"error": "not found"}).encode())
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            text = payload.get("text", "")
            source = payload.get("source", "es")
            target = payload.get("target", "ru")
        except Exception as e:
            self._send(400, json.dumps({"error": f"bad request: {e}"}, ensure_ascii=False).encode("utf-8"))
            return
        if not text.strip():
            self._send(400, json.dumps({"error": "пустой текст"}, ensure_ascii=False).encode("utf-8"))
            return
        translated, err = translate_via_yandex(text, source, target)
        if translated is None:
            self._send(502, json.dumps({"error": f"перевод недоступен: {err}"}, ensure_ascii=False).encode("utf-8"))
            return
        self._send(200, json.dumps({"translatedText": translated}, ensure_ascii=False).encode("utf-8"))

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 8001))
    print(f"Serving on port {port}")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
