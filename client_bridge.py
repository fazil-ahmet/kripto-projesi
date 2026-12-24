import base64
import json
import os
import socket
import threading
import time
from typing import List, Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from protocol import recv_packet, send_packet
from crypto_strategies import KeyExchangeFactory
from aes_engine import encrypt_aes, decrypt_aes


class BridgeClient:
    def __init__(self):
        self._sock: Optional[socket.socket] = None
        self._aes_key: bytes = b""
        self.connected: bool = False
        self.mode: str = "secure"
        self.method: str = "ECDH"
        self.aes_mode: str = "manual"  # "manual" veya "library"
        self.name: str = "İstemci"
        self.metrics: dict = {"gen_ms": 0.0, "exch_ms": 0.0, "packet_bytes": 0}
        self.messages: List[dict] = []
        self._lock = threading.Lock()

    def connect(self, host: str, port: int, name: str, mode: str, method: str, aes_mode: str = "manual"):
        self.disconnect()
        self.name = name
        self.mode = mode
        self.method = method if mode == "secure" else "NONE"
        self.aes_mode = aes_mode if mode == "secure" else "manual"

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((host, port))
        self._sock = sock

        send_packet(sock, {
            "type": "hello",
            "name": self.name,
            "mode": self.mode,
            "method": self.method,
            "aes_mode": self.aes_mode,
        })

        if self.mode == "secure":
            strategy = KeyExchangeFactory.create(self.method)
            aes_key, gen_ms, exch_ms, total_bytes = strategy.client_exchange(sock)
            self._aes_key = aes_key
            self.metrics = {
                "gen_ms": round(gen_ms, 2),
                "exch_ms": round(exch_ms, 2),
                "packet_bytes": total_bytes,
            }
        else:
            self._aes_key = b""
            self.metrics = {"gen_ms": 0.0, "exch_ms": 0.0, "packet_bytes": 64}

        self.connected = True
        threading.Thread(target=self._listen_loop, daemon=True).start()

    def disconnect(self):
        self.connected = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
            self._sock = None

    def send_text(self, content: str):
        if not self.connected or not self._sock:
            raise RuntimeError("Sunucuya bağlı değilsiniz.")
        packet = {"type": "text", "sender": self.name, "content": content}
        raw = json.dumps(packet).encode("utf-8")
        payload = encrypt_aes(self._aes_key, raw, self.aes_mode) if self.mode == "secure" else raw
        send_packet(self._sock, {"type": "msg"}, payload)
        self._append_msg(sender=self.name, content=content, is_me=True, msg_type="text")

    def send_pdf(self, filename: str, file_b64: str):
        if not self.connected or not self._sock:
            raise RuntimeError("Sunucuya bağlı değilsiniz.")
        packet = {"type": "pdf", "sender": self.name, "filename": filename, "data": file_b64}
        data = json.dumps(packet).encode("utf-8")
        payload = encrypt_aes(self._aes_key, data, self.aes_mode) if self.mode == "secure" else data
        send_packet(self._sock, {"type": "msg"}, payload)
        self._append_msg(
            sender=self.name,
            content=f"PDF Gönderildi: {filename}",
            is_me=True,
            msg_type="pdf",
            filename=filename,
            file_b64=file_b64,
        )

    def _listen_loop(self):
        while self.connected and self._sock:
            try:
                header, payload = recv_packet(self._sock)
                if not header:
                    break
                plain = decrypt_aes(self._aes_key, payload, self.aes_mode) if self.mode == "secure" else payload
                obj = json.loads(plain.decode("utf-8"))
                msg_type = obj.get("type", "text")
                sender = obj.get("sender", "Karşı Taraf")
                if msg_type == "pdf":
                    self._append_msg(
                        sender=sender,
                        content=f"PDF Alındı: {obj.get('filename', 'belge.pdf')}",
                        is_me=False,
                        msg_type="pdf",
                        filename=obj.get("filename"),
                        file_b64=obj.get("data"),
                    )
                else:
                    self._append_msg(sender=sender, content=obj.get("content", ""), is_me=False, msg_type="text")
            except Exception:
                break
        self.connected = False

    def _append_msg(self, sender: str, content: str, is_me: bool, msg_type: str, filename: str = None, file_b64: str = None):
        with self._lock:
            self.messages.append({
                "sender": sender,
                "content": content,
                "is_me": is_me,
                "type": msg_type,
                "filename": filename,
                "file_b64": file_b64,
                "pdf_b64": file_b64,
                "file_base64": file_b64,
                "data": file_b64,
                "timestamp": time.strftime("%H:%M:%S"),
            })


bridge = BridgeClient()
app = FastAPI(title="KTÜ Kripto İstemci Köprüsü")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class ConnectReq(BaseModel):
    host: str = "127.0.0.1"
    port: int = 5000
    name: str = "PC İstemci"
    mode: str = "secure"
    method: str = "ECDH"
    aes_mode: str = "manual"


class TextReq(BaseModel):
    content: Optional[str] = None
    text: Optional[str] = None
    message: Optional[str] = None


@app.post("/connect")
def api_connect(req: ConnectReq):
    try:
        bridge.connect(req.host, req.port, req.name, req.mode, req.method, req.aes_mode)
        return {"status": "connected", "metrics": bridge.metrics, "aes_mode": bridge.aes_mode}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/disconnect")
def api_disconnect():
    bridge.disconnect()
    return {"status": "disconnected"}


@app.post("/send_text")
@app.post("/send")
def api_send(req: TextReq):
    try:
        msg = req.content or req.text or req.message
        if not msg:
            raise ValueError("Mesaj içeriği boş olamaz.")
        bridge.send_text(msg)
        return {"status": "sent"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/send_pdf")
async def api_send_pdf(request: Request):
    try:
        body = await request.json()
        fname = body.get("filename") or body.get("name") or body.get("file_name") or "belge.pdf"

        b64_data = None
        for key in ("file_b64", "pdf_b64", "data", "base64", "file_base64", "file_data", "content", "file", "b64"):
            if body.get(key):
                b64_data = body[key]
                break

        if not b64_data:
            file_path = body.get("file_path") or body.get("path")
            if file_path and os.path.exists(file_path):
                fname = os.path.basename(file_path)
                with open(file_path, "rb") as f:
                    b64_data = base64.b64encode(f.read()).decode("utf-8")

        if not b64_data:
            raise ValueError(f"PDF verisi boş geldi. Gelen anahtarlar: {list(body.keys())}")

        bridge.send_pdf(fname, b64_data)
        return {"status": "sent"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/messages")
def api_messages():
    with bridge._lock:
        return {
            "connected": bridge.connected,
            "aes_mode": bridge.aes_mode,
            "metrics": bridge.metrics,
            "messages": list(bridge.messages),
        }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)