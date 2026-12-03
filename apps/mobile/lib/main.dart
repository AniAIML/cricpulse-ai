import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';

const String kDefaultApiBase = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://16.178.217.215:8080',
);

Future<Map<String, dynamic>> apiGet(String path) async {
  final client = HttpClient()..connectionTimeout = const Duration(seconds: 10);
  try {
    final req = await client.getUrl(Uri.parse('$kDefaultApiBase$path'));
    final resp = await req.close();
    final body = await resp.transform(utf8.decoder).join();
    if (resp.statusCode >= 400) {
      throw Exception('HTTP ${resp.statusCode}');
    }
    return jsonDecode(body) as Map<String, dynamic>;
  } finally {
    client.close(force: true);
  }
}

Future<Map<String, dynamic>> apiPost(String path, Map<String, dynamic> payload) async {
  final client = HttpClient()..connectionTimeout = const Duration(seconds: 16);
  try {
    final req = await client.postUrl(Uri.parse('$kDefaultApiBase$path'));
    req.headers.set(HttpHeaders.contentTypeHeader, 'application/json');
    req.add(utf8.encode(jsonEncode(payload)));
    final resp = await req.close();
    final body = await resp.transform(utf8.decoder).join();
    if (resp.statusCode >= 400) {
      throw Exception('HTTP ${resp.statusCode}');
    }
    return jsonDecode(body) as Map<String, dynamic>;
  } finally {
    client.close(force: true);
  }
}

void main() {
  runApp(const CricPulseApp());
}

class CricPulseApp extends StatefulWidget {
  final Map<String, dynamic>? injectedHomeData;
  final Map<String, dynamic>? injectedMatchBundle;

  const CricPulseApp({
    super.key,
    this.injectedHomeData,
    this.injectedMatchBundle,
  });

  @override
  State<CricPulseApp> createState() => _CricPulseAppState();
}

class _CricPulseAppState extends State<CricPulseApp> {
  ThemeMode _themeMode = ThemeMode.dark;
  String _lang = 'en';

  void _cycleTheme() {
    setState(() {
      if (_themeMode == ThemeMode.dark) {
        _themeMode = ThemeMode.light;
      } else if (_themeMode == ThemeMode.light) {
        _themeMode = ThemeMode.system;
      } else {
        _themeMode = ThemeMode.dark;
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'CricPulse AI',
      debugShowCheckedModeBanner: false,
      themeMode: _themeMode,
      theme: ThemeData(
        brightness: Brightness.light,
        colorSchemeSeed: const Color(0xFF00D9F5),
        scaffoldBackgroundColor: const Color(0xFFF1F5F9),
        useMaterial3: true,
      ),
      darkTheme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF030712),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF00D9F5),
          secondary: Color(0xFF00F5A0),
          surface: Color(0xFF0A1428),
        ),
        useMaterial3: true,
      ),
      home: CricPulseShell(
        language: _lang,
        onLanguageChanged: (l) => setState(() => _lang = l),
        onCycleTheme: _cycleTheme,
        injectedHomeData: widget.injectedHomeData,
        injectedMatchBundle: widget.injectedMatchBundle,
      ),
    );
  }
}

class CricPulseShell extends StatefulWidget {
  final String language;
  final ValueChanged<String> onLanguageChanged;
  final VoidCallback onCycleTheme;
  final Map<String, dynamic>? injectedHomeData;
  final Map<String, dynamic>? injectedMatchBundle;

  const CricPulseShell({
    super.key,
    required this.language,
    required this.onLanguageChanged,
    required this.onCycleTheme,
    this.injectedHomeData,
    this.injectedMatchBundle,
  });

  @override
  State<CricPulseShell> createState() => _CricPulseShellState();
}

class _CricPulseShellState extends State<CricPulseShell> {
  int _tabIndex = 0;
  String _feedFilter = 'ALL';
  Map<String, dynamic>? _homeData;
  List<dynamic>? _playersCache;
  List<dynamic>? _teamsCache;
  bool _loading = true;
  String? _error;

  String _playerSearch = '';
  final TextEditingController _aiController = TextEditingController();
  final List<Map<String, String>> _chatMessages = [];
  bool _askingAi = false;

  @override
  void initState() {
    super.initState();
    if (widget.injectedHomeData != null) {
      _homeData = widget.injectedHomeData;
      _playersCache = widget.injectedHomeData?['popular_players'] as List?;
      _teamsCache = widget.injectedHomeData?['teams'] as List?;
      _loading = false;
    } else {
      _loadDashboard();
    }
  }

  Future<void> _loadDashboard({bool forceRefresh = false}) async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await apiGet('/api/v1/home${forceRefresh ? "?refresh=true" : ""}');
      if (mounted) {
        setState(() {
          _homeData = data;
          _playersCache ??= data['popular_players'] as List?;
          _teamsCache ??= data['teams'] as List?;
          _loading = false;
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _error = e.toString();
          _loading = false;
        });
      }
    }
  }

  Future<void> _ensurePlayersLoaded() async {
    try {
      final res = await apiGet('/api/v1/players');
      if (mounted) setState(() => _playersCache = res['players'] as List? ?? []);
    } catch (_) {}
  }

  Future<void> _ensureTeamsLoaded() async {
    try {
      final res = await apiGet('/api/v1/teams');
      if (mounted) setState(() => _teamsCache = res['teams'] as List? ?? []);
    } catch (_) {}
  }

  void _openMatchDetail(Map<String, dynamic> matchCard) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => MatchDetailScreen(
          matchId: matchCard['id'].toString(),
          initialMatchCard: matchCard,
          language: widget.language,
          injectedBundle: widget.injectedMatchBundle,
        ),
      ),
    );
  }

  void _openTournamentDetail(String id, String name) {
    Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => TournamentDetailScreen(
          tournamentId: id,
          title: name,
          language: widget.language,
          onOpenMatch: _openMatchDetail,
        ),
      ),
    );
  }

  Future<void> _askAi(String question) async {
    if (question.trim().isEmpty || _askingAi) return;
    final liveList = (_homeData?['live_matches'] as List?) ?? [];
    final featured = (_homeData?['featured_matches'] as List?) ?? [];
    final matchId = liveList.isNotEmpty
        ? liveList.first['id']?.toString()
        : (featured.isNotEmpty ? featured.first['id']?.toString() : null);

    setState(() {
      _askingAi = true;
      _chatMessages.add({'role': 'user', 'text': question.trim()});
      _aiController.clear();
    });
    try {
      final res = await apiPost('/api/v1/ai/chat', {
        'question': question.trim(),
        'language': widget.language,
        'match_id': ?matchId,
      });
      if (mounted) {
        setState(() {
          _chatMessages.add({
            'role': 'assistant',
            'text': (res['reply'] ?? '').toString(),
          });
        });
      }
    } catch (e) {
      if (mounted) {
        setState(() {
          _chatMessages.add({'role': 'assistant', 'text': 'Unable to reach CricPulse Bedrock AI: $e'});
        });
      }
    } finally {
      if (mounted) setState(() => _askingAi = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        title: Row(
          children: [
            Container(
              width: 34,
              height: 34,
              decoration: BoxDecoration(
                gradient: const LinearGradient(colors: [Color(0xFF00D9F5), Color(0xFF00F5A0)]),
                borderRadius: BorderRadius.circular(10),
              ),
              child: const Icon(Icons.bolt, color: Color(0xFF030712), size: 22),
            ),
            const SizedBox(width: 10),
            const Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('CricPulse AI', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 17)),
                Text(
                  'Live Cricket · Bedrock AI',
                  style: TextStyle(fontSize: 10, color: Color(0xFF00F5A0)),
                ),
              ],
            ),
          ],
        ),
        actions: [
          DropdownButtonHideUnderline(
            child: DropdownButton<String>(
              value: widget.language,
              items: const [
                DropdownMenuItem(value: 'en', child: Text('EN')),
                DropdownMenuItem(value: 'hi', child: Text('हिं')),
                DropdownMenuItem(value: 'bn', child: Text('বাং')),
              ],
              onChanged: (v) {
                if (v != null) widget.onLanguageChanged(v);
              },
            ),
          ),
          IconButton(
            onPressed: () => _loadDashboard(forceRefresh: true),
            icon: const Icon(Icons.sync, size: 20),
            tooltip: 'Sync Live Feed',
          ),
          IconButton(
            onPressed: widget.onCycleTheme,
            icon: const Icon(Icons.brightness_6_outlined, size: 20),
            tooltip: 'Switch Theme',
          ),
        ],
      ),
      body: _buildActiveTab(),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) {
          setState(() => _tabIndex = idx);
          if (idx == 2) _ensurePlayersLoaded();
          if (idx == 4) _ensureTeamsLoaded();
        },
        destinations: const [
          NavigationDestination(icon: Icon(Icons.sports_cricket), label: 'Matches'),
          NavigationDestination(icon: Icon(Icons.emoji_events_outlined), label: 'Tournaments'),
          NavigationDestination(icon: Icon(Icons.groups_outlined), label: 'Players'),
          NavigationDestination(icon: Icon(Icons.auto_awesome_outlined), label: 'AI Coach'),
          NavigationDestination(icon: Icon(Icons.grid_view_rounded), label: 'More'),
        ],
      ),
    );
  }

  Widget _buildActiveTab() {
    if (_loading) {
      return const Center(child: CircularProgressIndicator());
    }
    if (_error != null || _homeData == null) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(Icons.cloud_off, size: 44, color: Colors.redAccent),
              const SizedBox(height: 12),
              Text('Telemetry connection error: $_error', textAlign: TextAlign.center),
              const SizedBox(height: 12),
              FilledButton(onPressed: _loadDashboard, child: const Text('Retry')),
            ],
          ),
        ),
      );
    }

    if (_tabIndex == 0) return _buildMatchesTab();
    if (_tabIndex == 1) return _buildTournamentsTab();
    if (_tabIndex == 2) return _buildPlayersTab();
    if (_tabIndex == 3) return _buildAiTab();
    return _buildMoreHubTab();
  }

  Widget _buildMatchesTab() {
    final live = (_homeData!['live_matches'] as List? ?? []);
    final upcoming = (_homeData!['upcoming_matches'] as List? ?? []);
    final completed = (_homeData!['completed_matches'] as List? ?? []);
    final all = [...live, ...completed, ...upcoming];
    final isDemo = (_homeData!['provider_mode']?['is_demo'] == true);
    final hero = live.isNotEmpty ? live.first : (all.isNotEmpty ? all.first : null);

    final filtered = _feedFilter == 'LIVE'
        ? live
        : _feedFilter == 'COMPLETED'
            ? completed
            : _feedFilter == 'UPCOMING'
                ? upcoming
                : all;

    return RefreshIndicator(
      onRefresh: () => _loadDashboard(forceRefresh: true),
      child: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          if (isDemo)
            Container(
              padding: const EdgeInsets.all(10),
              margin: const EdgeInsets.only(bottom: 12),
              decoration: BoxDecoration(
                color: Colors.amber.withValues(alpha: 0.14),
                borderRadius: BorderRadius.circular(12),
              ),
              child: const Text(
                'DEMO MODE ACTIVE — Sample fixtures.',
                style: TextStyle(fontSize: 11, fontWeight: FontWeight.w700, color: Colors.amber),
              ),
            ),
          if (hero != null) _buildStadiumHeroCard(hero as Map<String, dynamic>),
          const SizedBox(height: 14),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            child: Row(
              children: [
                for (final entry in [
                  ['ALL', 'All (${all.length})'],
                  ['LIVE', 'Live (${live.length})'],
                  ['COMPLETED', 'Results (${completed.length})'],
                  ['UPCOMING', 'Upcoming (${upcoming.length})'],
                ])
                  Padding(
                    padding: const EdgeInsets.only(right: 8),
                    child: ChoiceChip(
                      label: Text(entry[1], style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 12)),
                      selected: _feedFilter == entry[0],
                      onSelected: (_) => setState(() => _feedFilter = entry[0]),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 10),
          const Text(
            'Tap any match below to open Scorecard, Commentary & Win Probability',
            style: TextStyle(fontSize: 11, color: Colors.grey),
          ),
          const SizedBox(height: 8),
          ...filtered.map((m) => _buildMatchCard(m as Map<String, dynamic>)),
        ],
      ),
    );
  }

  Widget _buildTournamentsTab() {
    final tournaments = (_homeData!['tournaments'] as List? ?? []);
    return ListView.builder(
      padding: const EdgeInsets.all(14),
      itemCount: tournaments.length,
      itemBuilder: (ctx, i) {
        final tr = tournaments[i] as Map<String, dynamic>;
        return Card(
          margin: const EdgeInsets.only(bottom: 12),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          child: ListTile(
            onTap: () => _openTournamentDetail(tr['id'].toString(), tr['name'].toString()),
            leading: const CircleAvatar(
              backgroundColor: Color(0x2200D9F5),
              child: Icon(Icons.emoji_events, color: Color(0xFF00D9F5)),
            ),
            title: Text(tr['name']?.toString() ?? '', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
            subtitle: Text('${tr['category']} · ${tr['format']} · Season ${tr['season']}'),
            trailing: const Icon(Icons.chevron_right, color: Color(0xFF00F5A0)),
          ),
        );
      },
    );
  }

  Widget _buildPlayersTab() {
    final allPlayers = _playersCache ?? (_homeData!['popular_players'] as List? ?? []);
    final filtered = allPlayers.where((p) {
      if (_playerSearch.trim().isEmpty) return true;
      final q = _playerSearch.toLowerCase();
      return (p['full_name']?.toString().toLowerCase().contains(q) ?? false) ||
          (p['country']?.toString().toLowerCase().contains(q) ?? false) ||
          (p['playing_role']?.toString().toLowerCase().contains(q) ?? false);
    }).toList();

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(14, 10, 14, 6),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  onChanged: (v) => setState(() => _playerSearch = v),
                  decoration: const InputDecoration(
                    hintText: 'Search player or country...',
                    prefixIcon: Icon(Icons.search, size: 18),
                    isDense: true,
                    border: OutlineInputBorder(),
                  ),
                ),
              ),
              const SizedBox(width: 8),
              FilledButton.icon(
                onPressed: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(builder: (_) => PlayerCompareScreen(players: allPlayers)),
                  );
                },
                icon: const Icon(Icons.compare_arrows, size: 18),
                label: const Text('Compare'),
              ),
            ],
          ),
        ),
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.all(14),
            itemCount: filtered.length,
            itemBuilder: (ctx, i) {
              final p = filtered[i] as Map<String, dynamic>;
              return Card(
                margin: const EdgeInsets.only(bottom: 10),
                shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                child: ListTile(
                  onTap: () {
                    Navigator.of(context).push(
                      MaterialPageRoute(builder: (_) => PlayerProfileScreen(player: p)),
                    );
                  },
                  leading: CircleAvatar(
                    backgroundColor: const Color(0x2200F5A0),
                    child: Text('#${p['jersey_number'] ?? "XI"}', style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w900)),
                  ),
                  title: Text(p['full_name']?.toString() ?? '', style: const TextStyle(fontWeight: FontWeight.bold)),
                  subtitle: Text('${p['country']} · ${p['playing_role']}'),
                  trailing: const Icon(Icons.chevron_right),
                ),
              );
            },
          ),
        ),
      ],
    );
  }

  Widget _buildAiTab() {
    return Column(
      children: [
        Expanded(
          child: _chatMessages.isEmpty
              ? ListView(
                  padding: const EdgeInsets.all(16),
                  children: [
                    const Text(
                      'Ask CricPulse AI Assistant (AWS Bedrock)',
                      style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15),
                    ),
                    const SizedBox(height: 12),
                    ...[
                      'Can the chasing team win this match and what is the RRR?',
                      'Compare Virat Kohli and Rohit Sharma.',
                      'Explain DLS in simple language.',
                      'Who is leading the tournament points table?',
                    ].map(
                      (q) => Padding(
                        padding: const EdgeInsets.only(bottom: 8),
                        child: OutlinedButton(
                          onPressed: () => _askAi(q),
                          child: Align(alignment: Alignment.centerLeft, child: Text(q)),
                        ),
                      ),
                    ),
                  ],
                )
              : ListView.builder(
                  padding: const EdgeInsets.all(14),
                  itemCount: _chatMessages.length,
                  itemBuilder: (ctx, idx) {
                    final msg = _chatMessages[idx];
                    final isUser = msg['role'] == 'user';
                    return Container(
                      margin: EdgeInsets.only(bottom: 10, left: isUser ? 36 : 0, right: isUser ? 0 : 20),
                      padding: const EdgeInsets.all(13),
                      decoration: BoxDecoration(
                        gradient: isUser ? const LinearGradient(colors: [Color(0x3300D9F5), Color(0x3300F5A0)]) : null,
                        color: isUser ? null : const Color(0xFF0D1930),
                        borderRadius: BorderRadius.circular(16),
                        border: Border.all(color: Colors.white12),
                      ),
                      child: Text(msg['text'] ?? '', style: const TextStyle(fontSize: 13)),
                    );
                  },
                ),
        ),
        if (_askingAi) const LinearProgressIndicator(),
        Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _aiController,
                  decoration: const InputDecoration(
                    hintText: 'Ask Bedrock AI about matches, stats, DLS...',
                    border: OutlineInputBorder(),
                    isDense: true,
                  ),
                ),
              ),
              const SizedBox(width: 8),
              FilledButton(
                onPressed: () => _askAi(_aiController.text),
                child: const Text('Ask'),
              ),
            ],
          ),
        ),
      ],
    );
  }

  Widget _buildMoreHubTab() {
    final teams = _teamsCache ?? (_homeData!['teams'] as List? ?? []);
    final news = (_homeData!['news'] as List? ?? []);
    return ListView(
      padding: const EdgeInsets.all(14),
      children: [
        const Text('Explore CricPulse Tools', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 16)),
        const SizedBox(height: 10),
        GridView.count(
          shrinkWrap: true,
          physics: const NeverScrollableScrollPhysics(),
          crossAxisCount: 2,
          mainAxisSpacing: 10,
          crossAxisSpacing: 10,
          childAspectRatio: 2.1,
          children: [
            _hubTile(Icons.shield_outlined, 'Teams (${teams.length})', const Color(0xFF00D9F5), () {
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => TeamsDirectoryScreen(initialTeams: teams, onOpenMatch: _openMatchDetail)),
              );
            }),
            _hubTile(Icons.compare_arrows, 'Player Compare', const Color(0xFF00F5A0), () {
              final pList = _playersCache ?? (_homeData!['popular_players'] as List? ?? []);
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => PlayerCompareScreen(players: pList)),
              );
            }),
            _hubTile(Icons.calculate_outlined, 'DLS Calculator', Colors.amber, () {
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const DlsCalculatorScreen()),
              );
            }),
            _hubTile(Icons.notifications_active_outlined, 'Match Alerts', Colors.pinkAccent, () {
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const NotificationsScreen()),
              );
            }),
          ],
        ),
        const SizedBox(height: 18),
        const Text('Cricket News & Analysis', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 16)),
        const SizedBox(height: 10),
        ...news.map((item) {
          final m = item as Map<String, dynamic>;
          final title = m['title_${widget.language}'] ?? m['title_en'] ?? '';
          final summary = m['summary_${widget.language}'] ?? m['summary_en'] ?? '';
          return Card(
            margin: const EdgeInsets.only(bottom: 10),
            shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(m['category']?.toString().toUpperCase() ?? '', style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w900, color: Color(0xFF00F5A0))),
                  const SizedBox(height: 6),
                  Text(title.toString(), style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                  const SizedBox(height: 4),
                  Text(summary.toString(), style: const TextStyle(fontSize: 12)),
                ],
              ),
            ),
          );
        }),
      ],
    );
  }

  Widget _hubTile(IconData icon, String title, Color color, VoidCallback onTap) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(16),
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: color.withValues(alpha: 0.12),
          borderRadius: BorderRadius.circular(16),
          border: Border.all(color: color.withValues(alpha: 0.4)),
        ),
        child: Row(
          children: [
            Icon(icon, color: color, size: 24),
            const SizedBox(width: 10),
            Expanded(child: Text(title, style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 13))),
          ],
        ),
      ),
    );
  }

  Widget _buildStadiumHeroCard(Map<String, dynamic> match) {
    final home = (match['home_team'] as Map<String, dynamic>? ?? {});
    final away = (match['away_team'] as Map<String, dynamic>? ?? {});
    final isLive = match['status'] == 'LIVE';
    final homeProb = (match['home_win_prob'] as num?)?.toDouble() ?? 50.0;

    return InkWell(
      onTap: () => _openMatchDetail(match),
      borderRadius: BorderRadius.circular(22),
      child: Container(
        padding: const EdgeInsets.all(18),
        decoration: BoxDecoration(
          gradient: const LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [Color(0xFF0D1F3C), Color(0xFF061022)],
          ),
          borderRadius: BorderRadius.circular(22),
          border: Border.all(color: const Color(0x5500D9F5)),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  match['tournament']?['short_name']?.toString() ?? 'FEATURED MATCH',
                  style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w800, color: Color(0xFF00D9F5)),
                ),
                Container(
                  padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
                  decoration: BoxDecoration(
                    color: isLive ? const Color(0x33FF3366) : const Color(0x2200F5A0),
                    borderRadius: BorderRadius.circular(99),
                  ),
                  child: Text(
                    isLive ? '● LIVE' : (match['status']?.toString() ?? ''),
                    style: TextStyle(
                      fontSize: 10,
                      fontWeight: FontWeight.w900,
                      color: isLive ? const Color(0xFFFF3366) : const Color(0xFF00F5A0),
                    ),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(home['name']?.toString() ?? 'Home', style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Colors.white70)),
                      const SizedBox(height: 4),
                      Text(home['score']?.toString() ?? '-', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 21, color: Colors.white, fontFamily: 'monospace')),
                    ],
                  ),
                ),
                const Padding(
                  padding: EdgeInsets.symmetric(horizontal: 8),
                  child: Text('VS', style: TextStyle(fontWeight: FontWeight.w900, color: Color(0xFF00F5A0))),
                ),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.end,
                    children: [
                      Text(away['name']?.toString() ?? 'Away', textAlign: TextAlign.right, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 13, color: Colors.white70)),
                      const SizedBox(height: 4),
                      Text(away['score']?.toString() ?? '-', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 21, color: Colors.white, fontFamily: 'monospace')),
                    ],
                  ),
                ),
              ],
            ),
            const SizedBox(height: 14),
            ClipRRect(
              borderRadius: BorderRadius.circular(8),
              child: LinearProgressIndicator(
                value: (homeProb / 100.0).clamp(0.05, 0.95),
                minHeight: 7,
                backgroundColor: const Color(0xFF00F5A0),
                valueColor: const AlwaysStoppedAnimation<Color>(Color(0xFF00D9F5)),
              ),
            ),
            const SizedBox(height: 10),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(
                  child: Text(
                    match['status_text']?.toString() ?? '',
                    style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: Color(0xFF00F5A0)),
                  ),
                ),
                const Icon(Icons.arrow_forward_ios, size: 14, color: Color(0xFF00D9F5)),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildMatchCard(Map<String, dynamic> match) {
    final home = (match['home_team'] as Map<String, dynamic>? ?? {});
    final away = (match['away_team'] as Map<String, dynamic>? ?? {});
    final isLive = match['status'] == 'LIVE';

    return Card(
      margin: const EdgeInsets.only(bottom: 11),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: BorderSide(color: Colors.white.withValues(alpha: 0.08)),
      ),
      child: InkWell(
        onTap: () => _openMatchDetail(match),
        borderRadius: BorderRadius.circular(18),
        child: Padding(
          padding: const EdgeInsets.all(15),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Text(
                      '${match['tournament']?['short_name'] ?? match['format']} · ${match['venue'] ?? ''}',
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 11, color: Color(0xFF00D9F5), fontWeight: FontWeight.w700),
                    ),
                  ),
                  Text(
                    isLive ? '● LIVE' : (match['status']?.toString() ?? ''),
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w900,
                      color: isLive ? const Color(0xFFFF3366) : Colors.grey,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 12),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(child: Text(home['name']?.toString() ?? 'Home', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 14))),
                  Text(
                    '${home['score']}${home['overs'] != null && home['overs'] != '-' ? " (${home['overs']})" : ""}',
                    style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.w800, fontSize: 14),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(child: Text(away['name']?.toString() ?? 'Away', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 14))),
                  Text(
                    '${away['score']}${away['overs'] != null && away['overs'] != '-' ? " (${away['overs']})" : ""}',
                    style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.w800, fontSize: 14),
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(
                    child: Text(
                      match['status_text']?.toString() ?? '',
                      style: const TextStyle(fontSize: 12, color: Color(0xFF00F5A0), fontWeight: FontWeight.w600),
                    ),
                  ),
                  const Text('Scorecard →', style: TextStyle(fontSize: 11, fontWeight: FontWeight.bold, color: Color(0xFF00D9F5))),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

// ============================================================================
// FULL 6-TAB LIVE MATCH CENTRE SCREEN (Overview, Scorecard, Commentary, Analytics, Playing XI, Info)
// ============================================================================

class MatchDetailScreen extends StatefulWidget {
  final String matchId;
  final Map<String, dynamic> initialMatchCard;
  final String language;
  final Map<String, dynamic>? injectedBundle;

  const MatchDetailScreen({
    super.key,
    required this.matchId,
    required this.initialMatchCard,
    required this.language,
    this.injectedBundle,
  });

  @override
  State<MatchDetailScreen> createState() => _MatchDetailScreenState();
}

class _MatchDetailScreenState extends State<MatchDetailScreen> {
  Map<String, dynamic>? _bundle;
  bool _loading = true;
  String? _aiReply;
  bool _askingBedrock = false;

  @override
  void initState() {
    super.initState();
    if (widget.injectedBundle != null) {
      _bundle = widget.injectedBundle;
      _loading = false;
    } else {
      _fetchBundle();
    }
  }

  Future<void> _fetchBundle() async {
    setState(() => _loading = true);
    try {
      final res = await apiGet('/api/v1/matches/${widget.matchId}/bundle?lang=${widget.language}');
      if (mounted) {
        setState(() {
          _bundle = res;
          _loading = false;
        });
      }
    } catch (_) {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _askBedrockForMatch() async {
    if (_askingBedrock) return;
    setState(() => _askingBedrock = true);
    try {
      final res = await apiPost('/api/v1/ai/match-analysis', {
        'match_id': widget.matchId,
        'language': widget.language,
      });
      if (mounted) setState(() => _aiReply = res['reply']?.toString());
    } catch (e) {
      if (mounted) setState(() => _aiReply = 'Bedrock AI unavailable: $e');
    } finally {
      if (mounted) setState(() => _askingBedrock = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final overview = (_bundle?['overview'] as Map<String, dynamic>?) ?? widget.initialMatchCard;
    final home = (overview['home_team'] as Map<String, dynamic>? ?? {});
    final away = (overview['away_team'] as Map<String, dynamic>? ?? {});

    return DefaultTabController(
      length: 6,
      child: Scaffold(
        appBar: AppBar(
          title: Text('${home['code'] ?? 'HOME'} vs ${away['code'] ?? 'AWAY'}', style: const TextStyle(fontWeight: FontWeight.w900)),
          actions: [
            IconButton(
              onPressed: _fetchBundle,
              icon: const Icon(Icons.refresh),
              tooltip: 'Refresh Live Match',
            ),
          ],
          bottom: const TabBar(
            isScrollable: true,
            tabs: [
              Tab(text: 'Overview'),
              Tab(text: 'Scorecard'),
              Tab(text: 'Commentary'),
              Tab(text: 'Analytics'),
              Tab(text: 'Playing XI'),
              Tab(text: 'Info'),
            ],
          ),
        ),
        body: _loading
            ? const Center(child: CircularProgressIndicator())
            : TabBarView(
                children: [
                  _buildOverviewTab(overview),
                  _buildScorecardTab(),
                  _buildCommentaryTab(),
                  _buildAnalyticsTab(),
                  _buildPlayingXiTab(overview),
                  _buildInfoTab(overview),
                ],
              ),
      ),
    );
  }

  Widget _buildOverviewTab(Map<String, dynamic> overview) {
    final home = (overview['home_team'] as Map<String, dynamic>? ?? {});
    final away = (overview['away_team'] as Map<String, dynamic>? ?? {});
    final batters = (overview['batters_at_crease'] as List? ?? []);
    final bowler = overview['current_bowler'] as Map<String, dynamic>?;
    final wp = (_bundle?['analytics']?['win_probability'] as Map<String, dynamic>?);

    return ListView(
      padding: const EdgeInsets.all(14),
      children: [
        Card(
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${home['name']}: ${home['score']} (${home['overs']} ov)', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
                const SizedBox(height: 6),
                Text('${away['name']}: ${away['score']} (${away['overs']} ov)', style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15)),
                const SizedBox(height: 10),
                Text(overview['status_text']?.toString() ?? '', style: const TextStyle(color: Color(0xFF00F5A0), fontWeight: FontWeight.bold)),
                const SizedBox(height: 8),
                Text('CRR: ${overview['crr']}${overview['rrr'] != null ? " · RRR: ${overview['rrr']}" : ""}', style: const TextStyle(fontFamily: 'monospace', fontSize: 12)),
              ],
            ),
          ),
        ),
        const SizedBox(height: 10),
        if (batters.isNotEmpty)
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text('Batters at Crease', style: TextStyle(fontWeight: FontWeight.w800, color: Color(0xFF00D9F5))),
                  const SizedBox(height: 8),
                  ...batters.map((b) => Padding(
                        padding: const EdgeInsets.symmetric(vertical: 4),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text('${b['name']}${b['on_strike'] == true ? '*' : ''}', style: const TextStyle(fontWeight: FontWeight.bold)),
                            Text('${b['runs']} (${b['balls']}) · SR ${b['strike_rate']}', style: const TextStyle(fontFamily: 'monospace', fontSize: 12)),
                          ],
                        ),
                      )),
                  if (bowler != null) ...[
                    const Divider(),
                    Text('Bowler: ${bowler['name']} (${bowler['overs']}-${bowler['maidens']}-${bowler['runs_conceded']}-${bowler['wickets']})', style: const TextStyle(fontSize: 12)),
                  ],
                ],
              ),
            ),
          ),
        if (wp != null) ...[
          const SizedBox(height: 10),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(14),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('Win Probability (${home['code']} ${wp['home_win_prob']}% vs ${away['code']} ${wp['away_win_prob']}%)', style: const TextStyle(fontWeight: FontWeight.w800, color: Color(0xFF00D9F5))),
                  const SizedBox(height: 8),
                  LinearProgressIndicator(
                    value: ((wp['home_win_prob'] as num?)?.toDouble() ?? 50.0) / 100.0,
                    minHeight: 8,
                    backgroundColor: const Color(0xFF00F5A0),
                    valueColor: const AlwaysStoppedAnimation<Color>(Color(0xFF00D9F5)),
                  ),
                  const SizedBox(height: 6),
                  Text('Momentum: ${wp['momentum_label']}', style: const TextStyle(fontSize: 12)),
                ],
              ),
            ),
          ),
        ],
        const SizedBox(height: 12),
        FilledButton.icon(
          onPressed: _askingBedrock ? null : _askBedrockForMatch,
          icon: const Icon(Icons.auto_awesome),
          label: Text(_askingBedrock ? 'Analyzing with AWS Bedrock...' : 'Ask AWS Bedrock AI About This Match'),
        ),
        if (_aiReply != null)
          Card(
            margin: const EdgeInsets.only(top: 10),
            child: Padding(padding: const EdgeInsets.all(14), child: Text(_aiReply!, style: const TextStyle(fontSize: 13))),
          ),
      ],
    );
  }

  Widget _buildScorecardTab() {
    final innings = (_bundle?['scorecard']?['innings'] as List? ?? []);
    if (innings.isEmpty) {
      return const Center(child: Text('Detailed scorecard will appear once play begins.'));
    }
    return ListView.builder(
      padding: const EdgeInsets.all(14),
      itemCount: innings.length,
      itemBuilder: (ctx, i) {
        final inn = innings[i] as Map<String, dynamic>;
        final batting = (inn['batting'] as List? ?? []);
        final bowling = (inn['bowling'] as List? ?? []);
        return Card(
          margin: const EdgeInsets.only(bottom: 14),
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${inn['team_name']} · ${inn['runs']}/${inn['wickets']} (${inn['overs']} ov)', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 15, color: Color(0xFF00D9F5))),
                const Divider(),
                ...batting.map((b) => Padding(
                      padding: const EdgeInsets.symmetric(vertical: 4),
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Expanded(child: Text('${b['name']} (${b['dismissal']})', style: const TextStyle(fontSize: 12))),
                          Text('${b['runs']}(${b['balls']})', style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.bold, fontSize: 12)),
                        ],
                      ),
                    )),
                if (bowling.isNotEmpty) ...[
                  const Divider(),
                  const Text('Bowling', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 12, color: Color(0xFF00F5A0))),
                  ...bowling.map((bw) => Padding(
                        padding: const EdgeInsets.symmetric(vertical: 3),
                        child: Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(child: Text(bw['name']?.toString() ?? '', style: const TextStyle(fontSize: 12))),
                            Text('${bw['overs']}-${bw['maidens']}-${bw['runs_conceded']}-${bw['wickets']} (${bw['economy']})', style: const TextStyle(fontFamily: 'monospace', fontSize: 12)),
                          ],
                        ),
                      )),
                ],
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildCommentaryTab() {
    final comms = (_bundle?['commentary'] as List? ?? []);
    if (comms.isEmpty) {
      return const Center(
        child: Padding(
          padding: EdgeInsets.all(24),
          child: Text('Commentary updates automatically as innings telemetry arrives.', textAlign: TextAlign.center),
        ),
      );
    }
    return ListView.builder(
      padding: const EdgeInsets.all(14),
      itemCount: comms.length,
      itemBuilder: (ctx, i) {
        final b = comms[i] as Map<String, dynamic>;
        return Card(
          margin: const EdgeInsets.only(bottom: 10),
          child: ListTile(
            leading: CircleAvatar(
              backgroundColor: b['is_wicket'] == true ? Colors.redAccent : const Color(0xFF00D9F5),
              child: Text(b['is_wicket'] == true ? 'W' : '${b['runs_total']}', style: const TextStyle(fontWeight: FontWeight.w900, color: Colors.black)),
            ),
            title: Text('${b['overs_label']} · ${b['bowler']} to ${b['batter']}', style: const TextStyle(fontSize: 12, fontWeight: FontWeight.bold)),
            subtitle: Text(b['text']?.toString() ?? '', style: const TextStyle(fontSize: 12)),
          ),
        );
      },
    );
  }

  Widget _buildAnalyticsTab() {
    final an = (_bundle?['analytics'] as Map<String, dynamic>? ?? {});
    final proj = (an['projected_score'] as Map<String, dynamic>? ?? {});
    final wp = (an['win_probability'] as Map<String, dynamic>? ?? {});
    final factors = (wp['factors'] as List? ?? []);
    return ListView(
      padding: const EdgeInsets.all(14),
      children: [
        Card(
          child: ListTile(
            title: const Text('Projected Score Range', style: TextStyle(fontWeight: FontWeight.bold)),
            subtitle: Text('${proj['low'] ?? 0} – ${proj['high'] ?? 0} (Mid: ${proj['mid'] ?? 0})', style: const TextStyle(fontFamily: 'monospace', fontSize: 16, color: Color(0xFF00D9F5))),
          ),
        ),
        const SizedBox(height: 10),
        ...factors.map((f) => Card(
              child: ListTile(
                title: Text(f['factor']?.toString() ?? '', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
                subtitle: Text(f['detail']?.toString() ?? '', style: const TextStyle(fontSize: 12)),
              ),
            )),
      ],
    );
  }

  Widget _buildPlayingXiTab(Map<String, dynamic> overview) {
    final xi = (overview['playing_xi'] as Map<String, dynamic>? ?? {});
    if (xi.isEmpty) {
      return const Center(child: Text('Playing XI will appear after toss / scorecard sync.'));
    }
    return ListView(
      padding: const EdgeInsets.all(14),
      children: xi.entries.map((entry) {
        final players = (entry.value as List? ?? []);
        return Card(
          margin: const EdgeInsets.only(bottom: 12),
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('${entry.key} Squad / XI', style: const TextStyle(fontWeight: FontWeight.w900, color: Color(0xFF00D9F5))),
                const SizedBox(height: 8),
                if (players.isEmpty) const Text('To be announced', style: TextStyle(fontSize: 12)),
                ...players.map((p) => Padding(padding: const EdgeInsets.symmetric(vertical: 2), child: Text('• $p', style: const TextStyle(fontSize: 13)))),
              ],
            ),
          ),
        );
      }).toList(),
    );
  }

  Widget _buildInfoTab(Map<String, dynamic> overview) {
    return ListView(
      padding: const EdgeInsets.all(14),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Format: ${overview['format']}', style: const TextStyle(fontWeight: FontWeight.bold)),
                const SizedBox(height: 6),
                Text('Venue: ${overview['venue']}, ${overview['city']}'),
                const SizedBox(height: 6),
                Text('Toss: ${overview['toss_text']?.toString().isNotEmpty == true ? overview['toss_text'] : "Pending"}'),
                const SizedBox(height: 6),
                Text('Weather: ${overview['weather_summary'] ?? "Clear"}'),
                const SizedBox(height: 6),
                Text('Source: ${overview['provider_source']?.toString().toUpperCase()}'),
              ],
            ),
          ),
        ),
      ],
    );
  }
}

// ============================================================================
// TOURNAMENT STANDINGS & FIXTURES SCREEN
// ============================================================================

class TournamentDetailScreen extends StatefulWidget {
  final String tournamentId;
  final String title;
  final String language;
  final void Function(Map<String, dynamic>) onOpenMatch;

  const TournamentDetailScreen({
    super.key,
    required this.tournamentId,
    required this.title,
    required this.language,
    required this.onOpenMatch,
  });

  @override
  State<TournamentDetailScreen> createState() => _TournamentDetailScreenState();
}

class _TournamentDetailScreenState extends State<TournamentDetailScreen> {
  Map<String, dynamic>? _detail;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    apiGet('/api/v1/tournaments/${widget.tournamentId}')
        .then((d) {
          if (mounted) setState(() => _detail = d);
        })
        .whenComplete(() {
          if (mounted) setState(() => _loading = false);
        });
  }

  @override
  Widget build(BuildContext context) {
    final standings = (_detail?['standings'] as List? ?? []);
    final fixtures = (_detail?['fixtures'] as List? ?? []);

    return Scaffold(
      appBar: AppBar(title: Text(widget.title, overflow: TextOverflow.ellipsis)),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.all(14),
              children: [
                Text(_detail?['qualification_notes']?.toString() ?? '', style: const TextStyle(color: Color(0xFF00F5A0), fontWeight: FontWeight.w600)),
                const SizedBox(height: 14),
                if (standings.isNotEmpty) ...[
                  const Text('Points Table', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 15)),
                  const SizedBox(height: 8),
                  ...standings.map((s) => Card(
                        child: ListTile(
                          leading: CircleAvatar(child: Text('${s['pos']}')),
                          title: Text(s['team_name']?.toString() ?? '', style: const TextStyle(fontWeight: FontWeight.bold)),
                          subtitle: Text('P:${s['p']} W:${s['w']} L:${s['l']} NRR:${s['nrr']}'),
                          trailing: Text('${s['pts']} pts', style: const TextStyle(fontWeight: FontWeight.w900, color: Color(0xFF00D9F5))),
                        ),
                      )),
                ],
                const SizedBox(height: 14),
                const Text('Series Matches', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 15)),
                const SizedBox(height: 8),
                ...fixtures.map((m) => Card(
                      child: ListTile(
                        onTap: () => widget.onOpenMatch(m as Map<String, dynamic>),
                        title: Text('${m['home_team']['code']} vs ${m['away_team']['code']}', style: const TextStyle(fontWeight: FontWeight.bold)),
                        subtitle: Text(m['status_text']?.toString() ?? ''),
                        trailing: const Icon(Icons.chevron_right),
                      ),
                    )),
              ],
            ),
    );
  }
}

// ============================================================================
// PLAYER PROFILE, COMPARISON, TEAMS, DLS & NOTIFICATIONS SCREENS
// ============================================================================

class PlayerProfileScreen extends StatelessWidget {
  final Map<String, dynamic> player;
  const PlayerProfileScreen({super.key, required this.player});

  @override
  Widget build(BuildContext context) {
    final stats = (player['statistics'] as List? ?? []);
    return Scaffold(
      appBar: AppBar(title: Text(player['full_name']?.toString() ?? 'Player')),
      body: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('${player['country']} · ${player['playing_role']}', style: const TextStyle(color: Color(0xFF00D9F5), fontWeight: FontWeight.bold)),
                  const SizedBox(height: 6),
                  Text('Batting: ${player['batting_style']} · Bowling: ${player['bowling_style']}', style: const TextStyle(fontSize: 12)),
                  const SizedBox(height: 8),
                  Text(player['bio']?.toString() ?? '', style: const TextStyle(fontSize: 13)),
                ],
              ),
            ),
          ),
          const SizedBox(height: 12),
          const Text('Format-Wise Career Stats', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 15)),
          const SizedBox(height: 8),
          ...stats.map((s) => Card(
                child: ListTile(
                  title: Text('${s['format']} · ${s['matches']} Matches', style: const TextStyle(fontWeight: FontWeight.bold)),
                  subtitle: Text('Runs: ${s['runs']} · Avg: ${s['batting_average']} · SR: ${s['strike_rate']} · 100s: ${s['hundreds']} · Wkts: ${s['wickets']}'),
                ),
              )),
        ],
      ),
    );
  }
}

class PlayerCompareScreen extends StatefulWidget {
  final List<dynamic> players;
  const PlayerCompareScreen({super.key, required this.players});

  @override
  State<PlayerCompareScreen> createState() => _PlayerCompareScreenState();
}

class _PlayerCompareScreenState extends State<PlayerCompareScreen> {
  String _pA = 'pl-kohli';
  String _pB = 'pl-rohit';
  String _fmt = 'ODI';
  Map<String, dynamic>? _res;

  @override
  void initState() {
    super.initState();
    _compare();
  }

  Future<void> _compare() async {
    try {
      final r = await apiPost('/api/v1/players/compare', {'player_a_id': _pA, 'player_b_id': _pB, 'format': _fmt});
      if (mounted) setState(() => _res = r);
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    final list = widget.players;
    return Scaffold(
      appBar: AppBar(title: const Text('Compare Players')),
      body: ListView(
        padding: const EdgeInsets.all(14),
        children: [
          if (list.length >= 2) ...[
            DropdownButtonFormField<String>(
              initialValue: list.any((p) => p['id'] == _pA) ? _pA : list.first['id'].toString(),
              items: list.map((p) => DropdownMenuItem(value: p['id'].toString(), child: Text(p['full_name'].toString()))).toList(),
              onChanged: (v) {
                if (v != null) {
                  setState(() => _pA = v);
                  _compare();
                }
              },
              decoration: const InputDecoration(labelText: 'Player A'),
            ),
            const SizedBox(height: 10),
            DropdownButtonFormField<String>(
              initialValue: list.any((p) => p['id'] == _pB) ? _pB : list[1]['id'].toString(),
              items: list.map((p) => DropdownMenuItem(value: p['id'].toString(), child: Text(p['full_name'].toString()))).toList(),
              onChanged: (v) {
                if (v != null) {
                  setState(() => _pB = v);
                  _compare();
                }
              },
              decoration: const InputDecoration(labelText: 'Player B'),
            ),
          ],
          const SizedBox(height: 12),
          SegmentedButton<String>(
            segments: const [
              ButtonSegment(value: 'ODI', label: Text('ODI')),
              ButtonSegment(value: 'T20I', label: Text('T20I')),
              ButtonSegment(value: 'TEST', label: Text('TEST')),
            ],
            selected: {_fmt},
            onSelectionChanged: (s) {
              setState(() => _fmt = s.first);
              _compare();
            },
          ),
          const SizedBox(height: 14),
          if (_res != null) ...[
            Card(
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('${_res!['player_a']['full_name']} vs ${_res!['player_b']['full_name']} (${_res!['format']})', style: const TextStyle(fontWeight: FontWeight.w900)),
                    const Divider(),
                    Text('Runs: ${_res!['format_stat_a']?['runs'] ?? 0} vs ${_res!['format_stat_b']?['runs'] ?? 0}'),
                    Text('Average: ${_res!['format_stat_a']?['batting_average'] ?? 0} vs ${_res!['format_stat_b']?['batting_average'] ?? 0}'),
                    Text('Strike Rate: ${_res!['format_stat_a']?['strike_rate'] ?? 0} vs ${_res!['format_stat_b']?['strike_rate'] ?? 0}'),
                    const Divider(),
                    ...((_res!['verdict_points'] as List? ?? []).map((v) => Text('• $v', style: const TextStyle(color: Color(0xFF00F5A0), fontSize: 12)))),
                  ],
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class TeamsDirectoryScreen extends StatelessWidget {
  final List<dynamic> initialTeams;
  final void Function(Map<String, dynamic>) onOpenMatch;
  const TeamsDirectoryScreen({super.key, required this.initialTeams, required this.onOpenMatch});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Teams & Rankings')),
      body: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: initialTeams.length,
        itemBuilder: (ctx, i) {
          final tm = initialTeams[i] as Map<String, dynamic>;
          return Card(
            margin: const EdgeInsets.only(bottom: 10),
            child: ListTile(
              leading: CircleAvatar(child: Text(tm['code']?.toString() ?? '')),
              title: Text(tm['name']?.toString() ?? '', style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('${tm['team_type']}${tm['icc_ranking_t20'] != null ? " · ICC T20 #${tm['icc_ranking_t20']}" : ""}'),
            ),
          );
        },
      ),
    );
  }
}

class DlsCalculatorScreen extends StatefulWidget {
  const DlsCalculatorScreen({super.key});

  @override
  State<DlsCalculatorScreen> createState() => _DlsCalculatorScreenState();
}

class _DlsCalculatorScreenState extends State<DlsCalculatorScreen> {
  final _t1Ctrl = TextEditingController(text: '190');
  final _ovCtrl = TextEditingController(text: '15');
  final _wkCtrl = TextEditingController(text: '2');
  String? _output;

  Future<void> _calc() async {
    try {
      final res = await apiPost('/api/v1/analytics/dls', {
        'team1_score': int.tryParse(_t1Ctrl.text) ?? 190,
        'team1_resources_used_pct': 100.0,
        'team2_overs_available': double.tryParse(_ovCtrl.text) ?? 15.0,
        'team2_wickets_lost': int.tryParse(_wkCtrl.text) ?? 2,
        'max_overs': 20,
      });
      if (mounted) setState(() => _output = res['explanation']?.toString());
    } catch (e) {
      if (mounted) setState(() => _output = 'Error: $e');
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('DLS Rain Target Simulator')),
      body: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            TextField(controller: _t1Ctrl, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Team 1 Total Runs')),
            TextField(controller: _ovCtrl, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Team 2 Overs Available')),
            TextField(controller: _wkCtrl, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Team 2 Wickets Lost')),
            const SizedBox(height: 14),
            FilledButton(onPressed: _calc, child: const Text('Calculate DLS Target')),
            if (_output != null)
              Card(margin: const EdgeInsets.only(top: 14), child: Padding(padding: const EdgeInsets.all(14), child: Text(_output!))),
          ],
        ),
      ),
    );
  }
}

class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  List<dynamic> _items = [];

  @override
  void initState() {
    super.initState();
    apiGet('/api/v1/notifications').then((d) {
      if (mounted) setState(() => _items = d['notifications'] as List? ?? []);
    }).catchError((_) {});
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Match Alerts')),
      body: ListView.builder(
        padding: const EdgeInsets.all(14),
        itemCount: _items.length,
        itemBuilder: (ctx, i) {
          final n = _items[i] as Map<String, dynamic>;
          return Card(
            child: ListTile(
              title: Text(n['title']?.toString() ?? '', style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),
              subtitle: Text(n['body']?.toString() ?? '', style: const TextStyle(fontSize: 12)),
            ),
          );
        },
      ),
    );
  }
}
