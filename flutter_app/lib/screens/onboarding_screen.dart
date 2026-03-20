import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../providers/app_providers.dart';
import 'home_screen.dart';

class OnboardingScreen extends ConsumerStatefulWidget {
  const OnboardingScreen({super.key});

  @override
  ConsumerState<OnboardingScreen> createState() => _OnboardingScreenState();
}

class _OnboardingScreenState extends ConsumerState<OnboardingScreen> {
  final _email = TextEditingController();
  final _age = TextEditingController();
  final _country = TextEditingController(text: 'GB');
  final _profession = TextEditingController();
  bool _loading = false;

  Future<void> _submit() async {
    setState(() => _loading = true);
    try {
      final api = ref.read(apiProvider);
      final store = ref.read(localStoreProvider);
      final userId = await api.createUser(_email.text.trim());
      await api.upsertProfile(userId, {
        'age': int.tryParse(_age.text.trim()),
        'gender': null,
        'country_code': _country.text.trim().toUpperCase(),
        'profession': _profession.text.trim(),
        'goals_json': {
          'leadership': 1,
          'decision_making': 1,
          'emotional_intelligence': 1,
        },
        'personality_traits_json': {},
        'language': 'en',
        'timezone': 'Europe/London',
      });
      await store.saveUserId(userId);
      ref.read(userIdProvider.notifier).state = userId;
      if (mounted) {
        Navigator.of(context).pushReplacement(MaterialPageRoute(builder: (_) => const HomeScreen()));
      }
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Train Me Setup')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text('Create your profile for personalized daily scenarios.'),
            const SizedBox(height: 12),
            TextField(controller: _email, decoration: const InputDecoration(labelText: 'Email')),
            TextField(controller: _age, decoration: const InputDecoration(labelText: 'Age'), keyboardType: TextInputType.number),
            TextField(controller: _country, decoration: const InputDecoration(labelText: 'Country Code (e.g. GB, US)')),
            TextField(controller: _profession, decoration: const InputDecoration(labelText: 'Profession')),
            const SizedBox(height: 16),
            FilledButton(
              onPressed: _loading ? null : _submit,
              child: _loading ? const CircularProgressIndicator() : const Text('Start Daily Training'),
            ),
          ],
        ),
      ),
    );
  }
}
