import 'package:flutter_test/flutter_test.dart';
import 'package:cricpulse_mobile/main.dart';

void main() {
  testWidgets('CricPulse AI Mobile renders broadcast arena and AI Coach tab', (WidgetTester tester) async {
    final mockHome = {
      'provider_mode': {'provider_id': 'cricapi', 'is_demo': false},
      'live_matches': [
        {
          'id': 'live-1',
          'format': 'T20',
          'status': 'LIVE',
          'venue': 'Bengaluru',
          'is_demo': false,
          'home_win_prob': 64.0,
          'away_win_prob': 36.0,
          'status_text': 'Gujarat Gladiators vs Assam Rhinos — Innings Break',
          'tournament': {'short_name': 'ISCL 2026'},
          'home_team': {'name': 'Gujarat Gladiators', 'score': 'Yet to bat', 'overs': '-'},
          'away_team': {'name': 'Assam Rhinos', 'score': '33/8', 'overs': '9.0'},
        }
      ],
      'upcoming_matches': [],
      'completed_matches': [],
      'tournaments': [
        {'name': 'Super 90 League 2026', 'category': 'T20_LEAGUE', 'format': 'T20', 'season': '2026', 'is_demo': false}
      ],
      'news': [
        {'category': 'Match Analysis', 'title_en': 'Powerplay Blueprint', 'summary_en': 'T20 strike rate surge.'}
      ],
    };

    await tester.pumpWidget(CricPulseApp(injectedHomeData: mockHome));
    await tester.pumpAndSettle();

    expect(find.text('CricPulse AI'), findsOneWidget);
    expect(find.text('Gujarat Gladiators'), findsWidgets);

    await tester.tap(find.text('AI Coach'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Ask CricPulse AI Assistant'), findsOneWidget);
  });
}
