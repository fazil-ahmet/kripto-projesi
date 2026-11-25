import os
import socket
import threading
import tkinter as tk
from tkinter import filedialog
from protocol import recv_packet, send_packet

PORT = 5000


def pick_pdf():
    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    file_path = filedialog.askopenfilename(
        title="Gönderilecek PDF Dosyasını Seç",
        filetypes=[("PDF Dosyaları", "*.pdf")],
    )
    root.destroy()
    return file_path


def listen_server(sock, my_name, save_dir):
    try:
        while True:
            header, payload = recv_packet(sock)
            sender = header.get("sender", "Bilinmeyen")
            msg_type = header.get("type")

            if msg_type == "text":
                text = payload.decode("utf-8", errors="replace")
                print(f"\n[{sender}]: {text}\n> ", end="", flush=True)

            elif msg_type == "pdf":
                filename = os.path.basename(header.get("filename", "dosya.pdf"))
                save_path = os.path.join(save_dir, filename)
                with open(save_path, "wb") as f:
                    f.write(payload)
                print(f"\n[{sender}] PDF gönderdi ({len(payload)} byte) -> {save_path}\n> ", end="", flush=True)

    except (ConnectionError, OSError):
        print("\n[!] Sunucu bağlantısı kesildi.")


def main():
    host = input("Sunucu IP (boş bırakırsan 127.0.0.1): ").strip() or "127.0.0.1"
    my_name = input("İstemci adın (örn. Istemci1): ").strip() or "Istemci1"

    save_dir = f"received_{my_name}"
    os.makedirs(save_dir, exist_ok=True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((host, PORT))
    send_packet(sock, {"type": "register", "name": my_name})
    print(f"[+] {host}:{PORT} sunucusuna bağlandın. (GÜVENSİZ MOD)")
    print("Metin yazıp Enter'a bas | PDF göndermek için: /pdf | Çıkış için: /cikis\n")

    threading.Thread(target=listen_server, args=(sock, my_name, save_dir), daemon=True).start()

    try:
        while True:
            msg = input("> ").strip()
            if not msg:
                continue
            if msg == "/cikis":
                break
            elif msg == "/pdf":
                path = pick_pdf()
                if not path:
                    print("[*] PDF seçilmedi.")
                    continue
                with open(path, "rb") as f:
                    data = f.read()
                filename = os.path.basename(path)
                send_packet(sock, {"type": "pdf", "sender": my_name, "filename": filename}, data)
                print(f"[+] PDF gönderildi: {filename} ({len(data)} byte)")
            else:
                send_packet(sock, {"type": "text", "sender": my_name}, msg.encode("utf-8"))
    finally:
        sock.close()


if __name__ == "__main__":
    main()