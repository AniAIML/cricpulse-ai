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
        colorSchemeSeed: const Color(0xFF0EA5E9),
        useMaterial3: true,
      ),
      darkTheme: ThemeData(
        brightness: Brightness.dark,
        scaffoldBackgroundColor: const Color(0xFF050B16),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF0EA5E9),
          secondary: Color(0xFF10B981),
          surface: Color(0xFF0B1528),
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
    final client = HttpClient()..connectionTimeout = const Duration(seconds: 8);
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
    final client = HttpClient()..connectionTimeout = const Duration(seconds: 12);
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

  Future<void> _loadDashboard() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await _apiGet('/api/v1/home');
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
    setState(() {
      _askingAi = true;
      _chatMessages.add({'role': 'user', 'text': question.trim()});
      _aiController.clear();
    });
    try {
      final res = await _apiPost('/api/v1/ai/chat', {
        'question': question.trim(),
        'language': widget.language,
        'match_id': 'mat-ind-aus-live',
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
          _chatMessages.add({'role': 'assistant', 'text': 'Unable to reach CricPulse AI backend: $e'});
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
        title: const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('CricPulse AI', style: TextStyle(fontWeight: FontWeight.w900, fontSize: 18)),
            Text(
              'Every Ball. Every Insight. Every Possibility.',
              style: TextStyle(fontSize: 10, color: Color(0xFF38BDF8)),
            ),
          ],
        ),
        actions: [
          DropdownButtonHideUnderline(
            child: DropdownButton<String>(
              value: widget.language,
              items: const [
                DropdownMenuItem(value: 'en', child: Text('EN')),
                DropdownMenuItem(value: 'hi', child: Text('हिन्दी')),
                DropdownMenuItem(value: 'bn', child: Text('বাংলা')),
              ],
              onChanged: (v) {
                if (v != null) widget.onLanguageChanged(v);
              },
            ),
          ),
          IconButton(
            onPressed: widget.onCycleTheme,
            icon: const Icon(Icons.brightness_6_outlined),
            tooltip: 'Switch Dark / Light / System Theme',
          ),
        ],
      ),
      body: _buildActiveTab(),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tabIndex,
        onDestinationSelected: (idx) => setState(() => _tabIndex = idx),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.sports_cricket), label: 'Matches'),
          NavigationDestination(icon: Icon(Icons.emoji_events_outlined), label: 'Standings'),
          NavigationDestination(icon: Icon(Icons.psychology_outlined), label: 'AI Coach'),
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
              const Icon(Icons.cloud_off, size: 42, color: Colors.redAccent),
              const SizedBox(height: 12),
              Text('Backend connection error: $_error', textAlign: TextAlign.center),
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
      final isDemo = (_homeData!['provider_mode']?['is_demo'] == true);

      return RefreshIndicator(
        onRefresh: _loadDashboard,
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
                  border: Border.all(color: Colors.amber.withValues(alpha: 0.5)),
                ),
                child: const Text(
                  'DEMO MODE ACTIVE — Clearly tagged deterministic sample cricket fixtures.',
                  style: TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: Colors.amber),
                ),
              ),
            const Text('Live Matches', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
            const SizedBox(height: 8),
            ...live.map((m) => _buildMatchCard(m as Map<String, dynamic>)),
            const SizedBox(height: 14),
            const Text('Upcoming Fixtures', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
            const SizedBox(height: 8),
            ...upcoming.map((m) => _buildMatchCard(m as Map<String, dynamic>)),
            const SizedBox(height: 14),
            const Text('Completed Results', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16)),
            const SizedBox(height: 8),
            ...completed.map((m) => _buildMatchCard(m as Map<String, dynamic>)),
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
            child: ListTile(
              leading: const Icon(Icons.emoji_events, color: Colors.amber),
              title: Text(tr['name']?.toString() ?? '', style: const TextStyle(fontWeight: FontWeight.bold)),
              subtitle: Text('${tr['category']} · ${tr['format']} · Season ${tr['season']}'),
              trailing: tr['is_demo'] == true
                  ? const Chip(label: Text('DEMO', style: TextStyle(fontSize: 10)))
                  : null,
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
                        'Ask CricPulse AI Assistant (EN / हिन्दी / বাংলা)',
                        style: TextStyle(fontWeight: FontWeight.w800, fontSize: 15),
                      ),
                      const SizedBox(height: 10),
                      ...[
                        'Can India win this match and what is the RRR?',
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
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: isUser
                              ? const Color(0xFF0EA5E9).withValues(alpha: 0.2)
                              : const Color(0xFF101E38),
                          borderRadius: BorderRadius.circular(14),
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
                      hintText: 'Ask about win prob, RRR, Kohli vs Rohit...',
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
          child: Padding(
            padding: const EdgeInsets.all(14),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  item['category']?.toString().toUpperCase() ?? '',
                  style: const TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: Color(0xFF10B981)),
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

  Widget _buildMatchCard(Map<String, dynamic> match) {
    final home = (match['home_team'] as Map<String, dynamic>? ?? {});
    final away = (match['away_team'] as Map<String, dynamic>? ?? {});
    final isDemo = match['is_demo'] == true;
    final isLive = match['status'] == 'LIVE';

    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  '${match['tournament']?['short_name'] ?? match['format']} · ${match['city'] ?? ''}',
                  style: const TextStyle(fontSize: 11, color: Color(0xFF38BDF8), fontWeight: FontWeight.w700),
                ),
                Row(
                  children: [
                    if (isDemo)
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                        margin: const EdgeInsets.only(right: 6),
                        decoration: BoxDecoration(
                          color: Colors.amber.withValues(alpha: 0.2),
                          borderRadius: BorderRadius.circular(8),
                        ),
                        child: const Text('DEMO', style: TextStyle(fontSize: 10, fontWeight: FontWeight.w800, color: Colors.amber)),
                      ),
                    Text(
                      isLive ? '● LIVE' : (match['status']?.toString() ?? ''),
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w800,
                        color: isLive ? const Color(0xFF10B981) : Colors.grey,
                      ),
                    ),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 10),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(home['name']?.toString() ?? 'Home', style: const TextStyle(fontWeight: FontWeight.bold)),
                Text('${home['score']} (${home['overs']} ov)', style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.w800)),
              ],
            ),
            const SizedBox(height: 6),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(away['name']?.toString() ?? 'Away', style: const TextStyle(fontWeight: FontWeight.bold)),
                Text('${away['score']} (${away['overs']} ov)', style: const TextStyle(fontFamily: 'monospace', fontWeight: FontWeight.w800)),
              ],
            ),
            const SizedBox(height: 10),
            Text(
              match['status_text']?.toString() ?? '',
              style: const TextStyle(fontSize: 12, color: Color(0xFF10B981), fontWeight: FontWeight.w600),
            ),
          ],
        ),
      ),
    );
  }
}
