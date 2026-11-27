import os
import socket
import sys
import threading
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from crypto_utils import aes_decrypt, aes_encrypt, client_key_exchange
from protocol import recv_packet, send_packet

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

state = {
    "sock": None,
    "connected": False,
    "name": "",
    "mode": "insecure",
    "method": "NONE",
    "aes_key": None,
    "save_dir": "received_gui",
    "messages": [],
}
msg_lock = threading.Lock()


class ConnectReq(BaseModel):
    host: str = "127.0.0.1"
    port: int = 5000
    name: str = "Istemci1"
    mode: str = "secure"  # "insecure" veya "secure"
    method: str = "KYBER"  # "RSA", "DH", "ECDH", "KYBER"


class TextReq(BaseModel):
    text: str


class PdfReq(BaseModel):
    file_path: str


def listen_loop(sock, mode, aes_key, save_dir):
    try:
        while state["connected"]:
            header, payload = recv_packet(sock)
            sender = header.get("sender", "Bilinmeyen")
            msg_type = header.get("type")
            plain = aes_decrypt(aes_key, payload) if mode == "secure" else payload

            if msg_type == "text":
                text = plain.decode("utf-8", errors="replace")
                with msg_lock:
                    state["messages"].append({"sender": sender, "type": "text", "content": text, "mine": False})
            elif msg_type == "pdf":
                filename = os.path.basename(header.get("filename", "dosya.pdf"))
                save_path = os.path.join(save_dir, filename)
                with open(save_path, "wb") as f:
                    f.write(plain)
                with msg_lock:
                    state["messages"].append({
                        "sender": sender,
                        "type": "pdf",
                        "content": f"{filename} ({len(plain)} byte) -> {save_path}",
                        "mine": False,
                    })
    except Exception:
        state["connected"] = False


@app.post("/connect")
def connect(req: ConnectReq):
    if state["connected"]:
        disconnect()

    save_dir = f"received_{req.name}"
    os.makedirs(save_dir, exist_ok=True)

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.connect((req.host, req.port))
        send_packet(sock, {"type": "register", "name": req.name, "mode": req.mode, "method": req.method})

        aes_key = None
        metrics = {"gen_ms": 0.0, "exch_ms": 0.0, "bytes": 0}
        if req.mode == "secure":
            aes_key, gen_ms, exch_ms, total_bytes = client_key_exchange(sock, req.method)
            metrics = {
                "gen_ms": round(gen_ms, 3),
                "exch_ms": round(exch_ms, 3),
                "bytes": total_bytes,
            }

        state.update({
            "sock": sock,
            "connected": True,
            "name": req.name,
            "mode": req.mode,
            "method": req.method,
            "aes_key": aes_key,
            "save_dir": save_dir,
        })
        threading.Thread(target=listen_loop, args=(sock, req.mode, aes_key, save_dir), daemon=True).start()
        return {"status": "ok", "metrics": metrics}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/disconnect")
def disconnect():
    state["connected"] = False
    if state["sock"]:
        try:
            state["sock"].close()
        except Exception:
            pass
    state["sock"] = None
    return {"status": "disconnected"}


@app.post("/send_text")
def send_text(req: TextReq):
    if not state["connected"]:
        raise HTTPException(status_code=400, detail="Bağlı değil.")
    raw = req.text.encode("utf-8")
    payload = aes_encrypt(state["aes_key"], raw) if state["mode"] == "secure" else raw
    send_packet(state["sock"], {"type": "text", "sender": state["name"]}, payload)
    with msg_lock:
        state["messages"].append({"sender": state["name"], "type": "text", "content": req.text, "mine": True})
    return {"status": "sent"}


@app.post("/send_pdf")
def send_pdf(req: PdfReq):
    if not state["connected"]:
        raise HTTPException(status_code=400, detail="Bağlı değil.")
    if not os.path.exists(req.file_path):
        raise HTTPException(status_code=404, detail="Dosya bulunamadı.")
    with open(req.file_path, "rb") as f:
        data = f.read()
    filename = os.path.basename(req.file_path)
    payload = aes_encrypt(state["aes_key"], data) if state["mode"] == "secure" else data
    send_packet(state["sock"], {"type": "pdf", "sender": state["name"], "filename": filename}, payload)
    with msg_lock:
        state["messages"].append({
            "sender": state["name"],
            "type": "pdf",
            "content": f"{filename} ({len(data)} byte) gönderildi",
            "mine": True,
        })
    return {"status": "sent"}


@app.get("/messages")
def get_messages():
    with msg_lock:
        return {"connected": state["connected"], "messages": list(state["messages"])}


if __name__ == "__main__":
    api_port = int(sys.argv[1]) if len(sys.argv) > 1 else 8001
    print(f"[*] Flutter-Python Köprüsü çalışıyor: http://127.0.0.1:{api_port}")
    uvicorn.run(app, host="127.0.0.1", port=api_port, log_level="warning")