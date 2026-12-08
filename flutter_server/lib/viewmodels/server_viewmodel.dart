import 'dart:async';
import 'package:flutter/foundation.dart';
import '../models/server_snapshot.dart';
import '../services/python_process_service.dart';
import '../services/server_api_service.dart';

class ServerViewModel extends ChangeNotifier {
  final IServerApiService _apiService;
  final IPythonProcessService _processService;

  ServerViewModel(this._apiService, this._processService) {
    _loadLocalIp();
    _startPolling();
  }

  String apiBaseUrl = 'http://127.0.0.1:8000';
  String localIp = '127.0.0.1';
  int tcpPort = 5000;
  bool isBusy = false;
  bool bridgeOnline = false;
  String? popupError;
  ServerSnapshot snapshot = const ServerSnapshot();
  Timer? _pollTimer;

  Future<void> _loadLocalIp() async {
    localIp = await _processService.getLocalIpAddress();
    notifyListeners();
  }

  void clearPopupError() {
    popupError = null;
    notifyListeners();
  }

  Future<void> toggleServer() async {
    isBusy = true;
    popupError = null;
    notifyListeners();
    try {
      if (snapshot.isRunning) {
        try {
          await _apiService.stopServer(apiBaseUrl);
        } catch (_) {}
        await _processService.stopProcess();
        snapshot = const ServerSnapshot(isRunning: false, tcpPort: 5000);
        bridgeOnline = false;
      } else {
        await _processService.ensureStarted();

        bool ready = false;
        for (int i = 0; i < 25; i++) {
          try {
            await _apiService.fetchStatus(apiBaseUrl);
            ready = true;
            break;
          } catch (_) {
            await Future.delayed(const Duration(milliseconds: 200));
          }
        }

        if (!ready) {
          final pyErr = _processService.lastErrorOutput;
          await _processService.stopProcess();
          throw Exception(
            pyErr.isNotEmpty
                ? 'Python Hatası:\n$pyErr'
                : 'Python servisi (server.py) başlatılamadı (Port 8000 yanıt vermiyor).',
          );
        }

        await _apiService.startServer(apiBaseUrl, tcpPort);
        await _refreshNow();
      }
    } catch (e) {
      popupError = e.toString().replaceFirst('Exception: ', '');
    } finally {
      isBusy = false;
      notifyListeners();
    }
  }

  Future<void> _refreshNow() async {
    try {
      snapshot = await _apiService.fetchStatus(apiBaseUrl);
      bridgeOnline = true;
    } catch (_) {
      bridgeOnline = false;
      if (snapshot.isRunning) {
        snapshot = const ServerSnapshot(isRunning: false, tcpPort: 5000);
      }
    }
    notifyListeners();
  }

  void _startPolling() {
    _pollTimer?.cancel();
    _pollTimer = Timer.periodic(
      const Duration(milliseconds: 500),
      (_) => _refreshNow(),
    );
  }

  @override
  void dispose() {
    _pollTimer?.cancel();
    _processService.stopProcess();
    super.dispose();
  }
}
