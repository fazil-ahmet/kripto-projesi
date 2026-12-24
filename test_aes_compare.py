import time
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
import aes_manual

def aes_lib_ctr_encrypt(key: bytes, nonce: bytes, plaintext: bytes) -> bytes:
    cipher = Cipher(algorithms.AES(key), modes.CTR(nonce), backend=default_backend())
    encryptor = cipher.encryptor()
    return encryptor.update(plaintext) + encryptor.finalize()

def aes_lib_cbc_encrypt(key: bytes, iv: bytes, plaintext: bytes) -> bytes:
    padder = padding.PKCS7(128).padder()
    padded_data = padder.update(plaintext) + padder.finalize()
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())
    encryptor = cipher.encryptor()
    return encryptor.update(padded_data) + encryptor.finalize()

def main():
    key = b"KTU_OFTF_2026_16"          # 16 byte AES-128 anahtar
    iv_nonce = b"1234567890123456"     # 16 byte IV / Nonce
    plaintext = b"KTU Guvenli Haberlesme AES Karsilastirma Testi!"

    # Cold-start etkisini gidermek için 1 ısınma (warm-up) turu
    _ = aes_lib_ctr_encrypt(key, iv_nonce, plaintext)
    _ = aes_manual.aes128_ctr_encrypt(plaintext, key)

    print("=== AES-128 KUTUPHANESIZ vs KUTUPHANELI KARSILASTIRMA ===")
    print(f"Girdi (Plaintext) : {plaintext.decode('utf-8')} ({len(plaintext)} byte)")
    print(f"Anahtar (Hex)     : {key.hex().upper()}\n")

    # 1. Kütüphaneli AES-128 CTR (100 tur ortalaması)
    t0 = time.perf_counter()
    for _ in range(100):
        ct_lib_ctr = aes_lib_ctr_encrypt(key, iv_nonce, plaintext)
    t_lib_ctr = ((time.perf_counter() - t0) * 1000) / 100
    print(f"[1] Kutuphaneli AES-CTR (ort. {t_lib_ctr:.4f} ms)")
    print(f"    Cikti ({len(ct_lib_ctr)} byte): {ct_lib_ctr.hex().upper()}\n")

    # 2. Kütüphaneli AES-128 CBC + PKCS7
    t0 = time.perf_counter()
    for _ in range(100):
        ct_lib_cbc = aes_lib_cbc_encrypt(key, iv_nonce, plaintext)
    t_lib_cbc = ((time.perf_counter() - t0) * 1000) / 100
    print(f"[2] Kutuphaneli AES-CBC + PKCS7 (ort. {t_lib_cbc:.4f} ms)")
    print(f"    Cikti ({len(ct_lib_cbc)} byte): {ct_lib_cbc.hex().upper()}\n")

    # 3. Manuel (Kütüphanesiz) AES-128 CTR
    t0 = time.perf_counter()
    for _ in range(10):
        ct_man_full = aes_manual.aes128_ctr_encrypt(plaintext, key)
    t_man = ((time.perf_counter() - t0) * 1000) / 10

    # Manuel çıktının başındaki 16 byte nonce'u alıp kütüphaneli CTR ile birebir doğrula
    man_nonce = ct_man_full[:16]
    man_ct = ct_man_full[16:]
    lib_same_nonce_ct = aes_lib_ctr_encrypt(key, man_nonce, plaintext)

    print(f"[3] Manuel (Kutuphanesiz) AES-CTR (ort. {t_man:.4f} ms)")
    print(f"    Nonce (Hex)       : {man_nonce.hex().upper()}")
    print(f"    Cikti ({len(man_ct)} byte): {man_ct.hex().upper()}\n")

    if man_ct == lib_same_nonce_ct:
        print("SONUC: Ayni nonce ile Manuel AES-CTR ve Kutuphaneli AES-CTR ciktilari BIREBIR AYNI!")
    else:
        print("SONUC: Ciktilar farkli!")

    print(f"Hiz Farki: Kutuphaneli AES, Manuel AES'ten yaklasik {t_man / t_lib_ctr:.1f} kat daha hizli.")

if __name__ == "__main__":
    main()