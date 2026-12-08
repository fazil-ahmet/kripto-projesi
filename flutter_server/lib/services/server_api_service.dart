import 'dart:convert';
import 'package:http/http.dart' as http;
import '../models/server_snapshot.dart';

abstract class IServerApiService {
  Future<void> startServer(String baseUrl, int tcpPort);
  Future<void> stopServer(String baseUrl);
  Future<ServerSnapshot> fetchStatus(String baseUrl);
}

class HttpServerApiService implements IServerApiService {
  @override
  Future<void> startServer(String baseUrl, int tcpPort) async {
    final res = await http.post(
      Uri.parse('$baseUrl/start'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'port': tcpPort}),
    );
    if (res.statusCode != 200) throw Exception('Sunucu başlatılamadı');
  }

  @override
  Future<void> stopServer(String baseUrl) async {
    final res = await http.post(Uri.parse('$baseUrl/stop'));
    if (res.statusCode != 200) throw Exception('Sunucu durdurulamadı');
  }

  @override
  Future<ServerSnapshot> fetchStatus(String baseUrl) async {
    final res = await http.get(Uri.parse('$baseUrl/status'));
    if (res.statusCode != 200) throw Exception('Durum alınamadı');
    return ServerSnapshot.fromJson(jsonDecode(utf8.decode(res.bodyBytes)));
  }
}