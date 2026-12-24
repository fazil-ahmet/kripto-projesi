import json
import threading
import time
import socket
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import dh, ec, padding, rsa
from kyber_py.ml_kem import ML_KEM_768

from protocol import recv_packet, send_packet
from crypto_strategies import derive_aes128_key
from aes_engine import encrypt_aes, decrypt_aes


# --- OBSERVER PATTERN ---
class IServerObserver(ABC):
    @abstractmethod
    def on_client_connected(self, client_info: dict) -> None: ...

    @abstractmethod
    def on_client_disconnected(self, client_id: str) -> None: ...

    @abstractmethod
    def on_packet_relayed(self, packet_log: dict) -> None: ...


@dataclass
class ConnectedClient:
    client_id: str
    name: str
    ip: str
    mode: str
    method: str
    aes_mode: str
    session_key_hex: str
    gen_ms: float
    exch_ms: float
    connected_at: str


@dataclass
class PacketRelayEvent:
    timestamp: str
    sender: str
    receiver: str
    msg_type: str
    incoming_cipher_preview: str
    decrypted_plaintext: str
    outgoing_cipher_preview: str
    sender_method: str
    receiver_method: str
    sender_aes_mode: str
    receiver_aes_mode: str


class ServerStateStore(IServerObserver):
    def __init__(self):
        self._lock = threading.Lock()
        self.clients: Dict[str, dict] = {}
        self.packet_logs: List[dict] = []
        self.is_running: bool = False
        self.tcp_port: int = 5000

    def on_client_connected(self, client_info: dict) -> None:
        with self._lock:
            self.clients[client_info["client_id"]] = client_info

    def on_client_disconnected(self, client_id: str) -> None:
        with self._lock:
            self.clients.pop(client_id, None)

    def on_packet_relayed(self, packet_log: dict) -> None:
        with self._lock:
            self.packet_logs.insert(0, packet_log)
            if len(self.packet_logs) > 100:
                self.packet_logs.pop()

    def snapshot(self) -> dict:
        with self._lock:
            return {
                "is_running": self.is_running,
                "tcp_port": self.tcp_port,
                "active_clients": list(self.clients.values()),
                "packet_logs": list(self.packet_logs),
            }


# --- TCP KRİPTOGRAFİK RÖLE SUNUCU MOTORU ---
class CryptoRelayServer:
    def __init__(self, observer: IServerObserver, host: str = "0.0.0.0", port: int = 5000):
        self.observer = observer
        self.host = host
        self.port = port
        self._sock: Optional[socket.socket] = None
        self._active_sockets: Dict[str, dict] = {}
        self._lock = threading.Lock()
        self._running = False

        # Sunucu ortak parametreleri (DH parametre üretimi hızlı olsun diye önden hazırlanır)
        self._dh_params = dh.generate_parameters(generator=2, key_size=2048)

    def start(self):
        if self._running:
            return
        self._running = True
        threading.Thread(target=self._accept_loop, daemon=True).start()

    def stop(self):
        self._running = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
        with self._lock:
            for c in list(self._active_sockets.values()):
                try:
                    c["conn"].close()
                except Exception:
                    pass
            self._active_sockets.clear()

    def _accept_loop(self):
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen(10)
        while self._running:
            try:
                conn, addr = self._sock.accept()
                threading.Thread(target=self._handle_client, args=(conn, addr), daemon=True).start()
            except Exception:
                break

    def _server_handshake(self, conn: socket.socket, method: str):
        """crypto_strategies.py içindeki client_exchange metotlarıyla birebir uyumlu sunucu el sıkışması."""
        method = method.upper()
        t_start = time.perf_counter()

        if method == "RSA":
            t0 = time.perf_counter()
            s_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            pub_bytes = s_priv.public_key().public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
            )
            gen_ms = round((time.perf_counter() - t0) * 1000, 2)

            send_packet(conn, {"type": "kex_rsa_pub"}, pub_bytes)
            _, enc_key = recv_packet(conn)
            session_key = s_priv.decrypt(
                enc_key,
                padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
            )
            exch_ms = round((time.perf_counter() - t_start) * 1000, 2)
            return session_key, gen_ms, exch_ms

        elif method == "DH":
            t0 = time.perf_counter()
            s_priv = self._dh_params.generate_private_key()
            pub_bytes = s_priv.public_key().public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
            )
            gen_ms = round((time.perf_counter() - t0) * 1000, 2)

            send_packet(conn, {"type": "kex_dh_pub"}, pub_bytes)
            _, c_pub_bytes = recv_packet(conn)
            c_pub = serialization.load_pem_public_key(c_pub_bytes)
            session_key = derive_aes128_key(s_priv.exchange(c_pub))
            exch_ms = round((time.perf_counter() - t_start) * 1000, 2)
            return session_key, gen_ms, exch_ms

        elif method == "ECDH":
            t0 = time.perf_counter()
            s_priv = ec.generate_private_key(ec.SECP256R1())
            pub_bytes = s_priv.public_key().public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
            )
            gen_ms = round((time.perf_counter() - t0) * 1000, 2)

            send_packet(conn, {"type": "kex_ecdh_pub"}, pub_bytes)
            _, c_pub_bytes = recv_packet(conn)
            c_pub = serialization.load_pem_public_key(c_pub_bytes)
            session_key = derive_aes128_key(s_priv.exchange(ec.ECDH(), c_pub))
            exch_ms = round((time.perf_counter() - t_start) * 1000, 2)
            return session_key, gen_ms, exch_ms

        elif method == "KYBER":
            t0 = time.perf_counter()
            ek, dk = ML_KEM_768.keygen()
            gen_ms = round((time.perf_counter() - t0) * 1000, 2)

            send_packet(conn, {"type": "kex_kyber_pub"}, ek)
            _, ct = recv_packet(conn)
            shared_secret = ML_KEM_768.decaps(dk, ct)
            session_key = derive_aes128_key(shared_secret)
            exch_ms = round((time.perf_counter() - t_start) * 1000, 2)
            return session_key, gen_ms, exch_ms

        else:
            raise ValueError(f"Desteklenmeyen yöntem: {method}")

    def _handle_client(self, conn: socket.socket, addr):
        client_id = f"{addr[0]}:{addr[1]}"
        try:
            hello, _ = recv_packet(conn)
            if not hello:
                return
            name = hello.get("name", client_id)
            mode = hello.get("mode", "secure")
            method = hello.get("method", "NONE")
            aes_mode = hello.get("aes_mode", "manual")  # "manual" veya "library"

            session_key = b""
            gen_ms, exch_ms = 0.0, 0.0

            if mode == "secure":
                session_key, gen_ms, exch_ms = self._server_handshake(conn, method)

            with self._lock:
                self._active_sockets[client_id] = {
                    "conn": conn,
                    "name": name,
                    "mode": mode,
                    "method": method if mode == "secure" else "PLAINTEXT",
                    "aes_mode": aes_mode if mode == "secure" else "NONE",
                    "key": session_key,
                }

            self.observer.on_client_connected(asdict(ConnectedClient(
                client_id=client_id,
                name=name,
                ip=addr[0],
                mode=mode,
                method=method if mode == "secure" else "PLAINTEXT",
                aes_mode=aes_mode if mode == "secure" else "NONE",
                session_key_hex=session_key.hex().upper() if session_key else "YOK (GÜVENSİZ)",
                gen_ms=gen_ms,
                exch_ms=exch_ms,
                connected_at=time.strftime("%H:%M:%S"),
            )))

            while self._running:
                header, raw_frame = recv_packet(conn)
                if not header:
                    break
                self._relay_message(client_id, header, raw_frame)

        except Exception as e:
            print(f"[Sunucu İstemci Hatası - {client_id}]: {e}")
        finally:
            with self._lock:
                self._active_sockets.pop(client_id, None)
            self.observer.on_client_disconnected(client_id)
            try:
                conn.close()
            except Exception:
                pass

    def _relay_message(self, sender_id: str, header: dict, raw_frame: bytes):
        with self._lock:
            sender_info = self._active_sockets.get(sender_id)
            targets = [(cid, info) for cid, info in self._active_sockets.items() if cid != sender_id]

        if not sender_info:
            return

        # 1. Gelen paketi gönderenin seçtiği AES motoruyla çöz (Decrypt)
        if sender_info["mode"] == "secure":
            incoming_preview = raw_frame[:24].hex().upper() + "..."
            plain_bytes = decrypt_aes(sender_info["key"], raw_frame, sender_info["aes_mode"])
        else:
            incoming_preview = raw_frame[:40].decode("utf-8", errors="ignore")
            plain_bytes = raw_frame

        packet_obj = json.loads(plain_bytes.decode("utf-8"))
        msg_type = packet_obj.get("type", "text")
        display_plain = (
            packet_obj.get("content", "")
            if msg_type == "text"
            else f"[PDF Dosyası: {packet_obj.get('filename', 'belge.pdf')}]"
        )

        if not targets:
            self.observer.on_packet_relayed(asdict(PacketRelayEvent(
                timestamp=time.strftime("%H:%M:%S"),
                sender=sender_info["name"],
                receiver="Bekleyen İstemci Yok",
                msg_type=msg_type,
                incoming_cipher_preview=incoming_preview,
                decrypted_plaintext=display_plain,
                outgoing_cipher_preview="-",
                sender_method=sender_info["method"],
                receiver_method="-",
                sender_aes_mode=sender_info["aes_mode"],
                receiver_aes_mode="-",
            )))
            return

        # 2. Hedef istemcilerin kendi anahtarları ve AES motorlarıyla yeniden şifrele (Re-encrypt)
        for _, target_info in targets:
            if target_info["mode"] == "secure":
                out_frame = encrypt_aes(target_info["key"], plain_bytes, target_info["aes_mode"])
                outgoing_preview = out_frame[:24].hex().upper() + "..."
            else:
                out_frame = plain_bytes
                outgoing_preview = plain_bytes[:40].decode("utf-8", errors="ignore")

            try:
                send_packet(target_info["conn"], {"type": "relay"}, out_frame)
            except Exception:
                pass

            self.observer.on_packet_relayed(asdict(PacketRelayEvent(
                timestamp=time.strftime("%H:%M:%S"),
                sender=sender_info["name"],
                receiver=target_info["name"],
                msg_type=msg_type,
                incoming_cipher_preview=incoming_preview,
                decrypted_plaintext=display_plain,
                outgoing_cipher_preview=outgoing_preview,
                sender_method=sender_info["method"],
                receiver_method=target_info["method"],
                sender_aes_mode=sender_info["aes_mode"],
                receiver_aes_mode=target_info["aes_mode"],
            )))


# --- FASTAPI YÖNETİM API'Sİ ---
state_store = ServerStateStore()
relay_server = CryptoRelayServer(observer=state_store)

app = FastAPI(title="KTÜ Kripto Sunucu Yönetim API")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class StartRequest(BaseModel):
    port: int = 5000


@app.post("/start")
def api_start(req: StartRequest):
    relay_server.port = req.port
    state_store.tcp_port = req.port
    relay_server.start()
    state_store.is_running = True
    return {"status": "started", "port": req.port}


@app.post("/stop")
def api_stop():
    relay_server.stop()
    state_store.is_running = False
    return {"status": "stopped"}


@app.get("/status")
def api_status():
    return state_store.snapshot()


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)