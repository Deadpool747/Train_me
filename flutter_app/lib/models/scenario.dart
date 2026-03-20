class ScenarioOption {
  ScenarioOption({required this.id, required this.optionLabel, required this.optionText});

  final int id;
  final String optionLabel;
  final String optionText;

  factory ScenarioOption.fromJson(Map<String, dynamic> json) => ScenarioOption(
        id: json['id'] as int,
        optionLabel: json['option_label'] as String,
        optionText: json['option_text'] as String,
      );
}

class ScenarioItem {
  ScenarioItem({
    required this.id,
    required this.title,
    required this.scenarioText,
    required this.difficulty,
    required this.category,
    required this.options,
  });

  final int id;
  final String title;
  final String scenarioText;
  final int difficulty;
  final String category;
  final List<ScenarioOption> options;

  factory ScenarioItem.fromJson(Map<String, dynamic> json) => ScenarioItem(
        id: json['id'] as int,
        title: json['title'] as String,
        scenarioText: json['scenario_text'] as String,
        difficulty: json['difficulty'] as int,
        category: json['category'] as String,
        options: (json['options'] as List<dynamic>)
            .map((e) => ScenarioOption.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}

class DailyChallenge {
  DailyChallenge({required this.sessionId, required this.sessionDate, required this.scenarios});

  final int sessionId;
  final String sessionDate;
  final List<ScenarioItem> scenarios;

  factory DailyChallenge.fromJson(Map<String, dynamic> json) => DailyChallenge(
        sessionId: json['session_id'] as int,
        sessionDate: json['session_date'] as String,
        scenarios: (json['scenarios'] as List<dynamic>)
            .map((e) => ScenarioItem.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
}
