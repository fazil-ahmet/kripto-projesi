import os
import socket
import threading
from protocol import recv_packet, send_packet

HOST = "0.0.0.0"
PORT = 5000
SAVE_DIR = "server_received"

os.makedirs(SAVE_DIR, exist_ok=True)
clients = {}  # {isim: socket}
clients_lock = threading.Lock()


def handle_client(conn, addr):
    client_name = None
    try:
        # İlk paket: istemci kaydı
        header, _ = recv_packet(conn)
        client_name = header.get("name", f"{addr[0]}:{addr[1]}")

        with clients_lock:
            clients[client_name] = conn
        print(f"[+] Bağlandı: {client_name} ({addr[0]}:{addr[1]})")

        while True:
            header, payload = recv_packet(conn)
            msg_type = header.get("type")

            if msg_type == "text":
                text = payload.decode("utf-8", errors="replace")
                print(f"[METİN] {client_name}: {text}")

            elif msg_type == "pdf":
                filename = os.path.basename(header.get("filename", "dosya.pdf"))
                save_path = os.path.join(SAVE_DIR, f"{client_name}_{filename}")
                with open(save_path, "wb") as f:
                    f.write(payload)
                print(f"[PDF] {client_name} -> '{filename}' ({len(payload)} byte) kaydedildi: {save_path}")

            # Diğer istemcilere ilet
            with clients_lock:
                for other_name, other_sock in list(clients.items()):
                    if other_name != client_name:
                        try:
                            send_packet(other_sock, header, payload)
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
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(5)
    print(f"[*] Sunucu dinleniyor: {HOST}:{PORT} (GÜVENSİZ MOD)")

    try:
        while True:
            conn, addr = server.accept()
            t = threading.Thread(target=handle_client, args=(conn, addr), daemon=True)
            t.start()
    except KeyboardInterrupt:
        print("\n[*] Sunucu kapatılıyor...")
    finally:
        server.close()


if __name__ == "__main__":
    main()