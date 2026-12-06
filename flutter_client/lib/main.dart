import 'package:flutter/material.dart';
import 'services/bridge_api_service.dart';
import 'viewmodels/chat_viewmodel.dart';
import 'views/chat_home_view.dart';

void main() {
  final apiService = BridgeApiService();
  final chatViewModel = ChatViewModel(apiService);
  runApp(KriptoApp(viewModel: chatViewModel));
}

class KriptoApp extends StatelessWidget {
  final ChatViewModel viewModel;
  const KriptoApp({super.key, required this.viewModel});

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
      home: ChatHomeView(viewModel: viewModel),
    );
  }
}
