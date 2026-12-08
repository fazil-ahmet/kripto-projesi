class ChatMessage {
  final String sender;
  final String type;
  final String content;
  final bool isMine;
  final String? filename;
  final String? fileB64;

  const ChatMessage({
    required this.sender,
    required this.type,
    required this.content,
    required this.isMine,
    this.filename,
    this.fileB64,
  });

  bool get isPdf => type == 'pdf';

  factory ChatMessage.fromJson(Map<String, dynamic> json) {
    return ChatMessage(
      sender: json['sender'] ?? 'Bilinmeyen',
      type: json['type'] ?? 'text',
      content: json['content'] ?? '',
      isMine: json['is_me'] == true || json['mine'] == true,
      filename: json['filename'],
      fileB64:
          json['file_b64'] ??
          json['pdf_b64'] ??
          json['file_base64'] ??
          json['data'],
    );
  }
}
