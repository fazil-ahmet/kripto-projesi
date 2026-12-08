from abc import ABC, abstractmethod
import os
import time
from typing import Tuple
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import dh, ec, padding, rsa
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from kyber_py.ml_kem import ML_KEM_768
from protocol import recv_packet, send_packet
from aes_manual import aes128_ctr_decrypt, aes128_ctr_encrypt



def derive_aes128_key(shared_secret: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=16, salt=None, info=b"ktu-kripto").derive(shared_secret)


class SymmetricCipher(ABC):
    @abstractmethod
    def encrypt(self, key: bytes, plaintext: bytes) -> bytes:
        pass

    @abstractmethod
    def decrypt(self, key: bytes, ciphertext: bytes) -> bytes:
        pass


class AesGcmCipher(SymmetricCipher):
    def encrypt(self, key: bytes, plaintext: bytes) -> bytes:
        nonce = os.urandom(12)
        return nonce + AESGCM(key).encrypt(nonce, plaintext, None)

    def decrypt(self, key: bytes, ciphertext: bytes) -> bytes:
        nonce, data = ciphertext[:12], ciphertext[12:]
        return AESGCM(key).decrypt(nonce, data, None)


class KeyExchangeStrategy(ABC):
    @abstractmethod
    def client_exchange(self, sock) -> Tuple[bytes, float, float, int]:
        """Dönüş: (aes_key, gen_ms, exch_ms, total_bytes)"""
        pass


class RsaKeyExchange(KeyExchangeStrategy):
    def client_exchange(self, sock) -> Tuple[bytes, float, float, int]:
        t_start = time.perf_counter()
        _, pub_bytes = recv_packet(sock)
        server_pub = serialization.load_pem_public_key(pub_bytes)

        t_gen0 = time.perf_counter()
        aes_key = os.urandom(16)
        gen_ms = (time.perf_counter() - t_gen0) * 1000

        enc_key = server_pub.encrypt(
            aes_key,
            padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
        )
        send_packet(sock, {"type": "kex_rsa"}, enc_key)
        exch_ms = (time.perf_counter() - t_start) * 1000
        return aes_key, gen_ms, exch_ms, len(pub_bytes) + len(enc_key)


class DhKeyExchange(KeyExchangeStrategy):
    def client_exchange(self, sock) -> Tuple[bytes, float, float, int]:
        t_start = time.perf_counter()
        _, s_pub_bytes = recv_packet(sock)
        s_pub = serialization.load_pem_public_key(s_pub_bytes)

        t_gen0 = time.perf_counter()
        c_priv = s_pub.parameters().generate_private_key()
        gen_ms = (time.perf_counter() - t_gen0) * 1000

        c_pub_bytes = c_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        send_packet(sock, {"type": "kex_dh"}, c_pub_bytes)
        aes_key = derive_aes128_key(c_priv.exchange(s_pub))
        exch_ms = (time.perf_counter() - t_start) * 1000
        return aes_key, gen_ms, exch_ms, len(s_pub_bytes) + len(c_pub_bytes)


class EcdhKeyExchange(KeyExchangeStrategy):
    def client_exchange(self, sock) -> Tuple[bytes, float, float, int]:
        t_start = time.perf_counter()
        _, s_pub_bytes = recv_packet(sock)
        s_pub = serialization.load_pem_public_key(s_pub_bytes)

        t_gen0 = time.perf_counter()
        c_priv = ec.generate_private_key(ec.SECP256R1())
        gen_ms = (time.perf_counter() - t_gen0) * 1000

        c_pub_bytes = c_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        send_packet(sock, {"type": "kex_ecdh"}, c_pub_bytes)
        aes_key = derive_aes128_key(c_priv.exchange(ec.ECDH(), s_pub))
        exch_ms = (time.perf_counter() - t_start) * 1000
        return aes_key, gen_ms, exch_ms, len(s_pub_bytes) + len(c_pub_bytes)


class KyberKeyExchange(KeyExchangeStrategy):
    def client_exchange(self, sock) -> Tuple[bytes, float, float, int]:
        t_start = time.perf_counter()
        _, ek = recv_packet(sock)

        t_gen0 = time.perf_counter()
        shared_secret, ct = ML_KEM_768.encaps(ek)
        gen_ms = (time.perf_counter() - t_gen0) * 1000

        send_packet(sock, {"type": "kex_kyber"}, ct)
        aes_key = derive_aes128_key(shared_secret)
        exch_ms = (time.perf_counter() - t_start) * 1000
        return aes_key, gen_ms, exch_ms, len(ek) + len(ct)


class KeyExchangeFactory:
    _strategies = {
        "RSA": RsaKeyExchange,
        "DH": DhKeyExchange,
        "ECDH": EcdhKeyExchange,
        "KYBER": KyberKeyExchange,
    }

    @classmethod
    def create(cls, method: str) -> KeyExchangeStrategy:
        strategy_cls = cls._strategies.get(method.upper())
        if not strategy_cls:
            raise ValueError(f"Desteklenmeyen anahtar değişim yöntemi: {method}")
        return strategy_cls()

class ManualAesCtrCipher(SymmetricCipher):
    """Kütüphanesiz manuel AES-128 (CTR modu) simetrik şifreleme stratejisi."""

    def encrypt(self, key: bytes, plaintext: bytes) -> bytes:
        return aes128_ctr_encrypt(plaintext, key)

    def decrypt(self, key: bytes, ciphertext: bytes) -> bytes:
        return aes128_ctr_decrypt(ciphertext, key)    