import hashlib
import os
import time
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import dh, ec, padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from kyber_py.ml_kem import ML_KEM_768
from protocol import recv_packet, send_packet


# --- AES-128 (GCM Modu: 12 byte nonce + şifreli veri + 16 byte tag) ---
def aes_encrypt(key: bytes, plaintext: bytes) -> bytes:
    nonce = os.urandom(12)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext, None)
    return nonce + ciphertext


def aes_decrypt(key: bytes, data: bytes) -> bytes:
    nonce, ciphertext = data[:12], data[12:]
    return AESGCM(key).decrypt(nonce, ciphertext, None)


def derive_aes128_key(shared_secret: bytes) -> bytes:
    return hashlib.sha256(shared_secret).digest()[:16]


# --- SUNUCU TARAFI ANAHTAR DAĞITIMI ---
def server_key_exchange(sock, method: str, dh_params=None) -> bytes:
    if method == "RSA":
        # Sunucu RSA-2048 anahtar çifti üretir, açık anahtarı gönderir
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pub_bytes = private_key.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        send_packet(sock, {"type": "kex_pub", "method": "RSA"}, pub_bytes)

        # İstemciden şifreli AES anahtarını alır ve çözer
        _, enc_aes_key = recv_packet(sock)
        aes_key = private_key.decrypt(
            enc_aes_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        return aes_key

    elif method == "DH":
        # Sunucu DH-2048 açık anahtarını ve parametrelerini gönderir
        server_priv = dh_params.generate_private_key()
        server_pub_bytes = server_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        send_packet(sock, {"type": "kex_pub", "method": "DH"}, server_pub_bytes)

        # İstemcinin açık anahtarını alır ve ortak sırrı hesaplar
        _, client_pub_bytes = recv_packet(sock)
        client_pub = serialization.load_pem_public_key(client_pub_bytes)
        shared = server_priv.exchange(client_pub)
        return derive_aes128_key(shared)

    elif method == "ECDH":
        # Sunucu SECP256R1 eğrisinde anahtar üretir ve açık anahtarı gönderir
        server_priv = ec.generate_private_key(ec.SECP256R1())
        server_pub_bytes = server_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        send_packet(sock, {"type": "kex_pub", "method": "ECDH"}, server_pub_bytes)

        _, client_pub_bytes = recv_packet(sock)
        client_pub = serialization.load_pem_public_key(client_pub_bytes)
        shared = server_priv.exchange(ec.ECDH(), client_pub)
        return derive_aes128_key(shared)

    elif method == "KYBER":
        # Sunucu ML-KEM-768 açık anahtarını gönderir, gelen kapsülü açar
        ek, dk = ML_KEM_768.keygen()
        send_packet(sock, {"type": "kex_pub", "method": "KYBER"}, ek)

        _, ct = recv_packet(sock)
        shared = ML_KEM_768.decaps(dk, ct)
        return derive_aes128_key(shared)

    raise ValueError(f"Bilinmeyen yöntem: {method}")


# --- İSTEMCİ TARAFI ANAHTAR DAĞITIMI (Ölçümlü) ---
def client_key_exchange(sock, method: str):
    t_exchange_start = time.perf_counter()

    # 1. Sunucudan açık anahtarı al
    _, server_pub_bytes = recv_packet(sock)
    bytes_transferred = len(server_pub_bytes)

    t_gen_start = time.perf_counter()

    if method == "RSA":
        server_pub = serialization.load_pem_public_key(server_pub_bytes)
        aes_key = os.urandom(16)  # 128-bit AES anahtarı
        t_gen_ms = (time.perf_counter() - t_gen_start) * 1000

        enc_aes_key = server_pub.encrypt(
            aes_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )
        send_packet(sock, {"type": "kex_resp", "method": "RSA"}, enc_aes_key)
        bytes_transferred += len(enc_aes_key)

    elif method == "DH":
        server_pub = serialization.load_pem_public_key(server_pub_bytes)
        params = server_pub.parameters()
        client_priv = params.generate_private_key()
        t_gen_ms = (time.perf_counter() - t_gen_start) * 1000

        client_pub_bytes = client_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        send_packet(sock, {"type": "kex_resp", "method": "DH"}, client_pub_bytes)
        bytes_transferred += len(client_pub_bytes)

        shared = client_priv.exchange(server_pub)
        aes_key = derive_aes128_key(shared)

    elif method == "ECDH":
        server_pub = serialization.load_pem_public_key(server_pub_bytes)
        client_priv = ec.generate_private_key(ec.SECP256R1())
        t_gen_ms = (time.perf_counter() - t_gen_start) * 1000

        client_pub_bytes = client_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        send_packet(sock, {"type": "kex_resp", "method": "ECDH"}, client_pub_bytes)
        bytes_transferred += len(client_pub_bytes)

        shared = client_priv.exchange(ec.ECDH(), server_pub)
        aes_key = derive_aes128_key(shared)

    elif method == "KYBER":
        shared, ct = ML_KEM_768.encaps(server_pub_bytes)
        t_gen_ms = (time.perf_counter() - t_gen_start) * 1000

        send_packet(sock, {"type": "kex_resp", "method": "KYBER"}, ct)
        bytes_transferred += len(ct)
        aes_key = derive_aes128_key(shared)

    else:
        raise ValueError(f"Bilinmeyen yöntem: {method}")

    t_exchange_ms = (time.perf_counter() - t_exchange_start) * 1000
    return aes_key, t_gen_ms, t_exchange_ms, bytes_transferred