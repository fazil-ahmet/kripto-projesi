import os
import time
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import dh, ec, padding, rsa
from kyber_py.ml_kem import ML_KEM_768

RUNS = 10


def bench_rsa():
    gen_times, exch_times, sizes = [], [], []
    for _ in range(RUNS):
        t0 = time.perf_counter()
        priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pub = priv.public_key()
        t_gen = (time.perf_counter() - t0) * 1000

        t1 = time.perf_counter()
        pub_bytes = pub.public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        aes_key = os.urandom(16)
        loaded_pub = serialization.load_pem_public_key(pub_bytes)
        enc_key = loaded_pub.encrypt(
            aes_key,
            padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
        )
        _ = priv.decrypt(
            enc_key,
            padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None),
        )
        t_exch = (time.perf_counter() - t1) * 1000

        gen_times.append(t_gen)
        exch_times.append(t_exch)
        sizes.append(len(pub_bytes) + len(enc_key))
    return sum(gen_times) / RUNS, sum(exch_times) / RUNS, sum(sizes) / RUNS


def bench_dh():
    print("[*] DH-2048 ortak parametreleri hazırlanıyor...")
    params = dh.generate_parameters(generator=2, key_size=2048)
    gen_times, exch_times, sizes = [], [], []
    for _ in range(RUNS):
        t0 = time.perf_counter()
        s_priv = params.generate_private_key()
        c_priv = params.generate_private_key()
        t_gen = (time.perf_counter() - t0) * 1000

        t1 = time.perf_counter()
        s_pub_bytes = s_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        c_pub_bytes = c_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        s_shared = s_priv.exchange(serialization.load_pem_public_key(c_pub_bytes))
        c_shared = c_priv.exchange(serialization.load_pem_public_key(s_pub_bytes))
        assert s_shared == c_shared
        t_exch = (time.perf_counter() - t1) * 1000

        gen_times.append(t_gen)
        exch_times.append(t_exch)
        sizes.append(len(s_pub_bytes) + len(c_pub_bytes))
    return sum(gen_times) / RUNS, sum(exch_times) / RUNS, sum(sizes) / RUNS


def bench_ecdh():
    gen_times, exch_times, sizes = [], [], []
    for _ in range(RUNS):
        t0 = time.perf_counter()
        s_priv = ec.generate_private_key(ec.SECP256R1())
        c_priv = ec.generate_private_key(ec.SECP256R1())
        t_gen = (time.perf_counter() - t0) * 1000

        t1 = time.perf_counter()
        s_pub_bytes = s_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        c_pub_bytes = c_priv.public_key().public_bytes(
            serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
        )
        s_shared = s_priv.exchange(ec.ECDH(), serialization.load_pem_public_key(c_pub_bytes))
        c_shared = c_priv.exchange(ec.ECDH(), serialization.load_pem_public_key(s_pub_bytes))
        assert s_shared == c_shared
        t_exch = (time.perf_counter() - t1) * 1000

        gen_times.append(t_gen)
        exch_times.append(t_exch)
        sizes.append(len(s_pub_bytes) + len(c_pub_bytes))
    return sum(gen_times) / RUNS, sum(exch_times) / RUNS, sum(sizes) / RUNS


def bench_kyber():
    gen_times, exch_times, sizes = [], [], []
    for _ in range(RUNS):
        t0 = time.perf_counter()
        ek, dk = ML_KEM_768.keygen()
        t_gen = (time.perf_counter() - t0) * 1000

        t1 = time.perf_counter()
        shared_c, ct = ML_KEM_768.encaps(ek)
        shared_s = ML_KEM_768.decaps(dk, ct)
        assert shared_c == shared_s
        t_exch = (time.perf_counter() - t1) * 1000

        gen_times.append(t_gen)
        exch_times.append(t_exch)
        sizes.append(len(ek) + len(ct))
    return sum(gen_times) / RUNS, sum(exch_times) / RUNS, sum(sizes) / RUNS


if __name__ == "__main__":
    results = [
        ("RSA-2048", *bench_rsa()),
        ("Diffie-Hellman 2048", *bench_dh()),
        ("ECC (ECDH P-256)", *bench_ecdh()),
        ("Kyber (ML-KEM-768)", *bench_kyber()),
    ]

    print(f"\n=== ANAHTAR DAĞITIM YÖNTEMLERİ KARŞILAŞTIRMASI ({RUNS} Ölçüm Ortalaması) ===")
    print(f"{'Yöntem':<22} | {'Üretim (ms)':>12} | {'Değişim (ms)':>13} | {'Paket Boyutu (Byte)':>20}")
    print("-" * 76)
    for name, g, e, s in results:
        print(f"{name:<22} | {g:>12.3f} | {e:>13.3f} | {int(s):>20}")