import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
import aes_manual

def encrypt_aes(key: bytes, plaintext: bytes, aes_mode: str = "manual") -> bytes:
    if aes_mode == "library":
        nonce = os.urandom(16)
        cipher = Cipher(algorithms.AES(key), modes.CTR(nonce), backend=default_backend())
        encryptor = cipher.encryptor()
        return nonce + encryptor.update(plaintext) + encryptor.finalize()
    else:
        # aes_manual.aes128_ctr_encrypt zaten (nonce + ciphertext) döndürür
        return aes_manual.aes128_ctr_encrypt(plaintext, key)

def decrypt_aes(key: bytes, data: bytes, aes_mode: str = "manual") -> bytes:
    if aes_mode == "library":
        nonce = data[:16]
        ciphertext = data[16:]
        cipher = Cipher(algorithms.AES(key), modes.CTR(nonce), backend=default_backend())
        decryptor = cipher.decryptor()
        return decryptor.update(ciphertext) + decryptor.finalize()
    else:
        return aes_manual.aes128_ctr_decrypt(data, key)