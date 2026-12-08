import os
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import padding as sym_padding

# Standart FIPS-197 AES S-Box
S_BOX = [
    0x63, 0x7C, 0x77, 0x7B, 0xF2, 0x6B, 0x6F, 0xC5, 0x30, 0x01, 0x67, 0x2B, 0xFE, 0xD7, 0xAB, 0x76,
    0xCA, 0x82, 0xC9, 0x7D, 0xFA, 0x59, 0x47, 0xF0, 0xAD, 0xD4, 0xA2, 0xAF, 0x9C, 0xA4, 0x72, 0xC0,
    0xB7, 0xFD, 0x93, 0x26, 0x36, 0x3F, 0xF7, 0xCC, 0x34, 0xA5, 0xE5, 0xF1, 0x71, 0xD8, 0x31, 0x15,
    0x04, 0xC7, 0x23, 0xC3, 0x18, 0x96, 0x05, 0x9A, 0x07, 0x12, 0x80, 0xE2, 0xEB, 0x27, 0xB2, 0x75,
    0x09, 0x83, 0x2C, 0x1A, 0x1B, 0x6E, 0x5A, 0xA0, 0x52, 0x3B, 0xD6, 0xB3, 0x29, 0xE3, 0x2F, 0x84,
    0x53, 0xD1, 0x00, 0xED, 0x20, 0xFC, 0xB1, 0x5B, 0x6A, 0xCB, 0xBE, 0x39, 0x4A, 0x4C, 0x58, 0xCF,
    0xD0, 0xEF, 0xAA, 0xFB, 0x43, 0x4D, 0x33, 0x85, 0x45, 0xF9, 0x02, 0x7F, 0x50, 0x3C, 0x9F, 0xA8,
    0x51, 0xA3, 0x40, 0x8F, 0x92, 0x9D, 0x38, 0xF5, 0xBC, 0xB6, 0xDA, 0x21, 0x10, 0xFF, 0xF3, 0xD2,
    0xCD, 0x0C, 0x13, 0xEC, 0x5F, 0x97, 0x44, 0x17, 0xC4, 0xA7, 0x7E, 0x3D, 0x64, 0x5D, 0x19, 0x73,
    0x60, 0x81, 0x4F, 0xDC, 0x22, 0x2A, 0x90, 0x88, 0x46, 0xEE, 0xB8, 0x14, 0xDE, 0x5E, 0x0B, 0xDB,
    0xE0, 0x32, 0x3A, 0x0A, 0x49, 0x06, 0x24, 0x5C, 0xC2, 0xD3, 0xAC, 0x62, 0x91, 0x95, 0xE4, 0x79,
    0xE7, 0xC8, 0x37, 0x6D, 0x8D, 0xD5, 0x4E, 0xA9, 0x6C, 0x56, 0xF4, 0xEA, 0x65, 0x7A, 0xAE, 0x08,
    0xBA, 0x78, 0x25, 0x2E, 0x1C, 0xA6, 0xB4, 0xC6, 0xE8, 0xDD, 0x74, 0x1F, 0x4B, 0xBD, 0x8B, 0x8A,
    0x70, 0x3E, 0xB5, 0x66, 0x48, 0x03, 0xF6, 0x0E, 0x61, 0x35, 0x57, 0xB9, 0x86, 0xC1, 0x1D, 0x9E,
    0xE1, 0xF8, 0x98, 0x11, 0x69, 0xD9, 0x8E, 0x94, 0x9B, 0x1E, 0x87, 0xE9, 0xCE, 0x55, 0x28, 0xDF,
    0x8C, 0xA1, 0x89, 0x0D, 0xBF, 0xE6, 0x42, 0x68, 0x41, 0x99, 0x2D, 0x0F, 0xB0, 0x54, 0xBB, 0x16,
]

RCON = [0x00, 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36]


def xtime(a: int) -> int:
    return (((a << 1) ^ 0x1B) & 0xFF) if (a & 0x80) else (a << 1)


def bytes_to_matrix(data: bytes):
    return [list(data[i:i + 4]) for i in range(0, 16, 4)]


def matrix_to_bytes(matrix) -> bytes:
    return bytes(b for col in matrix for b in col)


def sub_bytes(s):
    for i in range(4):
        for j in range(4):
            s[i][j] = S_BOX[s[i][j]]


def shift_rows(s):
    s[0][1], s[1][1], s[2][1], s[3][1] = s[1][1], s[2][1], s[3][1], s[0][1]
    s[0][2], s[1][2], s[2][2], s[3][2] = s[2][2], s[3][2], s[0][2], s[1][2]
    s[0][3], s[1][3], s[2][3], s[3][3] = s[3][3], s[0][3], s[1][3], s[2][3]


def mix_single_column(col):
    t = col[0] ^ col[1] ^ col[2] ^ col[3]
    u = col[0]
    col[0] ^= t ^ xtime(col[0] ^ col[1])
    col[1] ^= t ^ xtime(col[1] ^ col[2])
    col[2] ^= t ^ xtime(col[2] ^ col[3])
    col[3] ^= t ^ xtime(col[3] ^ u)


def mix_columns(s):
    for i in range(4):
        mix_single_column(s[i])


def add_round_key(s, k):
    for i in range(4):
        for j in range(4):
            s[i][j] ^= k[i][j]


def key_expansion(key: bytes):
    key_columns = bytes_to_matrix(key)
    for i in range(4, 44):
        word = list(key_columns[i - 1])
        if i % 4 == 0:
            word.append(word.pop(0))  # RotWord
            word = [S_BOX[b] for b in word]  # SubWord
            word[0] ^= RCON[i // 4]
        prev = key_columns[i - 4]
        key_columns.append([prev[j] ^ word[j] for j in range(4)])
    return [key_columns[4 * r:4 * (r + 1)] for r in range(11)]


def aes128_encrypt_block(plaintext: bytes, key: bytes) -> bytes:
    assert len(plaintext) == 16 and len(key) == 16, "Blok ve anahtar 16 byte (128 bit) olmalı!"
    state = bytes_to_matrix(plaintext)
    round_keys = key_expansion(key)

    # Başlangıç Round'u
    add_round_key(state, round_keys[0])

    # 9 Ana Round
    for r in range(1, 10):
        sub_bytes(state)
        shift_rows(state)
        mix_columns(state)
        add_round_key(state, round_keys[r])

    # 10. Son Round (MixColumns yok)
    sub_bytes(state)
    shift_rows(state)
    add_round_key(state, round_keys[10])

    return matrix_to_bytes(state)


if __name__ == "__main__":
    key = b"KTU_KRIPTO_2026!"       # 16 byte (128 bit)
    plaintext = b"Merhaba_OFTF_123" # 16 byte (1 blok)

    # 1. Manuel AES-128 (Saf ECB tek blok)
    manual_ct = aes128_encrypt_block(plaintext, key)

    # 2. Kütüphaneli AES-128-ECB (Paddingsiz, IV'siz)
    cipher_ecb = Cipher(algorithms.AES(key), modes.ECB()).encryptor()
    lib_ecb_ct = cipher_ecb.update(plaintext) + cipher_ecb.finalize()

    # 3. Kütüphaneli AES-128-CBC (Rastgele IV + PKCS7 Padding)
    iv = os.urandom(16)
    padder = sym_padding.PKCS7(128).padder()
    padded = padder.update(plaintext) + padder.finalize()
    cipher_cbc = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    lib_cbc_ct = cipher_cbc.update(padded) + cipher_cbc.finalize()

    # 4. Kütüphaneli AES-128-GCM (Projede kullandığımız mod: 12 byte Nonce + 16 byte Tag)
    nonce = os.urandom(12)
    lib_gcm_ct = AESGCM(key).encrypt(nonce, plaintext, None)


    print("=== MANUEL AES-128 vs KÜTÜPHANELİ AES-128 KARŞILAŞTIRMASI ===")
    print(f"Girdi (16 byte)        : {plaintext.decode()}")
    print(f"Anahtar (16 byte)      : {key.decode()}\n")
    print(f"1) Manuel AES-128      : {manual_ct.hex()}")
    print(f"2) Kütüphane AES-ECB   : {lib_ecb_ct.hex()}")
    print(f"   -> ECB Eşleşmesi    : {'BİREBİR AYNI ✅' if manual_ct == lib_ecb_ct else 'FARKLI ❌'}\n")
    print(f"3) Kütüphane AES-CBC   : {lib_cbc_ct.hex()} ({len(lib_cbc_ct)} byte - PKCS7 padding + IV)")
    print(f"4) Kütüphane AES-GCM   : {lib_gcm_ct.hex()} ({len(lib_gcm_ct)} byte - Nonce + 16B Auth Tag)")


    import os


def aes128_ctr_encrypt(plaintext: bytes, key: bytes) -> bytes:
    """Manuel AES-128 blok şifreleme kullanarak kütüphanesiz CTR şifreleme yapar."""
    nonce = os.urandom(16)
    nonce_int = int.from_bytes(nonce, "big")
    out = bytearray(nonce)

    for i in range(0, len(plaintext), 16):
        counter_block = ((nonce_int + (i // 16)) & ((1 << 128) - 1)).to_bytes(16, "big")
        keystream = aes128_encrypt_block(counter_block, key)
        chunk = plaintext[i : i + 16]
        out.extend(bytes(a ^ b for a, b in zip(chunk, keystream[: len(chunk)])))

    return bytes(out)


def aes128_ctr_decrypt(ciphertext: bytes, key: bytes) -> bytes:
    """Manuel AES-128 CTR modunda şifrelenmiş veriyi çözer."""
    nonce = ciphertext[:16]
    data = ciphertext[16:]
    nonce_int = int.from_bytes(nonce, "big")
    out = bytearray()

    for i in range(0, len(data), 16):
        counter_block = ((nonce_int + (i // 16)) & ((1 << 128) - 1)).to_bytes(16, "big")
        keystream = aes128_encrypt_block(counter_block, key)
        chunk = data[i : i + 16]
        out.extend(bytes(a ^ b for a, b in zip(chunk, keystream[: len(chunk)])))

    return bytes(out)