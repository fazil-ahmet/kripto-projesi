import 'dart:async';
import 'dart:convert';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

void main() => runApp(const KriptoApp());

class KriptoApp extends StatelessWidget {
  const KriptoApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'KTÜ Güvenli Haberleşme',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true).copyWith(
        colorScheme: ColorScheme.fromSeed(
          seedColor: Colors.tealAccent,
          brightness: Brightness.dark,
        ),
      ),
      home: const ChatHomePage(),
    );
  }
}

class ChatHomePage extends StatefulWidget {
  const ChatHomePage({super.key});

  @override
  State<ChatHomePage> createState() => _ChatHomePageState();
}

class _ChatHomePageState extends State<ChatHomePage> {
  final _bridgePortCtrl = TextEditingController(text: '8001');
  final _hostCtrl = TextEditingController(text: '127.0.0.1');
  final _nameCtrl = TextEditingController(text: 'Istemci1');
  final _msgCtrl = TextEditingController();

  String _mode = 'secure';
  String _method = 'KYBER';
  bool _connected = false;
  bool _loading = false;

  double _genMs = 0;
  double _exchMs = 0;
  int _bytes = 0;
  List<dynamic> _messages = [];
  Timer? _pollTimer;

  String get _baseUrl => 'http://127.0.0.1:${_bridgePortCtrl.text.trim()}';

  @override
  void dispose() {
    _pollTimer?.cancel();
    super.dispose();
  }

  void _showSnack(String text) {
    ScaffoldMessenger.of(
      context,
    ).showSnackBar(SnackBar(content: Text(text)));
  }

  Future<void> _connect() async {
    setState(() => _loading = true);
    try {
      final res = await http.post(
        Uri.parse('$_baseUrl/connect'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'host': _hostCtrl.text.trim(),
          'port': 5000,
          'name': _nameCtrl.text.trim(),
          'mode': _mode,
          'method': _method,
        }),
      );
      if (res.statusCode == 200) {
        final data = jsonDecode(res.body);
        final m = data['metrics'];
        setState(() {
          _connected = true;
          _genMs = (m['gen_ms'] as num).toDouble();
          _exchMs = (m['exch_ms'] as num).toDouble();
          _bytes = (m['bytes'] as num).toInt();
        });
        _startPolling();
      } else {
        _showSnack('Bağlantı hatası: ${res.body}');
      }
    } catch (e) {
      _showSnack(
        'Python köprüsüne ulaşılamadı! client_bridge.py çalışıyor mu?',
      );
    } finally {
      setState(() => _loading = false);
    }
  }

  Future<void> _disconnect() async {
    _pollTimer?.cancel();
    try {
      await http.post(Uri.parse('$_baseUrl/disconnect'));
    } catch (_) {}
    setState(() => _connected = false);
  }

  void _startPolling() {
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(const Duration(milliseconds: 500), (
      _,
    ) async {
      try {
        final res = await http.get(Uri.parse('$_baseUrl/messages'));
        if (res.statusCode == 200) {
          final data = jsonDecode(res.body);
          if (mounted) {
            setState(() {
              _connected = data['connected'] ?? false;
              _messages = data['messages'] ?? [];
            });
          }
        }
      } catch (_) {}
    });
  }

  Future<void> _sendText() async {
    final text = _msgCtrl.text.trim();
    if (text.isEmpty || !_connected) return;
    _msgCtrl.clear();
    await http.post(
      Uri.parse('$_baseUrl/send_text'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'text': text}),
    );
  }

  Future<void> _sendPdf() async {
    if (!_connected) return;
    final result = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['pdf'],
    );
    if (result.isEmpty || result.first.path == null) return;
    final path = result.first.path!;
    final res = await http.post(
      Uri.parse('$_baseUrl/send_pdf'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'file_path': path}),
    );
    if (res.statusCode != 200)
      _showSnack('PDF gönderilemedi: ${res.body}');
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: Row(
        children: [
          // SOL PANEL: Ayarlar ve Metrikler
          Container(
            width: 300,
            color: const Color(0xFF1A1D24),
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text(
                  'KTÜ Güvenli Haberleşme',
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                  ),
                ),
                const SizedBox(height: 16),
                TextField(
                  controller: _bridgePortCtrl,
                  enabled: !_connected,
                  decoration: const InputDecoration(
                    labelText: 'Lokal Köprü Portu',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: _hostCtrl,
                  enabled: !_connected,
                  decoration: const InputDecoration(
                    labelText: 'Sunucu IP',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 10),
                TextField(
                  controller: _nameCtrl,
                  enabled: !_connected,
                  decoration: const InputDecoration(
                    labelText: 'İstemci Adı',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 12),
                SegmentedButton<String>(
                  segments: const [
                    ButtonSegment(
                      value: 'insecure',
                      label: Text('Güvensiz'),
                    ),
                    ButtonSegment(value: 'secure', label: Text('Güvenli')),
                  ],
                  selected: {_mode},
                  onSelectionChanged: _connected
                      ? null
                      : (s) => setState(() => _mode = s.first),
                ),
                const SizedBox(height: 12),
                if (_mode == 'secure')
                  DropdownButtonFormField<String>(
                    value: _method,
                    decoration: const InputDecoration(
                      labelText: 'Anahtar Dağıtımı',
                      border: OutlineInputBorder(),
                    ),
                    items: const [
                      DropdownMenuItem(
                        value: 'RSA',
                        child: Text('RSA-2048'),
                      ),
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
                    onChanged: _connected
                        ? null
                        : (v) => setState(() => _method = v!),
                  ),
                const SizedBox(height: 16),
                FilledButton.icon(
                  onPressed: _loading
                      ? null
                      : (_connected ? _disconnect : _connect),
                  icon: Icon(
                    _connected ? Icons.link_off : Icons.lock_open,
                  ),
                  label: Text(_connected ? 'Bağlantıyı Kes' : 'Bağlan'),
                ),
                const Spacer(),
                if (_connected && _mode == 'secure')
                  Card(
                    color: const Color(0xFF232834),
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Aktif: $_method + AES-128',
                            style: const TextStyle(
                              fontWeight: FontWeight.bold,
                              color: Colors.tealAccent,
                            ),
                          ),
                          const SizedBox(height: 6),
                          Text('Üretim: $_genMs ms'),
                          Text('Değişim: $_exchMs ms'),
                          Text('Paket: $_bytes byte'),
                        ],
                      ),
                    ),
                  ),
              ],
            ),
          ),

          // SAĞ PANEL: Sohbet ve PDF Gönderimi
          Expanded(
            child: Column(
              children: [
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 16,
                    vertical: 12,
                  ),
                  color: const Color(0xFF14171D),
                  child: Row(
                    children: [
                      Icon(
                        Icons.circle,
                        size: 12,
                        color: _connected
                            ? Colors.greenAccent
                            : Colors.redAccent,
                      ),
                      const SizedBox(width: 8),
                      Text(
                        _connected
                            ? 'Bağlı (${_mode.toUpperCase()} - $_method)'
                            : 'Bağlı Değil',
                      ),
                    ],
                  ),
                ),
                Expanded(
                  child: ListView.builder(
                    padding: const EdgeInsets.all(16),
                    itemCount: _messages.length,
                    itemBuilder: (_, i) {
                      final msg = _messages[i];
                      final mine = msg['mine'] == true;
                      final isPdf = msg['type'] == 'pdf';
                      return Align(
                        alignment: mine
                            ? Alignment.centerRight
                            : Alignment.centerLeft,
                        child: Container(
                          margin: const EdgeInsets.symmetric(vertical: 4),
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: mine
                                ? Colors.teal.shade800
                                : const Color(0xFF262B36),
                            borderRadius: BorderRadius.circular(12),
                          ),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text(
                                msg['sender'],
                                style: const TextStyle(
                                  fontSize: 11,
                                  color: Colors.white70,
                                ),
                              ),
                              const SizedBox(height: 4),
                              Row(
                                mainAxisSize: MainAxisSize.min,
                                children: [
                                  if (isPdf)
                                    const Padding(
                                      padding: EdgeInsets.only(right: 6),
                                      child: Icon(
                                        Icons.picture_as_pdf,
                                        color: Colors.redAccent,
                                        size: 18,
                                      ),
                                    ),
                                  Flexible(child: Text(msg['content'])),
                                ],
                              ),
                            ],
                          ),
                        ),
                      );
                    },
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.all(12),
                  child: Row(
                    children: [
                      IconButton.filledTonal(
                        onPressed: _connected ? _sendPdf : null,
                        icon: const Icon(Icons.attach_file),
                        tooltip: 'PDF Gönder',
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: TextField(
                          controller: _msgCtrl,
                          enabled: _connected,
                          onSubmitted: (_) => _sendText(),
                          decoration: const InputDecoration(
                            hintText: 'Mesaj yaz...',
                            border: OutlineInputBorder(),
                          ),
                        ),
                      ),
                      const SizedBox(width: 8),
                      FilledButton.icon(
                        onPressed: _connected ? _sendText : null,
                        icon: const Icon(Icons.send),
                        label: const Text('Gönder'),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
