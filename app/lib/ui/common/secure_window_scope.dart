// Keeps the activity window out of screenshots, screen recording and the
// recents snapshot while a secret is on screen. A secret field is wrapped in
// one, so ordinary screens (and PetScreenshot) are untouched; the host counts
// overlapping scopes and sets FLAG_SECURE only while at least one is mounted.
// On a host without the dsh/app channel the call is ignored.

import 'dart:async';

import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';

class SecureWindowScope extends StatefulWidget {
  const SecureWindowScope({super.key, this.enabled = true, required this.child});

  /// False when the field may not hold a secret (a prompt of plain text):
  /// nothing is asked of the host.
  final bool enabled;
  final Widget child;

  @override
  State<SecureWindowScope> createState() => _SecureWindowScopeState();
}

class _SecureWindowScopeState extends State<SecureWindowScope> {
  static const _channel = MethodChannel('dsh/app');
  bool _held = false;

  void _send(bool secure) {
    unawaited(
      _channel.invokeMethod<void>('setSecureWindow', {'secure': secure}).catchError((Object _) {}),
    );
  }

  void _sync() {
    final want = widget.enabled;
    if (want == _held) return;
    _held = want;
    _send(want);
  }

  @override
  void initState() {
    super.initState();
    _sync();
  }

  @override
  void didUpdateWidget(SecureWindowScope oldWidget) {
    super.didUpdateWidget(oldWidget);
    _sync();
  }

  @override
  void dispose() {
    if (_held) {
      _held = false;
      _send(false);
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => widget.child;
}
