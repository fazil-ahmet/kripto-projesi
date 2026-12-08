import 'package:flutter/material.dart';
import '../../models/server_snapshot.dart';

class ClientNodeTile extends StatelessWidget {
  final ConnectedClientModel client;
  const ClientNodeTile({super.key, required this.client});

  @override
  Widget build(BuildContext context) {
    final isSecure = client.mode == 'secure';
    final accent = isSecure
        ? const Color(0xFF00E5A8)
        : const Color(0xFFFF5C77);

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: const Color(0xFF151B26),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(
          color: accent.withValues(alpha: 0.35),
          width: 1.2,
        ),
        boxShadow: [
          BoxShadow(
            color: accent.withValues(alpha: 0.08),
            blurRadius: 12,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 10,
                height: 10,
                decoration: BoxDecoration(
                  color: accent,
                  shape: BoxShape.circle,
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  client.name,
                  style: const TextStyle(
                    fontWeight: FontWeight.bold,
                    fontSize: 15,
                    color: Colors.white,
                  ),
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 8,
                  vertical: 3,
                ),
                decoration: BoxDecoration(
                  color: accent.withValues(alpha: 0.15),
                  borderRadius: BorderRadius.circular(6),
                ),
                child: Text(
                  client.method,
                  style: TextStyle(
                    color: accent,
                    fontWeight: FontWeight.w700,
                    fontSize: 11,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            'IP: ${client.ip}  •  Bağlantı: ${client.connectedAt}',
            style: const TextStyle(color: Colors.white54, fontSize: 12),
          ),
          const SizedBox(height: 6),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: const Color(0xFF0B0E14),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(
              'AES-128 Key: ${client.sessionKeyHex}',
              style: const TextStyle(
                fontFamily: 'Consolas',
                fontSize: 11,
                color: Color(0xFF7DD3FC),
              ),
              overflow: TextOverflow.ellipsis,
            ),
          ),
          if (isSecure) ...[
            const SizedBox(height: 6),
            Text(
              'KEX Üretim: ${client.genMs} ms  |  Değişim: ${client.exchMs} ms',
              style: const TextStyle(color: Colors.white60, fontSize: 11),
            ),
          ],
        ],
      ),
    );
  }
}
