import 'dart:convert';
import 'dart:io';
import 'package:flutter/material.dart';

const String kDefaultApiBase = String.fromEnvironment(
  'API_BASE_URL',
  defaultValue: 'http://16.178.217.215:8080',
);

void main() {
  runApp(const CricPulseApp());
}

class CricPulseApp extends StatefulWidget {
  final Map<String, dynamic>? injectedHomeData;
  const CricPulseApp({super.key, this.injectedHomeData});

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
          surface: Color(0xFF0B1426),
        ),
        useMaterial3: true,
      ),
      home: CricPulseShell(
        language: _lang,
        onLanguageChanged: (l) => setState(() => _lang = l),
        onCycleTheme: _cycleTheme,
        injectedHomeData: widget.injectedHomeData,
      ),
    );
  }
}

class CricPulseShell extends StatefulWidget {
  final String language;
  final ValueChanged<String> onLanguageChanged;
  final VoidCallback onCycleTheme;
  final Map<String, dynamic>? injectedHomeData;

  const CricPulseShell({
    super.key,
    required this.language,
    required this.onLanguageChanged,
    required this.onCycleTheme,
    this.injectedHomeData,
  });

  @override
  State<CricPulseShell> createState() => _CricPulseShellState();
}

class _CricPulseShellState extends State<CricPulseShell> {
  int _tabIndex = 0;
  String _feedFilter = 'ALL';
  Map<String, dynamic>? _homeData;
  bool _loading = true;
  String? _error;

  final TextEditingController _aiController = TextEditingController();
  final List<Map<String, String>> _chatMessages = [];
  bool _askingAi = false;

  @override
  void initState() {
    super.initState();
    if (widget.injectedHomeData != null) {
      _homeData = widget.injectedHomeData;
      _loading = false;
    } else {
      _loadDashboard();
    }
  }

  Future<Map<String, dynamic>> _apiGet(String path) async {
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

  Future<Map<String, dynamic>> _apiPost(String path, Map<String, dynamic> payload) async {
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

  Future<void> _loadDashboard({bool forceRefresh = false}) async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await _apiGet('/api/v1/home${forceRefresh ? "?refresh=true" : ""}');
      if (mounted) {
        setState(() {
          _homeData = data;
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

  Future<void> _askAi(String question) async {
    if (question.trim().isEmpty || _askingAi) return;
    final liveList = (_homeData?['live_matches'] as List?) ?? [];
    final firstMatchId = liveList.isNotEmpty ? (liveList.first['id']?.toString()) : null;

    setState(() {
      _askingAi = true;
      _chatMessages.add({'role': 'user', 'text': question.trim()});
      _aiController.clear();
    });
    try {
      final res = await _apiPost('/api/v1/ai/chat', {
        'question': question.trim(),
        'language': widget.language,
        if (firstMatchId != null) 'match_id': firstMatchId,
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
                gradient: const LinearGradient(
                  colors: [Color(0xFF00D9F5), Color(0xFF00F5A0)],
                ),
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
                  'Live Scores · Bedrock Intelligence',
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
          ),
        ],
      ),
      body: _buildActiveTab(),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) => setState(() => _tabIndex = idx),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.local_fire_department_outlined), label: 'Arena'),
          NavigationDestination(icon: Icon(Icons.emoji_events_outlined), label: 'Series'),
          NavigationDestination(icon: Icon(Icons.auto_awesome_outlined), label: 'AI Coach'),
          NavigationDestination(icon: Icon(Icons.newspaper_outlined), label: 'News'),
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

    if (_tabIndex == 0) {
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
                  'DEMO MODE ACTIVE — Sample cricket fixtures.',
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
            const SizedBox(height: 12),
            ...filtered.map((m) => _buildMatchCard(m as Map<String, dynamic>)),
          ],
        ),
      );
    }

    if (_tabIndex == 1) {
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
              leading: const CircleAvatar(
                backgroundColor: Color(0x2200D9F5),
                child: Icon(Icons.emoji_events, color: Color(0xFF00D9F5)),
              ),
              title: Text(tr['name']?.toString() ?? '', style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('${tr['category']} · ${tr['format']} · Season ${tr['season']}'),
            ),
          );
        },
      );
    }

    if (_tabIndex == 2) {
      return Column(
        children: [
          Expanded(
            child: _chatMessages.isEmpty
                ? ListView(
                    padding: const EdgeInsets.all(16),
                    children: [
                      const Text(
                        'Ask CricPulse AI Assistant (Powered by AWS Bedrock)',
                        style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15),
                      ),
                      const SizedBox(height: 12),
                      ...[
                        'Analyze the featured live match & win probability.',
                        'Compare Virat Kohli and Rohit Sharma.',
                        'Explain DLS in simple language.',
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
                        margin: EdgeInsets.only(
                          bottom: 10,
                          left: isUser ? 36 : 0,
                          right: isUser ? 0 : 20,
                        ),
                        padding: const EdgeInsets.all(13),
                        decoration: BoxDecoration(
                          gradient: isUser
                              ? const LinearGradient(colors: [Color(0x3300D9F5), Color(0x3300F5A0)])
                              : null,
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
                      hintText: 'Ask Bedrock AI about live matches, players, DLS...',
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

    final news = (_homeData!['news'] as List? ?? []);
    return ListView.builder(
      padding: const EdgeInsets.all(14),
      itemCount: news.length,
      itemBuilder: (ctx, idx) {
        final item = news[idx] as Map<String, dynamic>;
        final title = item['title_${widget.language}'] ?? item['title_en'] ?? '';
        final summary = item['summary_${widget.language}'] ?? item['summary_en'] ?? '';
        return Card(
          margin: const EdgeInsets.only(bottom: 12),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
          child: Padding(
            padding: const EdgeInsets.all(15),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  item['category']?.toString().toUpperCase() ?? '',
                  style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w900, color: Color(0xFF00F5A0)),
                ),
                const SizedBox(height: 6),
                Text(title.toString(), style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                const SizedBox(height: 6),
                Text(summary.toString(), style: const TextStyle(fontSize: 12)),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildStadiumHeroCard(Map<String, dynamic> match) {
    final home = (match['home_team'] as Map<String, dynamic>? ?? {});
    final away = (match['away_team'] as Map<String, dynamic>? ?? {});
    final isLive = match['status'] == 'LIVE';
    final homeProb = (match['home_win_prob'] as num?)?.toDouble() ?? 50.0;

    return Container(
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
                    Text(home['score']?.toString() ?? '-', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 22, color: Colors.white, fontFamily: 'monospace')),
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
                    Text(away['score']?.toString() ?? '-', style: const TextStyle(fontWeight: FontWeight.w900, fontSize: 22, color: Colors.white, fontFamily: 'monospace')),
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
          Text(
            match['status_text']?.toString() ?? '',
            style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: Color(0xFF00F5A0)),
          ),
        ],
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
            Text(
              match['status_text']?.toString() ?? '',
              style: const TextStyle(fontSize: 12, color: Color(0xFF00F5A0), fontWeight: FontWeight.w600),
            ),
          ],
        ),
      ),
    );
  }
}
