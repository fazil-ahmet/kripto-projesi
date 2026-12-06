import 'package:flutter/material.dart';
import '../viewmodels/chat_viewmodel.dart';
import 'widgets/message_bubble.dart';
import 'widgets/sidebar_panel.dart';

class ChatHomeView extends StatefulWidget {
  final ChatViewModel viewModel;
  const ChatHomeView({super.key, required this.viewModel});

  @override
  State<ChatHomeView> createState() => _ChatHomeViewState();
}

class _ChatHomeViewState extends State<ChatHomeView> {
  final _msgCtrl = TextEditingController();

  @override
  void dispose() {
    _msgCtrl.dispose();
    super.dispose();
  }

  void _handleSend() {
    widget.viewModel.sendText(_msgCtrl.text);
    _msgCtrl.clear();
  }

  Widget _buildChatArea(ChatViewModel vm) {
    return Column(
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
                color: vm.isConnected
                    ? Colors.greenAccent
                    : Colors.redAccent,
              ),
              const SizedBox(width: 8),
              Text(
                vm.isConnected
                    ? 'Bağlı (${vm.mode.toUpperCase()} - ${vm.method})'
                    : 'Bağlı Değil',
              ),
              const Spacer(),
              if (vm.errorMessage != null)
                Flexible(
                  child: Text(
                    vm.errorMessage!,
                    style: const TextStyle(
                      color: Colors.redAccent,
                      fontSize: 12,
                    ),
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
            ],
          ),
        ),
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.all(16),
            itemCount: vm.messages.length,
            itemBuilder: (_, i) => MessageBubble(message: vm.messages[i]),
          ),
        ),
        Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              IconButton.filledTonal(
                onPressed: vm.isConnected ? vm.pickAndSendPdf : null,
                icon: const Icon(Icons.attach_file),
                tooltip: 'PDF Gönder',
              ),
              const SizedBox(width: 8),
              Expanded(
                child: TextField(
                  controller: _msgCtrl,
                  enabled: vm.isConnected,
                  onSubmitted: (_) => _handleSend(),
                  decoration: const InputDecoration(
                    hintText: 'Mesaj yaz...',
                    border: OutlineInputBorder(),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              FilledButton.icon(
                onPressed: vm.isConnected ? _handleSend : null,
                icon: const Icon(Icons.send),
                label: const Text('Gönder'),
              ),
            ],
          ),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final vm = widget.viewModel;
    return ListenableBuilder(
      listenable: vm,
      builder: (context, _) {
        return Scaffold(
          body: SafeArea(
            child: LayoutBuilder(
              builder: (context, constraints) {
                final isMobile = constraints.maxWidth < 700;
                if (isMobile) {
                  return DefaultTabController(
                    length: 2,
                    child: Column(
                      children: [
                        const TabBar(
                          tabs: [
                            Tab(
                              icon: Icon(Icons.settings),
                              text: 'Ayarlar',
                            ),
                            Tab(icon: Icon(Icons.chat), text: 'Sohbet'),
                          ],
                        ),
                        Expanded(
                          child: TabBarView(
                            children: [
                              SingleChildScrollView(
                                child: SidebarPanel(
                                  vm: vm,
                                  isMobile: true,
                                ),
                              ),
                              _buildChatArea(vm),
                            ],
                          ),
                        ),
                      ],
                    ),
                  );
                }
                return Row(
                  children: [
                    SidebarPanel(vm: vm, isMobile: false),
                    Expanded(child: _buildChatArea(vm)),
                  ],
                );
              },
            ),
          ),
        );
      },
    );
  }
}
