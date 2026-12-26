import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';
import 'package:open_filex/open_filex.dart';
import 'package:path_provider/path_provider.dart';
import '../../models/chat_message.dart';

class MessageBubble extends StatelessWidget {
  final ChatMessage message;
  const MessageBubble({super.key, required this.message});

  Future<void> _openPdf(BuildContext context) async {
    final b64 = message.fileB64;
    if (b64 == null || b64.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('PDF verisi bulunamadı.')),
      );
      return;
    }

    try {
      final bytes = base64Decode(b64);
      final rawName = (message.filename ?? 'belge.pdf').replaceAll(
        RegExp(r'[\\/:*?"<>|]'),
        '_',
      );
      final safeName = rawName.toLowerCase().endsWith('.pdf')
          ? rawName
          : '$rawName.pdf';

      final tempDir = await getTemporaryDirectory();
      final filePath =
          '${tempDir.path}${Platform.pathSeparator}kripto_$safeName';

      final file = File(filePath);
      await file.writeAsBytes(bytes, flush: true);

      if (Platform.isAndroid || Platform.isIOS) {
        final result = await OpenFilex.open(file.path);
        if (result.type != ResultType.done && context.mounted) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text('PDF açılamadı: ${result.message}')),
          );
        }
      } else if (Platform.isWindows) {
        await Process.run('cmd', ['/c', 'start', '', file.path]);
      } else if (Platform.isMacOS) {
        await Process.run('open', [file.path]);
      } else if (Platform.isLinux) {
        await Process.run('xdg-open', [file.path]);
      }
    } catch (e) {
      if (context.mounted) {
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text('PDF açılamadı: $e')));
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final bubbleContent = Container(
      margin: const EdgeInsets.symmetric(vertical: 4),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: message.isMine
            ? Colors.teal.shade800
            : const Color(0xFF262B36),
        borderRadius: BorderRadius.circular(12),
        border: message.isPdf
            ? Border.all(color: Colors.redAccent.withValues(alpha: 0.5))
            : null,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            message.sender,
            style: const TextStyle(fontSize: 11, color: Colors.white70),
          ),
          const SizedBox(height: 4),
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (message.isPdf)
                const Padding(
                  padding: EdgeInsets.only(right: 6),
                  child: Icon(
                    Icons.picture_as_pdf,
                    color: Colors.redAccent,
                    size: 20,
                  ),
                ),
              Flexible(
                child: Text(
                  message.content,
                  style: TextStyle(
                    decoration: message.isPdf
                        ? TextDecoration.underline
                        : null,
                  ),
                ),
              ),
              if (message.isPdf)
                const Padding(
                  padding: EdgeInsets.only(left: 8),
                  child: Icon(
                    Icons.open_in_new,
                    size: 15,
                    color: Colors.white70,
                  ),
                ),
            ],
          ),
        ],
      ),
    );

    return Align(
      alignment: message.isMine
          ? Alignment.centerRight
          : Alignment.centerLeft,
      child: message.isPdf
          ? MouseRegion(
              cursor: SystemMouseCursors.click,
              child: GestureDetector(
                onTap: () => _openPdf(context),
                child: bubbleContent,
              ),
            )
          : bubbleContent,
    );
  }
}
