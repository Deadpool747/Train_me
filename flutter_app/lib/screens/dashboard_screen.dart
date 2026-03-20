import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../providers/app_providers.dart';

class DashboardScreen extends ConsumerWidget {
  const DashboardScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final dataAsync = ref.watch(dashboardProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Progress Dashboard')),
      body: dataAsync.when(
        data: (data) {
          if (data == null) {
            return const Center(child: Text('No user profile loaded.'));
          }
          return Padding(
            padding: const EdgeInsets.all(16),
            child: ListView(
              children: [
                Row(
                  children: [
                    _metricCard('Streak', '${data.streakDays} days'),
                    const SizedBox(width: 12),
                    _metricCard('7d Completion', '${data.completionRate7d.toStringAsFixed(1)}%'),
                  ],
                ),
                const SizedBox(height: 16),
                const Text('Behavioral Trait Scores'),
                const SizedBox(height: 12),
                SizedBox(
                  height: 240,
                  child: BarChart(
                    BarChartData(
                      barGroups: data.traitScores.asMap().entries.map((entry) {
                        final i = entry.key;
                        final trait = entry.value;
                        return BarChartGroupData(
                          x: i,
                          barRods: [
                            BarChartRodData(toY: trait.scoreValue, width: 18),
                          ],
                        );
                      }).toList(),
                      maxY: 100,
                      titlesData: FlTitlesData(
                        leftTitles: const AxisTitles(sideTitles: SideTitles(showTitles: true)),
                        bottomTitles: AxisTitles(
                          sideTitles: SideTitles(
                            showTitles: true,
                            getTitlesWidget: (value, _) {
                              final i = value.toInt();
                              if (i < 0 || i >= data.traitScores.length) return const SizedBox.shrink();
                              return Padding(
                                padding: const EdgeInsets.only(top: 6),
                                child: Text(data.traitScores[i].traitName.split('_').first),
                              );
                            },
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                const Text('Achievements'),
                const SizedBox(height: 8),
                ...data.achievements.map((a) => ListTile(leading: const Icon(Icons.emoji_events_outlined), title: Text(a))),
              ],
            ),
          );
        },
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('Error loading dashboard: $e')),
      ),
    );
  }

  Widget _metricCard(String label, String value) {
    return Expanded(
      child: Card(
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(label),
              const SizedBox(height: 8),
              Text(value, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
            ],
          ),
        ),
      ),
    );
  }
}
