class ChatMessage {
  final String sender;
  final String type;
  final String content;
  final bool isMine;

  const ChatMessage({
    required this.sender,
    required this.type,
    required this.content,
    required this.isMine,
  });

  bool get isPdf => type == 'pdf';

  factory ChatMessage.fromJson(Map<String, dynamic> json) {
    return ChatMessage(
      sender: json['sender'] ?? 'Bilinmeyen',
      type: json['type'] ?? 'text',
      content: json['content'] ?? '',
      isMine: json['mine'] == true,
    );
  }
}
