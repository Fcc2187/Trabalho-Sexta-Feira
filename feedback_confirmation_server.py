import json
import os
import smtplib
import ssl
from pathlib import Path
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse


def load_env_file(file_path: Path) -> None:
    if not file_path.exists():
        return

    for raw_line in file_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


BASE_DIR = Path(__file__).resolve().parent
load_env_file(BASE_DIR / ".env")

HOST = os.getenv("FEEDBACK_SERVER_HOST", "127.0.0.1")
PORT = int(os.getenv("FEEDBACK_SERVER_PORT", "8000"))
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM = os.getenv("SMTP_FROM", SMTP_USER)
SMTP_USE_TLS = os.getenv("SMTP_USE_TLS", "true").lower() not in {"0", "false", "no"}
CLUB_NAME = os.getenv("CLUB_NAME", "Sociedade Esportiva Palmeiras")
REPLY_TO = os.getenv("REPLY_TO", "privacidade@palmeiras.com.br")
LOCAL_EMAIL_FALLBACK = os.getenv("LOCAL_EMAIL_FALLBACK", "true").lower() not in {"0", "false", "no"}


def send_confirmation_email(payload: dict) -> None:
    name = payload.get("nome", "Titular")
    recipient = payload.get("email", "")
    protocol = payload.get("protocolo", "")
    request_type = payload.get("tipoSolicitacao", "")
    details = payload.get("detalhes", "")
    mensagem = payload.get("mensagem", "")

    subject = f"Confirmação de recebimento da solicitação - {protocol}"
    text_body = (
        f"Olá, {name}.\n\n"
        f"Recebemos sua solicitação de exercício de direitos de titular encaminhada para {CLUB_NAME}.\n"
        f"Tipo de solicitação: {request_type}\n"
        f"Protocolo: {protocol}\n\n"
        "Obrigado pelo seu feedback. Sua solicitação será analisada pela nossa equipe responsável.\n"
        f"Se precisar de retorno adicional, responda este e-mail ou contate {REPLY_TO}.\n\n"
        f"Detalhes informados:\n{details or 'Sem detalhes adicionais.'}\n"
    )
    html_body = f"""
    <html>
        <body style="font-family: Arial, sans-serif; color: #1b4332; line-height: 1.6;">
            <h2 style="margin: 0 0 12px;">Confirmação de recebimento</h2>
            <p>Olá, <strong>{name}</strong>.</p>
            <p>Recebemos sua solicitação de exercício de direitos de titular encaminhada para <strong>{CLUB_NAME}</strong>.</p>
            <p><strong>Tipo de solicitação:</strong> {request_type}<br>
            <strong>Protocolo:</strong> {protocol}</p>
            <p>Obrigado pelo seu feedback. Sua solicitação será analisada pela nossa equipe responsável.</p>
            <p>Se precisar de retorno adicional, responda este e-mail ou contate <strong>{REPLY_TO}</strong>.</p>
            <hr style="border: 0; border-top: 1px solid #d8e5db; margin: 18px 0;">
            <p style="font-size: 13px; color: #555;"><strong>Detalhes informados:</strong><br>{details or 'Sem detalhes adicionais.'}</p>
            <p style="font-size: 13px; color: #555;"><strong>Mensagem do usuário:</strong><br>{mensagem or 'Sem mensagem.'}</p>
        </body>
    </html>
    """

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = SMTP_FROM
    message["To"] = recipient
    message["Reply-To"] = REPLY_TO
    message.set_content(text_body)
    message.add_alternative(html_body, subtype="html")

    if not SMTP_HOST or not SMTP_USER or not SMTP_PASSWORD or not SMTP_FROM:
        if not LOCAL_EMAIL_FALLBACK:
            raise RuntimeError("SMTP settings are incomplete. Configure SMTP_HOST, SMTP_USER, SMTP_PASSWORD and SMTP_FROM.")

        print("[LOCAL EMAIL Fallback] Confirmation email generated but not sent.")
        print(f"To: {recipient}")
        print(f"Subject: {subject}")
        print(text_body)
        return

    if SMTP_USE_TLS:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as client:
            client.ehlo()
            client.starttls(context=ssl.create_default_context())
            client.ehlo()
            client.login(SMTP_USER, SMTP_PASSWORD)
            client.send_message(message)
    else:
        with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ssl.create_default_context()) as client:
            client.login(SMTP_USER, SMTP_PASSWORD)
            client.send_message(message)


class FeedbackHandler(BaseHTTPRequestHandler):
    def _send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, status_code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self._send_cors_headers()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_cors_headers()
        self.end_headers()

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/send-confirmation":
            self._send_json(404, {"ok": False, "message": "Endpoint not found."})
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length).decode("utf-8")
        try:
            payload = json.loads(raw_body or "{}")
        except json.JSONDecodeError:
            self._send_json(400, {"ok": False, "message": "Invalid JSON."})
            return

        recipient = payload.get("email")
        if not recipient:
            self._send_json(400, {"ok": False, "message": "Missing recipient email."})
            return

        try:
            send_confirmation_email(payload)
        except Exception as exc:
            self._send_json(500, {"ok": False, "message": f"Failed to send confirmation email: {exc}"})
            return

        self._send_json(200, {"ok": True, "message": "E-mail de confirmação enviado com sucesso."})


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), FeedbackHandler)
    print(f"Servidor de confirmação em http://{HOST}:{PORT}")
    print("Configure SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD e SMTP_FROM para enviar e-mail de verdade.")
    print("Sem SMTP configurado, o servidor roda em modo local e apenas registra a confirmação no terminal.")
    server.serve_forever()
