import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/progress.dart';
import '../models/scenario.dart';
import '../services/api_service.dart';
import '../services/local_store.dart';

final apiProvider = Provider<ApiService>((ref) => ApiService());
final localStoreProvider = Provider<LocalStore>((ref) => LocalStore());

final userIdProvider = StateProvider<int?>((ref) => null);

final dailyChallengeProvider = FutureProvider<DailyChallenge?>((ref) async {
  final userId = ref.watch(userIdProvider);
  if (userId == null) return null;
  return ref.read(apiProvider).fetchDailyChallenge(userId);
});

final dashboardProvider = FutureProvider<DashboardData?>((ref) async {
  final userId = ref.watch(userIdProvider);
  if (userId == null) return null;
  return ref.read(apiProvider).fetchDashboard(userId);
});

class SessionProgress {
  SessionProgress({required this.answers, required this.explanations});

  final Map<int, int> answers;
  final Map<int, String> explanations;

  SessionProgress copyWith({Map<int, int>? answers, Map<int, String>? explanations}) =>
      SessionProgress(answers: answers ?? this.answers, explanations: explanations ?? this.explanations);
}

class SessionProgressNotifier extends StateNotifier<SessionProgress> {
  SessionProgressNotifier(this._api) : super(SessionProgress(answers: {}, explanations: {}));

  final ApiService _api;

  Future<void> submit({
    required int sessionId,
    required int scenarioId,
    required int optionId,
    String? freeText,
  }) async {
    final feedback = await _api.submitResponse(
      sessionId: sessionId,
      scenarioId: scenarioId,
      optionId: optionId,
      freeText: freeText,
    );

    final answers = Map<int, int>.from(state.answers)..[scenarioId] = optionId;
    final explanations = Map<int, String>.from(state.explanations)..[scenarioId] = feedback.explanation;
    state = state.copyWith(answers: answers, explanations: explanations);
  }
}

final sessionProgressProvider = StateNotifierProvider<SessionProgressNotifier, SessionProgress>(
  (ref) => SessionProgressNotifier(ref.read(apiProvider)),
);
