import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'providers/app_providers.dart';
import 'screens/home_screen.dart';
import 'screens/onboarding_screen.dart';

void main() {
  runApp(const ProviderScope(child: TrainMeApp()));
}

class TrainMeApp extends ConsumerStatefulWidget {
  const TrainMeApp({super.key});

  @override
  ConsumerState<TrainMeApp> createState() => _TrainMeAppState();
}

class _TrainMeAppState extends ConsumerState<TrainMeApp> {
  bool _loaded = false;

  @override
  void initState() {
    super.initState();
    _init();
  }

  Future<void> _init() async {
    final store = ref.read(localStoreProvider);
    final userId = await store.getUserId();
    ref.read(userIdProvider.notifier).state = userId;
    if (mounted) {
      setState(() {
        _loaded = true;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final userId = ref.watch(userIdProvider);
    return MaterialApp(
      title: 'Train Me',
      theme: ThemeData(
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF0D6E6E)),
        useMaterial3: true,
      ),
      home: !_loaded
          ? const Scaffold(body: Center(child: CircularProgressIndicator()))
          : userId == null
              ? const OnboardingScreen()
              : const HomeScreen(),
    );
  }
}
