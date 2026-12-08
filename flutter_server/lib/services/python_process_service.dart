import 'dart:convert';
import 'dart:io';

abstract class IPythonProcessService {
  bool get isProcessRunning;
  String get lastErrorOutput;
  Future<void> ensureStarted();
  Future<void> stopProcess();
  Future<String> getLocalIpAddress();
}

class PythonProcessService implements IPythonProcessService {
  Process? _process;
  final List<String> _stderrLines = [];

  @override
  bool get isProcessRunning => _process != null;

  @override
  String get lastErrorOutput => _stderrLines.join('\n').trim();

  String _resolveProjectRoot() {
    final current = Directory.current.path;
    if (File('$current\\server.py').existsSync()) return current;
    final parent = Directory.current.parent.path;
    if (File('$parent\\server.py').existsSync()) return parent;
    return r'C:\Users\fazil\Desktop\kripto-projesi';
  }

  String _resolvePythonExecutable(String rootDir) {
    final venvPython = '$rootDir\\.venv\\Scripts\\python.exe';
    if (File(venvPython).existsSync()) return venvPython;

    final venv2Python = '$rootDir\\venv\\Scripts\\python.exe';
    if (File(venv2Python).existsSync()) return venv2Python;

    return 'python';
  }

  @override
  Future<void> ensureStarted() async {
    if (_process != null) return;
    _stderrLines.clear();

    final workingDir = _resolveProjectRoot();
    final pythonExe = _resolvePythonExecutable(workingDir);

    try {
      _process = await Process.start(
        pythonExe,
        ['-u', 'server.py'],
        workingDirectory: workingDir,
        runInShell: true,
      );
    } catch (e) {
      // 'python' bulunamazsa Windows Python Launcher ('py') dene
      _process = await Process.start(
        'py',
        ['-u', 'server.py'],
        workingDirectory: workingDir,
        runInShell: true,
      );
    }

    _process!.stderr.transform(utf8.decoder).listen((data) {
      if (data.trim().isNotEmpty) {
        _stderrLines.add(data.trim());
      }
    });

    _process!.exitCode.then((_) {
      _process = null;
    });
  }

  @override
  Future<void> stopProcess() async {
    if (_process != null) {
      final pid = _process!.pid;
      _process = null;
      if (Platform.isWindows) {
        await Process.run('taskkill', ['/F', '/T', '/PID', '$pid']);
      } else {
        Process.killPid(pid, ProcessSignal.sigkill);
      }
    }
  }

  @override
  Future<String> getLocalIpAddress() async {
    try {
      final interfaces = await NetworkInterface.list(
        type: InternetAddressType.IPv4,
      );
      for (final iface in interfaces) {
        for (final addr in iface.addresses) {
          if (!addr.isLoopback &&
              (addr.address.startsWith('192.168.') ||
                  addr.address.startsWith('10.'))) {
            return addr.address;
          }
        }
      }
    } catch (_) {}
    return '127.0.0.1';
  }
}
