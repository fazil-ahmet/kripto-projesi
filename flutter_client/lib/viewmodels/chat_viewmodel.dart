import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/foundation.dart';
import '../models/chat_message.dart';
import '../models/connection_metrics.dart';
import '../services/bridge_api_service.dart';

class ChatViewModel extends ChangeNotifier {
  final IBridgeApiService _apiService;

  ChatViewModel(this._apiService);

  String bridgeHost = '127.0.0.1';
  String bridgePort = '8001';
  String host = '127.0.0.1';
  String clientName = 'Istemci1';
  String mode = 'secure';
  String aesMode = 'manual'; // 'manual' veya 'library'
  String method = 'KYBER';

  bool isConnected = false;
  bool isLoading = false;
  String? errorMessage;

  ConnectionMetrics metrics = const ConnectionMetrics();
  List<ChatMessage> messages = [];
  Timer? _pollTimer;

  String get _baseUrl =>
      'http://${bridgeHost.trim()}:${bridgePort.trim()}';

  void setMode(String value) {
    if (isConnected) return;
    mode = value;
    notifyListeners();
  }

  void setAesMode(String value) {
    if (isConnected) return;
    aesMode = value;
    notifyListeners();
  }

  void setMethod(String value) {
    if (isConnected) return;
    method = value;
    notifyListeners();
  }

  Future<void> connect() async {
    isLoading = true;
    errorMessage = null;
    notifyListeners();
    try {
      metrics = await _apiService.connect(
        baseUrl: _baseUrl,
        host: host.trim(),
        name: clientName.trim(),
        mode: mode,
        method: method,
        aesMode: aesMode,
      );
      isConnected = true;
      _startPolling();
    } catch (e) {
      errorMessage =
          'Bağlantı başarısız: Python köprüsü çalışıyor mu? ($e)';
    } finally {
      isLoading = false;
      notifyListeners();
    }
  }

  Future<void> disconnect() async {
    _pollTimer?.cancel();
    try {
      await _apiService.disconnect(_baseUrl);
    } catch (_) {}
    isConnected = false;
    notifyListeners();
  }

  Future<void> sendText(String text) async {
    final trimmed = text.trim();
    if (trimmed.isEmpty || !isConnected) return;
    try {
      await _apiService.sendText(_baseUrl, trimmed);
    } catch (e) {
      errorMessage = 'Mesaj gönderilemedi: $e';
      notifyListeners();
    }
  }

  Future<void> pickAndSendPdf() async {
    if (!isConnected) return;
    final result = await FilePicker.pickFiles(
      type: FileType.custom,
      allowedExtensions: ['pdf'],
    );
    if (result.isEmpty || result.first.path == null) return;

    final file = result.first;
    try {
      final bytes = await File(file.path!).readAsBytes();
      final fileB64 = base64Encode(bytes);
      await _apiService.sendPdf(_baseUrl, file.name, fileB64);
    } catch (e) {
      errorMessage = 'PDF gönderilemedi: $e';
      notifyListeners();
    }
  }

  void _startPolling() {
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(const Duration(milliseconds: 500), (
      _,
    ) async {
      try {
        final snapshot = await _apiService.fetchMessages(_baseUrl);
        isConnected = snapshot.connected;
        messages = snapshot.messages;
        notifyListeners();
      } catch (_) {}
    });
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    super.dispose();
  }
}
