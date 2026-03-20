class UserProfile {
  UserProfile({
    required this.userId,
    this.age,
    this.gender,
    this.countryCode,
    this.profession,
    required this.goals,
    required this.personalityTraits,
    required this.language,
    required this.timezone,
    required this.onboardingComplete,
  });

  final int userId;
  final int? age;
  final String? gender;
  final String? countryCode;
  final String? profession;
  final Map<String, dynamic> goals;
  final Map<String, dynamic> personalityTraits;
  final String language;
  final String timezone;
  final bool onboardingComplete;

  factory UserProfile.fromJson(Map<String, dynamic> json) => UserProfile(
        userId: json['user_id'] as int,
        age: json['age'] as int?,
        gender: json['gender'] as String?,
        countryCode: json['country_code'] as String?,
        profession: json['profession'] as String?,
        goals: Map<String, dynamic>.from(json['goals_json'] as Map? ?? {}),
        personalityTraits:
            Map<String, dynamic>.from(json['personality_traits_json'] as Map? ?? {}),
        language: json['language'] as String? ?? 'en',
        timezone: json['timezone'] as String? ?? 'Europe/London',
        onboardingComplete: json['onboarding_complete'] as bool? ?? false,
      );
}
