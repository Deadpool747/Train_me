import 'package:dio/dio.dart';

import '../models/progress.dart';
import '../models/scenario.dart';
import '../models/user_profile.dart';

class ApiService {
  ApiService({String? baseUrl}) : _dio = Dio(BaseOptions(baseUrl: baseUrl ?? _baseUrlFromEnv));

  static const String _baseUrlFromEnv = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://10.0.2.2:8000/api/v1',
  );

  final Dio _dio;

  Future<int> createUser(String email) async {
    final res = await _dio.post<Map<String, dynamic>>('/users', data: {'email': email});
    return res.data!['user_id'] as int;
  }

  Future<UserProfile> upsertProfile(int userId, Map<String, dynamic> payload) async {
    final res = await _dio.put<Map<String, dynamic>>('/users/$userId/profile', data: payload);
    return UserProfile.fromJson(res.data!);
  }

  Future<DailyChallenge> fetchDailyChallenge(int userId) async {
    final res = await _dio.get<Map<String, dynamic>>('/challenges/$userId/daily');
    return DailyChallenge.fromJson(res.data!);
  }

  Future<ResponseFeedback> submitResponse({
    required int sessionId,
    required int scenarioId,
    required int optionId,
    String? freeText,
    int confidence = 3,
    int responseTimeMs = 0,
  }) async {
    final res = await _dio.post<Map<String, dynamic>>(
      '/responses/submit',
      data: {
        'session_id': sessionId,
        'scenario_id': scenarioId,
        'selected_option_id': optionId,
        'free_text_response': freeText,
        'confidence': confidence,
        'response_time_ms': responseTimeMs,
      },
    );
    return ResponseFeedback.fromJson(res.data!);
  }

  Future<DashboardData> fetchDashboard(int userId) async {
    final res = await _dio.get<Map<String, dynamic>>('/dashboard/$userId');
    return DashboardData.fromJson(res.data!);
  }
}
