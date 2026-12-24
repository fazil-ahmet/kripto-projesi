import 'package:flutter/material.dart';
import '../../viewmodels/chat_viewmodel.dart';

class SidebarPanel extends StatelessWidget {
  final ChatViewModel vm;
  final bool isMobile;

  const SidebarPanel({super.key, required this.vm, this.isMobile = false});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: isMobile ? double.infinity : 300,
      color: const Color(0xFF1A1D24),
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: isMobile ? MainAxisSize.min : MainAxisSize.max,
        children: [
          const Text(
            'KTÜ Güvenli Haberleşme',
            style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 16),
          TextFormField(
            initialValue: vm.bridgeHost,
            enabled: !vm.isConnected,
            onChanged: (v) => vm.bridgeHost = v,
            decoration: const InputDecoration(
              labelText: 'Köprü IP (PC)',
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 10),
          TextFormField(
            initialValue: vm.bridgePort,
            enabled: !vm.isConnected,
            onChanged: (v) => vm.bridgePort = v,
            decoration: const InputDecoration(
              labelText: 'Lokal Köprü Portu',
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 10),
          TextFormField(
            initialValue: vm.host,
            enabled: !vm.isConnected,
            onChanged: (v) => vm.host = v,
            decoration: const InputDecoration(
              labelText: 'Sunucu IP',
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 10),
          TextFormField(
            initialValue: vm.clientName,
            enabled: !vm.isConnected,
            onChanged: (v) => vm.clientName = v,
            decoration: const InputDecoration(
              labelText: 'İstemci Adı',
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 12),
          SegmentedButton<String>(
            segments: const [
              ButtonSegment(value: 'insecure', label: Text('Güvensiz')),
              ButtonSegment(value: 'secure', label: Text('Güvenli')),
            ],
            selected: {vm.mode},
            onSelectionChanged: vm.isConnected
                ? null
                : (s) => vm.setMode(s.first),
          ),
          if (vm.mode == 'secure') ...[
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              value: vm.aesMode,
              decoration: const InputDecoration(
                labelText: 'AES Motoru',
                border: OutlineInputBorder(),
              ),
              items: const [
                DropdownMenuItem(
                  value: 'manual',
                  child: Text('Manuel AES-128 (Kütüphanesiz)'),
                ),
                DropdownMenuItem(
                  value: 'library',
                  child: Text('Kütüphaneli AES-128'),
                ),
              ],
              onChanged: vm.isConnected ? null : (v) => vm.setAesMode(v!),
            ),
            const SizedBox(height: 12),
            DropdownButtonFormField<String>(
              value: vm.method,
              decoration: const InputDecoration(
                labelText: 'Anahtar Dağıtımı',
                border: OutlineInputBorder(),
              ),
              items: const [
                DropdownMenuItem(value: 'RSA', child: Text('RSA-2048')),
                DropdownMenuItem(
                  value: 'DH',
                  child: Text('Diffie-Hellman 2048'),
                ),
                DropdownMenuItem(
                  value: 'ECDH',
                  child: Text('ECC (ECDH P-256)'),
                ),
                DropdownMenuItem(
                  value: 'KYBER',
                  child: Text('Kyber (ML-KEM-768)'),
                ),
              ],
              onChanged: vm.isConnected ? null : (v) => vm.setMethod(v!),
            ),
          ],
          const SizedBox(height: 16),
          FilledButton.icon(
            onPressed: vm.isLoading
                ? null
                : (vm.isConnected ? vm.disconnect : vm.connect),
            icon: Icon(vm.isConnected ? Icons.link_off : Icons.lock_open),
            label: Text(vm.isConnected ? 'Bağlantıyı Kes' : 'Bağlan'),
          ),
          if (isMobile) const SizedBox(height: 16) else const Spacer(),
          if (vm.isConnected && vm.mode == 'secure')
            Card(
              color: const Color(0xFF232834),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Aktif: ${vm.method} + ${vm.aesMode == 'manual' ? 'Manuel AES-128' : 'Kütüphaneli AES-128'}',
                      style: const TextStyle(
                        fontWeight: FontWeight.bold,
                        color: Colors.tealAccent,
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text('Üretim: ${vm.metrics.genMs} ms'),
                    Text('Değişim: ${vm.metrics.exchMs} ms'),
                    Text('Paket: ${vm.metrics.bytes} byte'),
                  ],
                ),
              ),
            ),
        ],
      ),
    );
  }
}
