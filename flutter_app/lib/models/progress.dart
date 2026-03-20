class ResponseFeedback {
  ResponseFeedback({
    required this.responseId,
    required this.explanation,
    required this.traitDeltas,
    required this.updatedScores,
  });

  final int responseId;
  final String explanation;
  final Map<String, dynamic> traitDeltas;
  final Map<String, dynamic> updatedScores;

  factory ResponseFeedback.fromJson(Map<String, dynamic> json) => ResponseFeedback(
        responseId: json['response_id'] as int,
        explanation: json['explanation'] as String,
        traitDeltas: Map<String, dynamic>.from(json['trait_deltas'] as Map? ?? {}),
        updatedScores: Map<String, dynamic>.from(json['updated_scores'] as Map? ?? {}),
      );
}

class TraitScore {
  TraitScore({required this.traitName, required this.scoreValue, required this.uncertainty});

  final String traitName;
  final double scoreValue;
  final double uncertainty;

  factory TraitScore.fromJson(Map<String, dynamic> json) => TraitScore(
        traitName: json['trait_name'] as String,
        scoreValue: (json['score_value'] as num).toDouble(),
        uncertainty: (json['uncertainty'] as num).toDouble(),
      );
}

class DashboardData {
  DashboardData({
    required this.streakDays,
    required this.completionRate7d,
    required this.traitScores,
    required this.achievements,
  });

  final int streakDays;
  final double completionRate7d;
  final List<TraitScore> traitScores;
  final List<String> achievements;

  factory DashboardData.fromJson(Map<String, dynamic> json) => DashboardData(
        streakDays: json['streak_days'] as int,
        completionRate7d: (json['completion_rate_7d'] as num).toDouble(),
        traitScores: (json['trait_scores'] as List<dynamic>)
            .map((e) => TraitScore.fromJson(e as Map<String, dynamic>))
            .toList(),
        achievements: (json['achievements'] as List<dynamic>).cast<String>(),
      );
}
