class ConnectedClientModel {
  final String clientId;
  final String name;
  final String ip;
  final String mode;
  final String method;
  final String sessionKeyHex;
  final double genMs;
  final double exchMs;
  final String connectedAt;

  const ConnectedClientModel({
    required this.clientId,
    required this.name,
    required this.ip,
    required this.mode,
    required this.method,
    required this.sessionKeyHex,
    required this.genMs,
    required this.exchMs,
    required this.connectedAt,
  });

  factory ConnectedClientModel.fromJson(Map<String, dynamic> json) {
    return ConnectedClientModel(
      clientId: json['client_id'] ?? '',
      name: json['name'] ?? '',
      ip: json['ip'] ?? '',
      mode: json['mode'] ?? 'secure',
      method: json['method'] ?? 'NONE',
      sessionKeyHex: json['session_key_hex'] ?? '',
      genMs: (json['gen_ms'] as num?)?.toDouble() ?? 0.0,
      exchMs: (json['exch_ms'] as num?)?.toDouble() ?? 0.0,
      connectedAt: json['connected_at'] ?? '',
    );
  }
}

class PacketRelayModel {
  final String timestamp;
  final String sender;
  final String receiver;
  final String msgType;
  final String incomingCipherPreview;
  final String decryptedPlaintext;
  final String outgoingCipherPreview;
  final String senderMethod;
  final String receiverMethod;

  const PacketRelayModel({
    required this.timestamp,
    required this.sender,
    required this.receiver,
    required this.msgType,
    required this.incomingCipherPreview,
    required this.decryptedPlaintext,
    required this.outgoingCipherPreview,
    required this.senderMethod,
    required this.receiverMethod,
  });

  factory PacketRelayModel.fromJson(Map<String, dynamic> json) {
    return PacketRelayModel(
      timestamp: json['timestamp'] ?? '',
      sender: json['sender'] ?? '',
      receiver: json['receiver'] ?? '',
      msgType: json['msg_type'] ?? 'text',
      incomingCipherPreview: json['incoming_cipher_preview'] ?? '',
      decryptedPlaintext: json['decrypted_plaintext'] ?? '',
      outgoingCipherPreview: json['outgoing_cipher_preview'] ?? '',
      senderMethod: json['sender_method'] ?? '',
      receiverMethod: json['receiver_method'] ?? '',
    );
  }
}

class ServerSnapshot {
  final bool isRunning;
  final int tcpPort;
  final List<ConnectedClientModel> activeClients;
  final List<PacketRelayModel> packetLogs;

  const ServerSnapshot({
    this.isRunning = false,
    this.tcpPort = 5000,
    this.activeClients = const [],
    this.packetLogs = const [],
  });

  factory ServerSnapshot.fromJson(Map<String, dynamic> json) {
    final clientsJson = (json['active_clients'] as List<dynamic>?) ?? [];
    final logsJson = (json['packet_logs'] as List<dynamic>?) ?? [];
    return ServerSnapshot(
      isRunning: json['is_running'] ?? false,
      tcpPort: json['tcp_port'] ?? 5000,
      activeClients: clientsJson.map((e) => ConnectedClientModel.fromJson(e)).toList(),
      packetLogs: logsJson.map((e) => PacketRelayModel.fromJson(e)).toList(),
    );
  }
}