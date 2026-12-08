import 'dart:ui';

import 'package:flutter/material.dart';
import 'services/python_process_service.dart';
import 'services/server_api_service.dart';
import 'viewmodels/server_viewmodel.dart';
import 'views/server_dashboard_view.dart';

void main() {
  final apiService = HttpServerApiService();
  final processService = PythonProcessService();
  final viewModel = ServerViewModel(apiService, processService);

  runApp(
    CryptoServerApp(viewModel: viewModel, processService: processService),
  );
}

class CryptoServerApp extends StatefulWidget {
  final ServerViewModel viewModel;
  final IPythonProcessService processService;

  const CryptoServerApp({
    super.key,
    required this.viewModel,
    required this.processService,
  });

  @override
  State<CryptoServerApp> createState() => _CryptoServerAppState();
}

class _CryptoServerAppState extends State<CryptoServerApp> {
  late final AppLifecycleListener _lifecycleListener;

  @override
  void initState() {
    super.initState();
    _lifecycleListener = AppLifecycleListener(
      onExitRequested: () async {
        await widget.processService.stopProcess();
        return AppExitResponse.exit;
      },
    );
  }

  @override
  void dispose() {
    _lifecycleListener.dispose();
    widget.viewModel.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'KTÜ Kripto Sunucu Komuta Merkezi',
      debugShowCheckedModeBanner: false,
      theme: ThemeData.dark(useMaterial3: true),
      home: ServerDashboardView(vm: widget.viewModel),
    );
  }
}
