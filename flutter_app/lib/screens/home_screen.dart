import 'package:flutter/material.dart';

import 'challenge_screen.dart';
import 'dashboard_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final pages = [const ChallengeScreen(), const DashboardScreen()];
    return Scaffold(
      body: pages[_index],
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (value) => setState(() => _index = value),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.psychology_outlined), label: 'Daily'),
          NavigationDestination(icon: Icon(Icons.insights_outlined), label: 'Progress'),
        ],
      ),
    );
  }
}
