import 'package:flutter_test/flutter_test.dart';
import 'package:cricpulse_mobile/main.dart';

void main() {
  testWidgets('CricPulse AI Mobile renders live demo matches and navigation tabs', (WidgetTester tester) async {
    final mockHome = {
      'provider_mode': {'provider_id': 'demo', 'is_demo': true},
      'live_matches': [
        {
          'id': 'mat-ind-aus-live',
          'format': 'T20',
          'status': 'LIVE',
          'city': 'Mumbai',
          'is_demo': true,
          'status_text': 'DEMO MATCH · India need 32 runs in 22 balls',
          'tournament': {'short_name': 'ICC T20'},
          'home_team': {'name': 'India', 'score': '161/3', 'overs': '16.2'},
          'away_team': {'name': 'Australia', 'score': '192/6', 'overs': '20.0'},
        }
      ],
      'upcoming_matches': [],
      'completed_matches': [],
      'tournaments': [
        {'name': 'Indian Premier League (Demo Showcase)', 'category': 'IPL', 'format': 'T20', 'season': '2026', 'is_demo': true}
      ],
      'news': [
        {'category': 'Match Analysis', 'title_en': 'Powerplay Blueprint', 'summary_en': 'T20 strike rate surge.'}
      ],
    };

    await tester.pumpWidget(CricPulseApp(injectedHomeData: mockHome));
    await tester.pumpAndSettle();

    expect(find.text('CricPulse AI'), findsOneWidget);
    expect(find.textContaining('DEMO MODE ACTIVE'), findsOneWidget);
    expect(find.text('India'), findsOneWidget);
    expect(find.text('Australia'), findsOneWidget);

    await tester.tap(find.text('AI Coach'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Ask CricPulse AI Assistant'), findsOneWidget);
  });
}
