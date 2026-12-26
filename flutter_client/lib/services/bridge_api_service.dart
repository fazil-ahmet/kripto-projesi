import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/chat_message.dart';
import '../models/connection_metrics.dart';

abstract class IBridgeApiService {
  Future<ConnectionMetrics> connect({
    required String baseUrl,
    required String host,
    required String name,
    required String mode,
    required String method,
    required String aesMode,
  });
  Future<void> disconnect(String baseUrl);
  Future<void> sendText(String baseUrl, String text);
  Future<void> sendPdf(String baseUrl, String filename, String fileB64);
  Future<({bool connected, List<ChatMessage> messages})> fetchMessages(
    String baseUrl,
  );
}

class BridgeApiService implements IBridgeApiService {
  @override
  Future<ConnectionMetrics> connect({
    required String baseUrl,
    required String host,
    required String name,
    required String mode,
    required String method,
    required String aesMode,
  }) async {
    final res = await http.post(
      Uri.parse('$baseUrl/connect'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'host': host,
        'port': 5000,
        'name': name,
        'mode': mode,
        'method': method,
        'aes_mode': aesMode,
      }),
    );
    if (res.statusCode != 200) throw Exception(res.body);
    final data = jsonDecode(res.body);
    return ConnectionMetrics.fromJson(data['metrics'] ?? {});
  }

  @override
  Future<void> disconnect(String baseUrl) async {
    await http.post(Uri.parse('$baseUrl/disconnect'));
  }

  @override
  Future<void> sendText(String baseUrl, String text) async {
    final res = await http.post(
      Uri.parse('$baseUrl/send_text'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'text': text}),
    );
    if (res.statusCode != 200) throw Exception(res.body);
  }

  @override
  Future<void> sendPdf(
    String baseUrl,
    String filename,
    String fileB64,
  ) async {
    final res = await http.post(
      Uri.parse('$baseUrl/send_pdf'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'filename': filename, 'file_b64': fileB64}),
    );
    if (res.statusCode != 200) throw Exception(res.body);
  }

  @override
  Future<({bool connected, List<ChatMessage> messages})> fetchMessages(
    String baseUrl,
  ) async {
    final res = await http.get(Uri.parse('$baseUrl/messages'));
    if (res.statusCode != 200) throw Exception(res.body);
    final data = jsonDecode(res.body);
    final list = (data['messages'] as List? ?? [])
        .map((e) => ChatMessage.fromJson(e as Map<String, dynamic>))
        .toList();
    return (connected: data['connected'] == true, messages: list);
  }
}
