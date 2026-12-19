import 'package:dsh_app/ui/common/secure_window_scope.dart';
import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('dsh/app');
  late List<Object?> secureCalls;

  setUp(() {
    secureCalls = [];
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async {
      if (call.method == 'setSecureWindow') {
        secureCalls.add((call.arguments as Map)['secure']);
      }
      return null;
    });
  });

  tearDown(() {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(channel, null);
  });

  testWidgets('keeps the window protected while mounted and releases it on unmount', (tester) async {
    await tester.pumpWidget(const SecureWindowScope(child: SizedBox()));
    expect(secureCalls, [true]);

    await tester.pumpWidget(const SizedBox());
    expect(secureCalls, [true, false]);
  });

  testWidgets('enabled follows the field and a disabled scope never asks the host', (tester) async {
    await tester.pumpWidget(const SecureWindowScope(enabled: false, child: SizedBox()));
    expect(secureCalls, isEmpty);

    await tester.pumpWidget(const SecureWindowScope(enabled: true, child: SizedBox()));
    expect(secureCalls, [true]);

    await tester.pumpWidget(const SecureWindowScope(enabled: false, child: SizedBox()));
    expect(secureCalls, [true, false]);

    await tester.pumpWidget(const SizedBox());
    expect(secureCalls, [true, false]);
  });

  testWidgets('a missing host channel is ignored', (tester) async {
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(channel, (_) async {
      throw MissingPluginException();
    });

    await tester.pumpWidget(const SecureWindowScope(child: SizedBox()));
    await tester.pumpWidget(const SizedBox());
    await tester.pump();

    expect(tester.takeException(), isNull);
  });
}
