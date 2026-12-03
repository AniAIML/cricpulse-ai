import 'package:flutter_test/flutter_test.dart';
import 'package:cricpulse_mobile/main.dart';

void main() {
  testWidgets('CricPulse AI Mobile supports tapping matches into 6-tab Match Centre, Tournaments, Players & AI', (WidgetTester tester) async {
    final mockHome = {
      'provider_mode': {'provider_id': 'cricapi', 'is_demo': false},
      'live_matches': [
        {
          'id': 'live-1',
          'format': 'T20',
          'status': 'LIVE',
          'venue': 'Bengaluru',
          'city': 'Bengaluru',
          'is_demo': false,
          'crr': 7.33,
          'rrr': null,
          'home_win_prob': 54.0,
          'away_win_prob': 46.0,
          'status_text': 'Abu Dhabi Knight Riders opt to bowl',
          'tournament': {'id': 'trn-1', 'short_name': 'ILT20 2026', 'name': 'International League T20 2026'},
          'home_team': {'code': 'ABD', 'name': 'Abu Dhabi Knight Riders', 'score': 'Yet to bat', 'overs': '-'},
          'away_team': {'code': 'GG', 'name': 'Gujarat Gladiators', 'score': '66/2', 'overs': '9.0'},
        }
      ],
      'upcoming_matches': [],
      'completed_matches': [],
      'tournaments': [
        {'id': 'trn-1', 'name': 'International League T20 2026', 'category': 'T20_LEAGUE', 'format': 'T20', 'season': '2026', 'is_demo': false}
      ],
      'popular_players': [
        {'id': 'pl-kohli', 'full_name': 'Virat Kohli', 'country': 'India', 'playing_role': 'Top-Order Batter', 'jersey_number': 18, 'batting_style': 'RHB', 'bowling_style': 'RAM', 'bio': 'Chase master', 'statistics': []},
      ],
      'teams': [
        {'id': 'tm-ind', 'code': 'IND', 'name': 'India', 'team_type': 'INTERNATIONAL', 'icc_ranking_t20': 1},
      ],
      'news': [
        {'category': 'Match Analysis', 'title_en': 'Powerplay Blueprint', 'summary_en': 'T20 strike rate surge.'}
      ],
    };

    final mockBundle = {
      'overview': {
        ...((mockHome['live_matches'] as List).first as Map<String, dynamic>),
        'batters_at_crease': [
          {'name': 'Heinrich Klaasen', 'runs': 19, 'balls': 15, 'strike_rate': 126.67, 'on_strike': true},
        ],
        'playing_xi': {'ABD': ['Jason Holder'], 'GG': ['Heinrich Klaasen']},
      },
      'scorecard': {'innings': []},
      'commentary': [
        {'overs_label': '9.0', 'bowler': 'Jason Holder', 'batter': 'Heinrich Klaasen', 'runs_total': 1, 'is_wicket': false, 'text': 'Crisp single.'}
      ],
      'analytics': {
        'projected_score': {'low': 142, 'mid': 154, 'high': 166},
        'win_probability': {'home_win_prob': 54.0, 'away_win_prob': 46.0, 'momentum_label': 'Balanced', 'factors': []},
      },
    };

    await tester.pumpWidget(CricPulseApp(injectedHomeData: mockHome, injectedMatchBundle: mockBundle));
    await tester.pumpAndSettle();

    // Tap the Match card -> redirects into full 6-tab MatchDetailScreen!
    await tester.tap(find.text('Scorecard →').first);
    await tester.pumpAndSettle();

    expect(find.text('Overview'), findsOneWidget);
    expect(find.text('Commentary'), findsOneWidget);
    expect(find.text('Heinrich Klaasen*'), findsOneWidget);

    // Tap Commentary tab
    await tester.tap(find.text('Commentary'));
    await tester.pumpAndSettle();
    expect(find.textContaining('Crisp single.'), findsOneWidget);
  });
}
