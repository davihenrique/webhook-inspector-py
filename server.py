import json
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

from credentials_extractor import extract_all, format_credentials

HOST = "0.0.0.0"
PORT = 8765
BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "recebidos"
ENDPOINT = "/envio"
TIMESTAMP_FORMAT = "%Y-%m-%d %H:%M:%S"


class EnvioHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        parsed_url = urlparse(self.path)
        path = parsed_url.path

        if path != ENDPOINT and path != f"{ENDPOINT}/":
            self._respond(404, b'{"error":"not_found"}')
            return

        content_length = int(self.headers.get("Content-Length", 0))
        body_bytes = self.rfile.read(content_length)

        timestamp_label = datetime.now().strftime(TIMESTAMP_FORMAT)
        # Windows não permite ":" no nome da pasta; mantém o formato legível na hora.
        folder_name = timestamp_label.replace(":", "-")
        request_dir = OUTPUT_DIR / folder_name
        if request_dir.exists():
            suffix = 2
            while (OUTPUT_DIR / f"{folder_name}_{suffix}").exists():
                suffix += 1
            request_dir = OUTPUT_DIR / f"{folder_name}_{suffix}"
        request_dir.mkdir(parents=True, exist_ok=True)

        headers_path = request_dir / "headers.txt"
        body_path = request_dir / "body.json"
        credentials_path = request_dir / "credentials.txt"

        headers_text = "\n".join(f"{name}: {value}" for name, value in self.headers.items())
        headers_path.write_text(headers_text, encoding="utf-8")

        try:
            body_text = body_bytes.decode("utf-8")
        except UnicodeDecodeError:
            body_text = body_bytes.decode("latin-1")

        try:
            body_json = json.loads(body_text)
            body_text_formatted = json.dumps(body_json, indent=2, ensure_ascii=False)
        except json.JSONDecodeError:
            body_text_formatted = body_text

        body_path.write_text(body_text_formatted, encoding="utf-8")

        content_type = self.headers.get("Content-Type")
        credentials = extract_all(
            self.headers,
            parsed_url.query,
            body_text,
            content_type,
        )
        credentials_path.write_text(
            format_credentials(credentials),
            encoding="utf-8",
        )

        print(f"[{timestamp_label}] POST {ENDPOINT} -> {request_dir}")
        self._respond(200, b'{"sucesso":true}')

    def _respond(self, status: int, payload: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, format: str, *args) -> None:
        return


def main() -> None:
    server = HTTPServer((HOST, PORT), EnvioHandler)
    print(f"Servidor ativo em http://localhost:{PORT}{ENDPOINT}")
    print(f"Arquivos salvos em: {OUTPUT_DIR}")
    print(f"Formato da pasta: {TIMESTAMP_FORMAT.replace(':', '-')} (um POST por pasta)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando servidor...")
        server.server_close()


if __name__ == "__main__":
    main()
