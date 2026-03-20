import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/scenario.dart';
import '../providers/app_providers.dart';

class ChallengeScreen extends ConsumerStatefulWidget {
  const ChallengeScreen({super.key});

  @override
  ConsumerState<ChallengeScreen> createState() => _ChallengeScreenState();
}

class _ChallengeScreenState extends ConsumerState<ChallengeScreen> {
  int _index = 0;
  final _noteController = TextEditingController();
  int? _selectedOptionId;

  @override
  Widget build(BuildContext context) {
    final challengeAsync = ref.watch(dailyChallengeProvider);
    final sessionProgress = ref.watch(sessionProgressProvider);

    return challengeAsync.when(
      data: (challenge) {
        if (challenge == null || challenge.scenarios.isEmpty) {
          return const Center(child: Text('No scenarios assigned yet.'));
        }
        final ScenarioItem scenario = challenge.scenarios[_index];
        final explanation = sessionProgress.explanations[scenario.id];
        final completed = sessionProgress.answers.length;

        return Scaffold(
          appBar: AppBar(
            title: Text('Daily Challenge (${completed}/10)'),
          ),
          body: Padding(
            padding: const EdgeInsets.all(16),
            child: ListView(
              children: [
                Text(
                  scenario.title,
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const SizedBox(height: 8),
                Text('Category: ${scenario.category}  | Difficulty: ${scenario.difficulty}'),
                const SizedBox(height: 12),
                Text(scenario.scenarioText),
                const SizedBox(height: 12),
                ...scenario.options.map(
                  (opt) => RadioListTile<int>(
                    value: opt.id,
                    groupValue: _selectedOptionId,
                    onChanged: (v) => setState(() => _selectedOptionId = v),
                    title: Text('${opt.optionLabel}. ${opt.optionText}'),
                  ),
                ),
                TextField(
                  controller: _noteController,
                  decoration: const InputDecoration(
                    labelText: 'Optional rationale',
                    hintText: 'Explain why you chose this response',
                  ),
                  maxLines: 3,
                ),
                const SizedBox(height: 12),
                FilledButton(
                  onPressed: _selectedOptionId == null
                      ? null
                      : () async {
                          await ref.read(sessionProgressProvider.notifier).submit(
                                sessionId: challenge.sessionId,
                                scenarioId: scenario.id,
                                optionId: _selectedOptionId!,
                                freeText: _noteController.text.trim().isEmpty
                                    ? null
                                    : _noteController.text.trim(),
                              );
                          if (mounted) {
                            setState(() {
                              _noteController.clear();
                              _selectedOptionId = null;
                              if (_index < challenge.scenarios.length - 1) {
                                _index += 1;
                              }
                            });
                          }
                        },
                  child: const Text('Submit Response'),
                ),
                if (explanation != null) ...[
                  const SizedBox(height: 12),
                  Card(
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Text('Feedback: $explanation'),
                    ),
                  ),
                ],
              ],
            ),
          ),
        );
      },
      loading: () => const Center(child: CircularProgressIndicator()),
      error: (e, _) => Center(child: Text('Error loading challenge: $e')),
    );
  }
}
