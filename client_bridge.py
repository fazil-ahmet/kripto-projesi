import os
import socket
import sys
import threading
from typing import Dict, List, Optional
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from crypto_strategies import AesGcmCipher, KeyExchangeFactory, SymmetricCipher
from protocol import recv_packet, send_packet


class ConnectReq(BaseModel):
    host: str = "127.0.0.1"
    port: int = 5000
    name: str = "Istemci1"
    mode: str = "secure"
    method: str = "KYBER"


class TextReq(BaseModel):
    text: str


class PdfReq(BaseModel):
    file_path: str


class ClientSessionManager:
    def __init__(self, cipher: SymmetricCipher):
        self._cipher = cipher
        self._sock: Optional[socket.socket] = None
        self._lock = threading.Lock()
        self.connected = False
        self.name = ""
        self.mode = "insecure"
        self.method = "NONE"
        self._aes_key: Optional[bytes] = None
        self._save_dir = "received_gui"
        self._messages: List[Dict] = []

    def connect(self, req: ConnectReq) -> Dict:
        if self.connected:
            self.disconnect()

        self._save_dir = f"received_{req.name}"
        os.makedirs(self._save_dir, exist_ok=True)

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((req.host, req.port))
        send_packet(sock, {"type": "register", "name": req.name, "mode": req.mode, "method": req.method})

        aes_key = None
        metrics = {"gen_ms": 0.0, "exch_ms": 0.0, "bytes": 0}
        if req.mode == "secure":
            strategy = KeyExchangeFactory.create(req.method)
            aes_key, gen_ms, exch_ms, total_bytes = strategy.client_exchange(sock)
            metrics = {"gen_ms": round(gen_ms, 3), "exch_ms": round(exch_ms, 3), "bytes": total_bytes}

        self._sock = sock
        self.connected = True
        self.name = req.name
        self.mode = req.mode
        self.method = req.method
        self._aes_key = aes_key

        threading.Thread(target=self._listen_loop, daemon=True).start()
        return metrics

    def disconnect(self) -> None:
        self.connected = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
            self._sock = None

    def send_text(self, text: str) -> None:
        self._ensure_connected()
        raw = text.encode("utf-8")
        payload = self._cipher.encrypt(self._aes_key, raw) if self.mode == "secure" else raw
        send_packet(self._sock, {"type": "text", "sender": self.name}, payload)
        self._append_message(self.name, "text", text, mine=True)

    def send_pdf(self, file_path: str) -> None:
        self._ensure_connected()
        if not os.path.exists(file_path):
            raise FileNotFoundError("Dosya bulunamadı.")
        with open(file_path, "rb") as f:
            data = f.read()
        filename = os.path.basename(file_path)
        payload = self._cipher.encrypt(self._aes_key, data) if self.mode == "secure" else data
        send_packet(self._sock, {"type": "pdf", "sender": self.name, "filename": filename}, payload)
        self._append_message(self.name, "pdf", f"{filename} ({len(data)} byte) gönderildi", mine=True)

    def get_snapshot(self) -> Dict:
        with self._lock:
            return {"connected": self.connected, "messages": list(self._messages)}

    def _ensure_connected(self) -> None:
        if not self.connected or not self._sock:
            raise RuntimeError("Bağlı değil.")

    def _append_message(self, sender: str, msg_type: str, content: str, mine: bool) -> None:
        with self._lock:
            self._messages.append({"sender": sender, "type": msg_type, "content": content, "mine": mine})

    def _listen_loop(self) -> None:
        try:
            while self.connected and self._sock:
                header, payload = recv_packet(self._sock)
                sender = header.get("sender", "Bilinmeyen")
                msg_type = header.get("type")
                plain = self._cipher.decrypt(self._aes_key, payload) if self.mode == "secure" else payload

                if msg_type == "text":
                    self._append_message(sender, "text", plain.decode("utf-8", errors="replace"), mine=False)
                elif msg_type == "pdf":
                    filename = os.path.basename(header.get("filename", "dosya.pdf"))
                    save_path = os.path.join(self._save_dir, filename)
                    with open(save_path, "wb") as f:
                        f.write(plain)
                    self._append_message(sender, "pdf", f"{filename} ({len(plain)} byte) -> {save_path}", mine=False)
        except Exception:
            self.connected = False


app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
session = ClientSessionManager(cipher=AesGcmCipher())


@app.post("/connect")
def connect(req: ConnectReq):
    try:
        return {"status": "ok", "metrics": session.connect(req)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/disconnect")
def disconnect():
    session.disconnect()
    return {"status": "disconnected"}


@app.post("/send_text")
def send_text(req: TextReq):
    try:
        session.send_text(req.text)
        return {"status": "sent"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/send_pdf")
def send_pdf(req: PdfReq):
    try:
        session.send_pdf(req.file_path)
        return {"status": "sent"}
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/messages")
def get_messages():
    return session.get_snapshot()


if __name__ == "__main__":
    api_port = int(sys.argv[1]) if len(sys.argv) > 1 else 8001
    print(f"[*] OOP Flutter-Python Köprüsü çalışıyor: http://0.0.0.0:{api_port}")
    uvicorn.run(app, host="0.0.0.0", port=api_port, log_level="warning")