import os
import socket
import threading
import tkinter as tk
from tkinter import filedialog
from crypto_utils import aes_decrypt, aes_encrypt, client_key_exchange
from protocol import recv_packet, send_packet

PORT = 5000
METHODS = {"1": "RSA", "2": "DH", "3": "ECDH", "4": "KYBER"}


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


def listen_server(sock, save_dir, mode, aes_key):
    try:
        while True:
            header, payload = recv_packet(sock)
            sender = header.get("sender", "Bilinmeyen")
            msg_type = header.get("type")

            plain_payload = aes_decrypt(aes_key, payload) if mode == "secure" else payload

            if msg_type == "text":
                text = plain_payload.decode("utf-8", errors="replace")
                print(f"\n[{sender}]: {text}\n> ", end="", flush=True)

            elif msg_type == "pdf":
                filename = os.path.basename(header.get("filename", "dosya.pdf"))
                save_path = os.path.join(save_dir, filename)
                with open(save_path, "wb") as f:
                    f.write(plain_payload)
                print(f"\n[{sender}] PDF gönderdi ({len(plain_payload)} byte) -> {save_path}\n> ", end="", flush=True)

    except (ConnectionError, OSError):
        print("\n[!] Sunucu bağlantısı kesildi.")


def main():
    host = input("Sunucu IP (boş bırakırsan 127.0.0.1): ").strip() or "127.0.0.1"
    my_name = input("İstemci adın (örn. Istemci1): ").strip() or "Istemci1"

    print("\nMod seç:\n  1 - Güvensiz Mod\n  2 - Güvenli Mod (AES-128)")
    mode_choice = input("Seçim (1/2): ").strip()
    mode = "secure" if mode_choice == "2" else "insecure"

    method = "NONE"
    if mode == "secure":
        print("\nAnahtar Dağıtım Yöntemi:\n  1 - RSA-2048\n  2 - Diffie-Hellman (2048 bit)\n  3 - ECC (ECDH)\n  4 - Kyber (ML-KEM-768)")
        m_choice = input("Seçim (1/2/3/4): ").strip()
        method = METHODS.get(m_choice, "RSA")

    save_dir = f"received_{my_name}"
    os.makedirs(save_dir, exist_ok=True)

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((host, PORT))
    send_packet(sock, {"type": "register", "name": my_name, "mode": mode, "method": method})

    aes_key = None
    if mode == "secure":
        aes_key, gen_ms, exch_ms, total_bytes = client_key_exchange(sock, method)
        print(f"\n[+] Güvenli bağlantı kuruldu ({method})")
        print(f"    -> Anahtar Üretim/Kapsülleme : {gen_ms:.2f} ms")
        print(f"    -> Toplam Anahtar Değişimi   : {exch_ms:.2f} ms")
        print(f"    -> Ağ Paket Boyutu           : {total_bytes} byte")
    else:
        print(f"\n[+] {host}:{PORT} sunucusuna bağlandın (GÜVENSİZ MOD).")

    print("Metin yazıp Enter'a bas | PDF için: /pdf | Çıkış için: /cikis\n")
    threading.Thread(target=listen_server, args=(sock, save_dir, mode, aes_key), daemon=True).start()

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
                payload = aes_encrypt(aes_key, data) if mode == "secure" else data
                send_packet(sock, {"type": "pdf", "sender": my_name, "filename": filename}, payload)
                print(f"[+] PDF gönderildi ({mode.upper()}): {filename} ({len(data)} byte)")
            else:
                raw = msg.encode("utf-8")
                payload = aes_encrypt(aes_key, raw) if mode == "secure" else raw
                send_packet(sock, {"type": "text", "sender": my_name}, payload)
    finally:
        sock.close()


if __name__ == "__main__":
    main()