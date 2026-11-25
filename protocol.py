import json
import struct


def send_packet(sock, header: dict, payload: bytes = b""):
    header_bytes = json.dumps(header).encode("utf-8")
    # 4 byte header uzunluğu + 4 byte veri uzunluğu
    prefix = struct.pack("!II", len(header_bytes), len(payload))
    sock.sendall(prefix + header_bytes + payload)


def _recv_exact(sock, size: int) -> bytes:
    data = bytearray()
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("Bağlantı kapandı.")
        data.extend(chunk)
    return bytes(data)


def recv_packet(sock):
    prefix = _recv_exact(sock, 8)
    header_len, payload_len = struct.unpack("!II", prefix)
    header_bytes = _recv_exact(sock, header_len)
    payload = _recv_exact(sock, payload_len) if payload_len > 0 else b""
    header = json.loads(header_bytes.decode("utf-8"))
    return header, payload