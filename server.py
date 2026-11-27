import os
import socket
import threading
from cryptography.hazmat.primitives.asymmetric import dh
from crypto_utils import aes_decrypt, aes_encrypt, server_key_exchange
from protocol import recv_packet, send_packet

HOST = "0.0.0.0"
PORT = 5000
SAVE_DIR = "server_received"

os.makedirs(SAVE_DIR, exist_ok=True)
clients = {}  # {isim: {"sock": conn, "mode": mode, "aes_key": key}}
clients_lock = threading.Lock()
DH_PARAMS = None


def handle_client(conn, addr):
    client_name = None
    try:
        # 1. İstemci kayıt paketi (isim, mod, yöntem)
        header, _ = recv_packet(conn)
        client_name = header.get("name", f"{addr[0]}:{addr[1]}")
        mode = header.get("mode", "insecure")
        method = header.get("method", "NONE")

        aes_key = None
        if mode == "secure":
            print(f"[*] {client_name} için {method} anahtar değişimi başlıyor...")
            aes_key = server_key_exchange(conn, method, DH_PARAMS)
            print(f"[+] {client_name} ile AES-128 anahtarı paylaşıldı ({method}): {aes_key.hex()[:16]}...")

        with clients_lock:
            clients[client_name] = {"sock": conn, "mode": mode, "aes_key": aes_key}
        print(f"[+] Bağlandı: {client_name} | Mod: {mode.upper()} | Yöntem: {method}")

        while True:
            header, payload = recv_packet(conn)
            msg_type = header.get("type")

            # Güvenli moddaysa gelen veriyi çöz
            plain_payload = aes_decrypt(aes_key, payload) if mode == "secure" else payload

            if msg_type == "text":
                text = plain_payload.decode("utf-8", errors="replace")
                print(f"[METİN | {mode.upper()}] {client_name}: {text}")

            elif msg_type == "pdf":
                filename = os.path.basename(header.get("filename", "dosya.pdf"))
                save_path = os.path.join(SAVE_DIR, f"{client_name}_{filename}")
                with open(save_path, "wb") as f:
                    f.write(plain_payload)
                print(f"[PDF | {mode.upper()}] {client_name} -> '{filename}' ({len(plain_payload)} byte) kaydedildi.")

            # Diğer istemcilere kendi anahtarlarıyla şifreleyip ilet
            with clients_lock:
                for other_name, info in list(clients.items()):
                    if other_name != client_name:
                        try:
                            out_payload = (
                                aes_encrypt(info["aes_key"], plain_payload)
                                if info["mode"] == "secure"
                                else plain_payload
                            )
                            send_packet(info["sock"], header, out_payload)
                        except Exception as e:
                            print(f"[!] {other_name} iletim hatası: {e}")

    except (ConnectionError, OSError):
        print(f"[-] Ayrıldı: {client_name or addr}")
    finally:
        if client_name:
            with clients_lock:
                clients.pop(client_name, None)
        conn.close()


def main():
    global DH_PARAMS
    print("[*] DH-2048 parametreleri hazırlanıyor (birkaç saniye sürebilir)...")
    DH_PARAMS = dh.generate_parameters(generator=2, key_size=2048)

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(5)
    print(f"[*] Sunucu hazır ve dinliyor: {HOST}:{PORT}")

    try:
        while True:
            conn, addr = server.accept()
            threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
    except KeyboardInterrupt:
        print("\n[*] Sunucu kapatılıyor...")
    finally:
        server.close()


if __name__ == "__main__":
    main()