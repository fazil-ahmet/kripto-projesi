import 'package:flutter/material.dart';
import '../viewmodels/server_viewmodel.dart';
import 'widgets/client_node_tile.dart';
import 'widgets/crypto_flow_card.dart';

class ServerDashboardView extends StatefulWidget {
  final ServerViewModel vm;
  const ServerDashboardView({super.key, required this.vm});

  @override
  State<ServerDashboardView> createState() => _ServerDashboardViewState();
}

class _ServerDashboardViewState extends State<ServerDashboardView> {
  bool _dialogOpen = false;

  @override
  void initState() {
    super.initState();
    widget.vm.addListener(_onVmChanged);
  }

  @override
  void dispose() {
    widget.vm.removeListener(_onVmChanged);
    super.dispose();
  }

  void _onVmChanged() {
    final err = widget.vm.popupError;
    if (err != null && !_dialogOpen && mounted) {
      _dialogOpen = true;
      showDialog(
        context: context,
        barrierDismissible: false,
        builder: (ctx) => AlertDialog(
          backgroundColor: const Color(0xFF161C28),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
            side: const BorderSide(color: Color(0xFFFF4D6D), width: 1.4),
          ),
          title: const Row(
            children: [
              Icon(
                Icons.error_outline_rounded,
                color: Color(0xFFFF4D6D),
                size: 26,
              ),
              SizedBox(width: 10),
              Text(
                'Sunucu Hatası',
                style: TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),
          content: SelectableText(
            err,
            style: const TextStyle(
              color: Colors.white70,
              fontSize: 13,
              height: 1.5,
            ),
          ),
          actions: [
            FilledButton(
              style: FilledButton.styleFrom(
                backgroundColor: const Color(0xFFFF4D6D),
                foregroundColor: Colors.white,
              ),
              onPressed: () {
                Navigator.of(ctx).pop();
              },
              child: const Text('Tamam'),
            ),
          ],
        ),
      ).then((_) {
        _dialogOpen = false;
        widget.vm.clearPopupError();
      });
    }
  }

  Widget _statCard(
    String label,
    String value,
    IconData icon,
    Color color,
  ) {
    return Expanded(
      child: Container(
        padding: const EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: const Color(0xFF131822),
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: color.withValues(alpha: 0.25)),
        ),
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: color.withValues(alpha: 0.14),
                borderRadius: BorderRadius.circular(12),
              ),
              child: Icon(icon, color: color, size: 22),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    label,
                    style: const TextStyle(
                      color: Colors.white54,
                      fontSize: 12,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    value,
                    style: const TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.bold,
                      color: Colors.white,
                    ),
                    overflow: TextOverflow.ellipsis,
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final vm = widget.vm;
    return ListenableBuilder(
      listenable: vm,
      builder: (context, _) {
        final running = vm.snapshot.isRunning;
        final statusColor = running
            ? const Color(0xFF00E5A8)
            : const Color(0xFFFF4D6D);

        return Scaffold(
          backgroundColor: const Color(0xFF0B0E14),
          body: Column(
            children: [
              // Üst Komuta Barı
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 24,
                  vertical: 16,
                ),
                decoration: const BoxDecoration(
                  color: Color(0xFF10151E),
                  border: Border(
                    bottom: BorderSide(color: Colors.white10),
                  ),
                ),
                child: Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(8),
                      decoration: BoxDecoration(
                        gradient: const LinearGradient(
                          colors: [Color(0xFF00E5A8), Color(0xFF38BDF8)],
                        ),
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: const Icon(
                        Icons.shield_moon_rounded,
                        color: Colors.black,
                        size: 22,
                      ),
                    ),
                    const SizedBox(width: 14),
                    const Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'KTÜ KRİPTOGRAFİK RÖLE SUNUCUSU',
                          style: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w800,
                            letterSpacing: 0.8,
                          ),
                        ),
                        Text(
                          'Gerçek Zamanlı Anahtar Dağıtımı & Paket Şifre Çözme/Şifreleme Merkezi',
                          style: TextStyle(
                            color: Colors.white54,
                            fontSize: 12,
                          ),
                        ),
                      ],
                    ),
                    const Spacer(),
                    // Net Durum Rozeti
                    Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 14,
                        vertical: 8,
                      ),
                      decoration: BoxDecoration(
                        color: statusColor.withValues(alpha: 0.14),
                        borderRadius: BorderRadius.circular(20),
                        border: Border.all(color: statusColor, width: 1.3),
                      ),
                      child: Row(
                        children: [
                          Container(
                            width: 10,
                            height: 10,
                            decoration: BoxDecoration(
                              color: statusColor,
                              shape: BoxShape.circle,
                              boxShadow: [
                                BoxShadow(
                                  color: statusColor,
                                  blurRadius: 8,
                                ),
                              ],
                            ),
                          ),
                          const SizedBox(width: 8),
                          Text(
                            running
                                ? 'SUNUCU AÇIK  •  ${vm.localIp}:${vm.snapshot.tcpPort}'
                                : 'SUNUCU KAPALI',
                            style: TextStyle(
                              color: statusColor,
                              fontWeight: FontWeight.bold,
                              fontSize: 12,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 16),
                    FilledButton.icon(
                      onPressed: vm.isBusy ? null : vm.toggleServer,
                      style: FilledButton.styleFrom(
                        backgroundColor: running
                            ? const Color(0xFFFF4D6D)
                            : const Color(0xFF00E5A8),
                        foregroundColor: running
                            ? Colors.white
                            : Colors.black,
                        padding: const EdgeInsets.symmetric(
                          horizontal: 20,
                          vertical: 14,
                        ),
                      ),
                      icon: vm.isBusy
                          ? const SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.black,
                              ),
                            )
                          : Icon(
                              running
                                  ? Icons.power_settings_new_rounded
                                  : Icons.play_arrow_rounded,
                            ),
                      label: Text(
                        vm.isBusy
                            ? 'İşleniyor...'
                            : (running
                                  ? 'Sunucuyu Kapat'
                                  : 'Sunucuyu Başlat'),
                        style: const TextStyle(
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                  ],
                ),
              ),

              // İstatistik Kartları
              Padding(
                padding: const EdgeInsets.fromLTRB(24, 20, 24, 12),
                child: Row(
                  children: [
                    _statCard(
                      'Sunucu Durumu & Yerel IP',
                      running
                          ? 'AÇIK (${vm.localIp}:${vm.snapshot.tcpPort})'
                          : 'KAPALI',
                      running
                          ? Icons.check_circle_rounded
                          : Icons.cancel_rounded,
                      statusColor,
                    ),
                    const SizedBox(width: 16),
                    _statCard(
                      'Bağlı İstemciler',
                      '${vm.snapshot.activeClients.length} Cihaz',
                      Icons.devices_rounded,
                      const Color(0xFF38BDF8),
                    ),
                    const SizedBox(width: 16),
                    _statCard(
                      'İşlenen Kripto Paket',
                      '${vm.snapshot.packetLogs.length} Paket',
                      Icons.enhanced_encryption_rounded,
                      const Color(0xFFA78BFA),
                    ),
                  ],
                ),
              ),

              // Ana İçerik: Sol İstemciler, Sağ Canlı Kripto Akışı
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
                  child: Row(
                    children: [
                      SizedBox(
                        width: 340,
                        child: Container(
                          padding: const EdgeInsets.all(16),
                          decoration: BoxDecoration(
                            color: const Color(0xFF10151E),
                            borderRadius: BorderRadius.circular(18),
                            border: Border.all(color: Colors.white10),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Row(
                                children: [
                                  Icon(
                                    Icons.hub_rounded,
                                    color: Color(0xFF00E5A8),
                                    size: 18,
                                  ),
                                  SizedBox(width: 8),
                                  Text(
                                    'Aktif Oturum Anahtarları',
                                    style: TextStyle(
                                      fontWeight: FontWeight.bold,
                                      fontSize: 14,
                                    ),
                                  ),
                                ],
                              ),
                              const Divider(
                                height: 24,
                                color: Colors.white10,
                              ),
                              Expanded(
                                child: vm.snapshot.activeClients.isEmpty
                                    ? const Center(
                                        child: Text(
                                          'Henüz bağlı istemci yok',
                                          style: TextStyle(
                                            color: Colors.white38,
                                          ),
                                        ),
                                      )
                                    : ListView.builder(
                                        itemCount: vm
                                            .snapshot
                                            .activeClients
                                            .length,
                                        itemBuilder: (_, i) =>
                                            ClientNodeTile(
                                              client: vm
                                                  .snapshot
                                                  .activeClients[i],
                                            ),
                                      ),
                              ),
                            ],
                          ),
                        ),
                      ),
                      const SizedBox(width: 20),
                      Expanded(
                        child: Container(
                          padding: const EdgeInsets.all(18),
                          decoration: BoxDecoration(
                            color: const Color(0xFF10151E),
                            borderRadius: BorderRadius.circular(18),
                            border: Border.all(color: Colors.white10),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Row(
                                children: [
                                  Icon(
                                    Icons.analytics_outlined,
                                    color: Color(0xFF38BDF8),
                                    size: 18,
                                  ),
                                  SizedBox(width: 8),
                                  Text(
                                    'Canlı Kriptografik Paket Tüneli (Gelen ➔ Çözülen ➔ Yeniden Şifrelenen)',
                                    style: TextStyle(
                                      fontWeight: FontWeight.bold,
                                      fontSize: 14,
                                    ),
                                  ),
                                ],
                              ),
                              const Divider(
                                height: 24,
                                color: Colors.white10,
                              ),
                              Expanded(
                                child: vm.snapshot.packetLogs.isEmpty
                                    ? const Center(
                                        child: Text(
                                          'İstemcilerden mesaj geldiğinde şifre çözme ve yeniden şifreleme adımları burada canlı akacak.',
                                          style: TextStyle(
                                            color: Colors.white38,
                                          ),
                                        ),
                                      )
                                    : ListView.builder(
                                        itemCount:
                                            vm.snapshot.packetLogs.length,
                                        itemBuilder: (_, i) =>
                                            CryptoFlowCard(
                                              log: vm
                                                  .snapshot
                                                  .packetLogs[i],
                                            ),
                                      ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
