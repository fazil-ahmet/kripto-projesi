class ConnectionMetrics {
  final double genMs;
  final double exchMs;
  final int bytes;

  const ConnectionMetrics({
    this.genMs = 0,
    this.exchMs = 0,
    this.bytes = 0,
  });

  factory ConnectionMetrics.fromJson(Map<String, dynamic> json) {
    return ConnectionMetrics(
      genMs: (json['gen_ms'] as num?)?.toDouble() ?? 0,
      exchMs: (json['exch_ms'] as num?)?.toDouble() ?? 0,
      bytes: (json['bytes'] as num?)?.toInt() ?? 0,
    );
  }
}
