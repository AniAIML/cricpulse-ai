from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from sqlalchemy.orm import Session

from app.analytics.engine import win_prob_engine
from app.core.security import hash_password
from app.models.entities import (
    AuditLog,
    BattingStatistic,
    BowlingStatistic,
    Delivery,
    Innings,
    Match,
    Notification,
    Player,
    PlayerStatistic,
    Prediction,
    ProviderConfiguration,
    Scorecard,
    Subscription,
    Team,
    Tournament,
    User,
    UserPreference,
)

# Editorial CricPulse AI original news stories (zero scraped third-party copy)
EDITORIAL_NEWS_STORE: list[dict] = [
    {
        "id": "news-ipl-powerplay-revolution",
        "slug": "ipl-powerplay-strike-rate-surge-analysis",
        "category": "Match Analysis",
        "title_en": "Powerplay Blueprint: Why High-Intent Openers Are Redefining Modern T20 Par Totals",
        "title_hi": "पावरप्ले क्रांति: आक्रामक ओपनर्स कैसे बदल रहे हैं टी20 का पार स्कोर",
        "title_bn": "পাওয়ারপ্লে বিপ্লব: আগ্রাসী ওপেনাররা কীভাবে টি-টোয়েন্টির গড় স্কোর বদলে দিচ্ছে",
        "summary_en": "CricPulse AI analytics examine how scoring 62+ in the first six overs shifts win probability by +24% on flat Indian surfaces.",
        "summary_hi": "क्रिकपल्स एआई विश्लेषण दिखाता है कि पहले 6 ओवरों में 62+ रन बनाने से जीत की संभावना +24% बढ़ जाती है।",
        "summary_bn": "ক্রিকপালস এআই বিশ্লেষণ দেখাচ্ছে প্রথম ৬ ওভারে ৬২+ রান করলে জয়ের সম্ভাবনা +২৪% বেড়ে যায়।",
        "author": "CricPulse Editorial Desk",
        "source_attribution": "CricPulse AI Original Research & Verified Match Telemetry",
        "published_at": "2026-12-03T08:30:00Z",
        "tags": ["IPL", "T20 Analytics", "Powerplay"],
        "is_trending": True,
    },
    {
        "id": "news-bumrah-death-overs",
        "slug": "jasprit-bumrah-yorker-release-mechanics",
        "category": "Player Spotlight",
        "title_en": "Reverse-Swing & Release Point: How Jasprit Bumrah Controls Death Overs Under Dew",
        "title_hi": "डेथ ओवर्स में जसप्रीत बुमराह का सटीक यॉर्कर नियंत्रण: डेटा विश्लेषण",
        "title_bn": "ডেথ ওভারে জাসপ্রিত বুমরাহর নিখুঁত ইয়র্কার নিয়ন্ত্রণ: ডেটা বিশ্লেষণ",
        "summary_en": "Across high-leverage overs 17–20, Bumrah's sub-6.5 economy stems from late seam deception and wide-yorker angles.",
        "summary_hi": "17 से 20 ओवर के बीच बुमराह की 6.5 से कम इकॉनमी उनकी लेट सीम और सटीक यॉर्कर का परिणाम है।",
        "summary_bn": "১৭-২০ ওভারে বুমরাহর দুর্দান্ত ইকোনমি তার নিখুঁত সিম পজিশন ও ইয়র্কারের ফল।",
        "author": "CricPulse Analytics Team",
        "source_attribution": "CricPulse AI Original Editorial",
        "published_at": "2026-12-03T06:15:00Z",
        "tags": ["India", "Fast Bowling", "Jasprit Bumrah"],
        "is_trending": True,
    },
    {
        "id": "news-wtc-qualification-math",
        "slug": "world-test-championship-points-pct-scenarios",
        "category": "Tournament Update",
        "title_en": "World Test Championship Qualification Matrix: Points Percentage Scenarios Explained",
        "title_hi": "वर्ल्ड टेस्ट चैंपियनशिप फाइनल समीकरण: पॉइंट्स परसेंटेज का पूरा गणित",
        "title_bn": "ওয়ার্ল্ড টেস্ট চ্যাম্পিয়নশিপ ফাইনালের সমীকরণ: পয়েন্ট শতাংশের হিসাব",
        "summary_en": "Breaking down the PCT thresholds above 62.5% required for India, Australia, and South Africa to lock Lord's final berths.",
        "summary_hi": "फाइनल में जगह पक्की करने के लिए भारत, ऑस्ट्रेलिया और दक्षिण अफ्रीका को 62.5%+ PCT की आवश्यकता का विश्लेषण।",
        "summary_bn": "লর্ডস ফাইনালে উঠতে ভারত, অস্ট্রেলিয়া ও দক্ষিণ আফ্রিকার প্রয়োজনীয় পয়েন্ট শতাংশের বিশ্লেষণ।",
        "author": "CricPulse Test Desk",
        "source_attribution": "CricPulse AI Tournament Desk",
        "published_at": "2026-12-02T17:45:00Z",
        "tags": ["WTC", "Test Cricket", "India vs Australia"],
        "is_trending": True,
    },
    {
        "id": "news-ranji-spin-quartet",
        "slug": "ranji-trophy-red-soil-turners-knockout-preview",
        "category": "Match Preview",
        "title_en": "Ranji Trophy Knockout Preview: Red-Soil Turners Put Domestic Spinners Center Stage",
        "title_hi": "रणजी ट्रॉफी नॉकआउट प्रीव्यू: लाल मिट्टी की पिचों पर स्पिनरों की अग्निपरीक्षा",
        "title_bn": "রঞ্জি ট্রফি নকআউট প্রিভিউ: লাল মাটির পিচে স্পিনারদের দাপট",
        "summary_en": "Mumbai, Vidarbha, and Bengal prepare for four-day tactical battles where first-innings leads carry decisive weight.",
        "summary_hi": "मुंबई, विदर्भ और बंगाल के बीच पहली पारी की बढ़त निर्णायक भूमिका निभाएगी।",
        "summary_bn": "মুম্বাই, বিদর্ভ ও বাংলার লড়াইয়ে প্রথম ইনিংসের লিড বড় ভূমিকা রাখবে।",
        "author": "CricPulse Domestic Bureau",
        "source_attribution": "CricPulse AI Domestic Coverage",
        "published_at": "2026-12-02T11:00:00Z",
        "tags": ["Ranji Trophy", "Domestic Cricket", "Mumbai", "Bengal"],
        "is_trending": False,
    },
]


def seed_initial_data(db: Session) -> None:
    if db.query(Team).count() > 0:
        return

    now = datetime.now(timezone.utc)

    # 1. Users (Admin + Demo Fan)
    admin = User(
        id="usr-admin-001",
        email="admin@cricpulse.ai",
        username="cricpulse_admin",
        full_name="CricPulse Chief Architect",
        password_hash=hash_password("Admin@CricPulse2026"),
        role="ADMIN",
    )
    fan = User(
        id="usr-fan-001",
        email="fan@cricpulse.ai",
        username="rohit_fan_india",
        full_name="Aarav Sharma",
        password_hash=hash_password("Fan@CricPulse2026"),
        role="USER",
    )
    db.add_all([admin, fan])
    db.flush()

    db.add_all(
        [
            UserPreference(
                user_id=admin.id,
                preferred_language="en",
                theme="dark",
                favorite_team_ids=json.dumps(["tm-ind", "tm-mi"]),
                favorite_player_ids=json.dumps(["pl-kohli", "pl-bumrah"]),
                favorite_tournament_ids=json.dumps(["trn-ipl", "trn-icc-t20"]),
            ),
            UserPreference(
                user_id=fan.id,
                preferred_language="en",
                theme="dark",
                favorite_team_ids=json.dumps(["tm-ind", "tm-rcb"]),
                favorite_player_ids=json.dumps(["pl-kohli", "pl-rohit"]),
                favorite_tournament_ids=json.dumps(["trn-ipl"]),
            ),
            Subscription(
                user_id=admin.id,
                tier="ELITE",
                ai_daily_limit=500,
                ad_free=True,
                advanced_analytics=True,
            ),
            Subscription(
                user_id=fan.id,
                tier="PRO",
                ai_daily_limit=50,
                ad_free=True,
                advanced_analytics=True,
            ),
        ]
    )

    # 2. Provider Configurations
    db.add_all(
        [
            ProviderConfiguration(
                provider_name="demo",
                display_name="Deterministic Demo Fixture Engine",
                is_enabled=True,
                is_configured=True,
                priority=100,
                daily_quota=999999,
                health_status="ACTIVE_DEMO_MODE",
                last_checked_at=now,
            ),
            ProviderConfiguration(
                provider_name="cricapi",
                display_name="CricAPI (100/day Free Tier)",
                is_enabled=True,
                is_configured=False,
                priority=1,
                daily_quota=100,
                health_status="STANDBY_NO_KEY",
                last_checked_at=now,
            ),
            ProviderConfiguration(
                provider_name="sportmonks",
                display_name="Sportmonks Cricket v2.0",
                is_enabled=False,
                is_configured=False,
                priority=2,
                daily_quota=2000,
                health_status="STANDBY_NO_KEY",
                last_checked_at=now,
            ),
            ProviderConfiguration(
                provider_name="entitysport",
                display_name="EntitySport REST v2",
                is_enabled=False,
                is_configured=False,
                priority=3,
                daily_quota=5000,
                health_status="STANDBY_NO_KEY",
                last_checked_at=now,
            ),
        ]
    )

    # 3. Teams (International, IPL, Domestic)
    teams = [
        Team(
            id="tm-ind",
            code="IND",
            name="India",
            short_name="IND",
            team_type="INTERNATIONAL",
            country="India",
            primary_color="#0EA5E9",
            secondary_color="#F97316",
            home_ground="Wankhede Stadium, Mumbai",
            captain_name="Rohit Sharma / Suryakumar Yadav",
            coach_name="Gautam Gambhir",
            icc_ranking_t20=1,
            icc_ranking_odi=1,
            icc_ranking_test=2,
            titles_won=6,
            recent_results_json=json.dumps(["W", "W", "W", "L", "W"]),
            historical_summary_json=json.dumps({"win_pct_t20": 68.4, "win_pct_odi": 64.1, "icc_trophies": 6}),
        ),
        Team(
            id="tm-aus",
            code="AUS",
            name="Australia",
            short_name="AUS",
            team_type="INTERNATIONAL",
            country="Australia",
            primary_color="#EAB308",
            secondary_color="#15803D",
            home_ground="Melbourne Cricket Ground",
            captain_name="Pat Cummins / Mitchell Marsh",
            coach_name="Andrew McDonald",
            icc_ranking_t20=2,
            icc_ranking_odi=2,
            icc_ranking_test=1,
            titles_won=10,
            recent_results_json=json.dumps(["W", "L", "W", "W", "L"]),
            historical_summary_json=json.dumps({"win_pct_t20": 61.2, "win_pct_odi": 65.8, "icc_trophies": 10}),
        ),
        Team(
            id="tm-eng",
            code="ENG",
            name="England",
            short_name="ENG",
            team_type="INTERNATIONAL",
            country="England",
            primary_color="#2563EB",
            secondary_color="#EF4444",
            home_ground="Lord's, London",
            captain_name="Jos Buttler / Ben Stokes",
            coach_name="Brendon McCullum",
            icc_ranking_t20=3,
            icc_ranking_odi=5,
            icc_ranking_test=4,
            titles_won=3,
            recent_results_json=json.dumps(["L", "W", "W", "L", "W"]),
            historical_summary_json=json.dumps({"win_pct_t20": 58.7, "win_pct_odi": 55.4, "icc_trophies": 3}),
        ),
        Team(
            id="tm-sa",
            code="SA",
            name="South Africa",
            short_name="SA",
            team_type="INTERNATIONAL",
            country="South Africa",
            primary_color="#10B981",
            secondary_color="#FACC15",
            home_ground="Wanderers Stadium, Johannesburg",
            captain_name="Aiden Markram / Temba Bavuma",
            coach_name="Shukri Conrad",
            icc_ranking_t20=5,
            icc_ranking_odi=3,
            icc_ranking_test=3,
            titles_won=1,
            recent_results_json=json.dumps(["W", "W", "L", "W", "W"]),
            historical_summary_json=json.dumps({"win_pct_t20": 59.1, "win_pct_odi": 60.2, "icc_trophies": 1}),
        ),
        Team(
            id="tm-mi",
            code="MI",
            name="Mumbai Indians",
            short_name="MI",
            team_type="IPL",
            country="India",
            primary_color="#0284C7",
            secondary_color="#F59E0B",
            home_ground="Wankhede Stadium, Mumbai",
            captain_name="Hardik Pandya",
            coach_name="Mahela Jayawardene",
            titles_won=5,
            recent_results_json=json.dumps(["W", "W", "L", "W", "W"]),
            historical_summary_json=json.dumps({"ipl_titles": 5, "playoffs": 10}),
        ),
        Team(
            id="tm-csk",
            code="CSK",
            name="Chennai Super Kings",
            short_name="CSK",
            team_type="IPL",
            country="India",
            primary_color="#FACC15",
            secondary_color="#1D4ED8",
            home_ground="M. A. Chidambaram Stadium, Chennai",
            captain_name="Ruturaj Gaikwad",
            coach_name="Stephen Fleming",
            titles_won=5,
            recent_results_json=json.dumps(["W", "L", "W", "W", "L"]),
            historical_summary_json=json.dumps({"ipl_titles": 5, "playoffs": 12}),
        ),
        Team(
            id="tm-rcb",
            code="RCB",
            name="Royal Challengers Bengaluru",
            short_name="RCB",
            team_type="IPL",
            country="India",
            primary_color="#DC2626",
            secondary_color="#CA8A04",
            home_ground="M. Chinnaswamy Stadium, Bengaluru",
            captain_name="Rajat Patidar",
            coach_name="Andy Flower",
            titles_won=1,
            recent_results_json=json.dumps(["W", "W", "W", "L", "W"]),
            historical_summary_json=json.dumps({"ipl_titles": 1, "playoffs": 9}),
        ),
        Team(
            id="tm-kkr",
            code="KKR",
            name="Kolkata Knight Riders",
            short_name="KKR",
            team_type="IPL",
            country="India",
            primary_color="#7C3AED",
            secondary_color="#EAB308",
            home_ground="Eden Gardens, Kolkata",
            captain_name="Ajinkya Rahane",
            coach_name="Chandrakant Pandit",
            titles_won=3,
            recent_results_json=json.dumps(["W", "L", "W", "W", "W"]),
            historical_summary_json=json.dumps({"ipl_titles": 3, "playoffs": 8}),
        ),
        Team(
            id="tm-mum-dom",
            code="MUM",
            name="Mumbai Ranji XI",
            short_name="MUM",
            team_type="DOMESTIC",
            country="India",
            primary_color="#0EA5E9",
            secondary_color="#E2E8F0",
            home_ground="BKC Ground, Mumbai",
            captain_name="Ajinkya Rahane",
            coach_name="Omkar Salvi",
            titles_won=42,
            recent_results_json=json.dumps(["W", "D", "W", "W", "D"]),
            historical_summary_json=json.dumps({"ranji_titles": 42}),
        ),
        Team(
            id="tm-ben-dom",
            code="BEN",
            name="Bengal Ranji XI",
            short_name="BEN",
            team_type="DOMESTIC",
            country="India",
            primary_color="#10B981",
            secondary_color="#F59E0B",
            home_ground="Eden Gardens, Kolkata",
            captain_name="Anustup Majumdar",
            coach_name="Laxmi Ratan Shukla",
            titles_won=2,
            recent_results_json=json.dumps(["W", "D", "L", "W", "D"]),
            historical_summary_json=json.dumps({"ranji_titles": 2}),
        ),
    ]
    db.add_all(teams)
    db.flush()

    # 4. Players & Career Statistics
    players_spec = [
        {
            "id": "pl-kohli",
            "slug": "virat-kohli",
            "full_name": "Virat Kohli",
            "short_name": "V Kohli",
            "country": "India",
            "team_id": "tm-ind",
            "ipl_team_id": "tm-rcb",
            "role": "Top-Order Batter",
            "bat": "Right-hand bat",
            "bowl": "Right-arm medium",
            "jersey": 18,
            "bio": "Modern chase master and all-format icon renowned for elite strike rotation, fitness, and big-match temperament.",
            "records": ["50+ ODI Centuries (World Record)", "8,000+ IPL Runs (All-Time Leader)", "Player of the Tournament — ICCevents"],
            "recent": [82, 54, 71, 38, 92],
            "stats": [
                ("ODI", 295, 283, 13906, "183", 58.18, 93.54, 50, 72, 1302, 152, 5, "1/15", 136.0, 6.16),
                ("T20I", 125, 117, 4188, "122*", 48.69, 137.04, 1, 38, 369, 124, 4, "1/13", 51.0, 8.05),
                ("TEST", 123, 210, 9230, "254*", 46.85, 55.58, 30, 31, 1027, 30, 0, "-", 0.0, 2.88),
                ("IPL", 252, 244, 8004, "113", 38.67, 131.97, 8, 55, 705, 272, 4, "2/25", 92.0, 8.79),
            ],
        },
        {
            "id": "pl-rohit",
            "slug": "rohit-sharma",
            "full_name": "Rohit Sharma",
            "short_name": "RG Sharma",
            "country": "India",
            "team_id": "tm-ind",
            "ipl_team_id": "tm-mi",
            "role": "Opening Batter",
            "bat": "Right-hand bat",
            "bowl": "Right-arm offbreak",
            "jersey": 45,
            "bio": "Explosive Indian opener, ICC T20 World Cup & Champions Trophy winning captain, and holder of three ODI double centuries.",
            "records": ["Highest Individual ODI Score (264)", "3 ODI Double Hundreds", "600+ International Sixes"],
            "recent": [68, 41, 95, 27, 76],
            "stats": [
                ("ODI", 268, 260, 10988, "264", 49.27, 92.44, 32, 57, 1018, 338, 9, "2/27", 65.0, 5.21),
                ("T20I", 159, 151, 4231, "121*", 32.05, 140.89, 5, 32, 383, 205, 1, "1/22", 113.0, 9.97),
                ("TEST", 67, 116, 4301, "212", 40.57, 57.05, 12, 18, 473, 88, 2, "1/26", 112.0, 3.48),
                ("IPL", 257, 252, 6628, "109*", 29.72, 131.14, 2, 43, 599, 280, 15, "4/6", 30.2, 8.01),
            ],
        },
        {
            "id": "pl-bumrah",
            "slug": "jasprit-bumrah",
            "full_name": "Jasprit Bumrah",
            "short_name": "JJ Bumrah",
            "country": "India",
            "team_id": "tm-ind",
            "ipl_team_id": "tm-mi",
            "role": "Fast Bowler",
            "bat": "Right-hand bat",
            "bowl": "Right-arm fast",
            "jersey": 93,
            "bio": "Generational all-format spearhead with an unorthodox hyperextension release, lethal yorkers, and sub-20 Test bowling average.",
            "records": ["Fastest Indian pacer to 200 Test wickets", "ICC Cricketer of the Year", "T20 WC Economy 4.17"],
            "recent": [3, 4, 2, 5, 3],
            "stats": [
                ("ODI", 89, 48, 91, "16", 7.58, 59.0, 0, 0, 9, 2, 149, "6/19", 23.55, 4.59),
                ("T20I", 70, 18, 8, "7", 2.66, 66.6, 0, 0, 1, 0, 89, "3/7", 17.74, 6.27),
                ("TEST", 45, 68, 332, "34*", 7.06, 51.2, 0, 0, 40, 8, 205, "6/27", 19.40, 2.76),
                ("IPL", 133, 30, 69, "16*", 9.85, 92.0, 0, 0, 5, 2, 165, "5/10", 22.51, 7.30),
            ],
        },
        {
            "id": "pl-sky",
            "slug": "suryakumar-yadav",
            "full_name": "Suryakumar Yadav",
            "short_name": "SA Yadav",
            "country": "India",
            "team_id": "tm-ind",
            "ipl_team_id": "tm-mi",
            "role": "Middle-Order Batter",
            "bat": "Right-hand bat",
            "bowl": "Right-arm offbreak",
            "jersey": 63,
            "bio": "360-degree T20 stroke-maker capable of accessing fine leg, third man, and extra cover at 165+ strike rate.",
            "records": ["4 T20I Centuries", "Career T20I Strike Rate > 167", "2x ICC Men's T20I Cricketer of the Year"],
            "recent": [78, 61, 34, 83, 49],
            "stats": [
                ("T20I", 78, 74, 2570, "117", 40.79, 167.86, 4, 21, 233, 145, 2, "2/5", 5.0, 6.0),
                ("ODI", 37, 35, 773, "72*", 25.76, 105.02, 0, 4, 80, 19, 0, "-", 0.0, 0.0),
                ("IPL", 150, 135, 3594, "103*", 32.38, 145.32, 2, 24, 385, 130, 0, "-", 0.0, 0.0),
            ],
        },
        {
            "id": "pl-gill",
            "slug": "shubman-gill",
            "full_name": "Shubman Gill",
            "short_name": "S Gill",
            "country": "India",
            "team_id": "tm-ind",
            "ipl_team_id": None,
            "role": "Opening Batter",
            "bat": "Right-hand bat",
            "bowl": "Right-arm offbreak",
            "jersey": 77,
            "bio": "Silky Indian top-order anchor blending classical back-foot punch with modern powerplay acceleration.",
            "records": ["Youngest ODI Double Centurion (208)", "IPL Orange Cap Winner (890 runs)"],
            "recent": [64, 104, 42, 57, 89],
            "stats": [
                ("ODI", 50, 50, 2518, "208", 58.55, 101.94, 7, 15, 286, 56, 0, "-", 0.0, 0.0),
                ("T20I", 21, 21, 578, "126*", 30.42, 139.27, 1, 3, 60, 22, 0, "-", 0.0, 0.0),
                ("TEST", 32, 59, 1893, "128", 35.05, 59.8, 5, 7, 215, 31, 0, "-", 0.0, 0.0),
                ("IPL", 103, 100, 3216, "129", 37.83, 135.69, 4, 20, 310, 95, 0, "-", 0.0, 0.0),
            ],
        },
        {
            "id": "pl-head",
            "slug": "travis-head",
            "full_name": "Travis Head",
            "short_name": "TM Head",
            "country": "Australia",
            "team_id": "tm-aus",
            "ipl_team_id": None,
            "role": "Top-Order Batter",
            "bat": "Left-hand bat",
            "bowl": "Right-arm offbreak",
            "jersey": 62,
            "bio": "Fearless Australian left-hand counter-attacker who thrives in global finals and powerplay blitzes.",
            "records": ["Player of the Match in WTC Final & ODI WC Final", "190+ IPL Season Strike Rate"],
            "recent": [89, 31, 76, 102, 48],
            "stats": [
                ("ODI", 69, 66, 2645, "154*", 44.08, 104.25, 6, 16, 305, 68, 16, "2/21", 52.1, 5.56),
                ("T20I", 38, 37, 1093, "91", 33.12, 160.49, 0, 5, 118, 54, 1, "1/16", 45.0, 8.9),
                ("TEST", 54, 90, 3678, "175", 43.27, 66.84, 9, 17, 452, 33, 14, "4/10", 30.2, 3.2),
            ],
        },
        {
            "id": "pl-cummins",
            "slug": "pat-cummins",
            "full_name": "Pat Cummins",
            "short_name": "PJ Cummins",
            "country": "Australia",
            "team_id": "tm-aus",
            "ipl_team_id": None,
            "role": "Bowling All-Rounder",
            "bat": "Right-hand bat",
            "bowl": "Right-arm fast",
            "jersey": 30,
            "bio": "World Test Championship and ODI World Cup winning Australian captain with relentless seam accuracy and lower-order calm.",
            "records": ["290+ Test Wickets", "WTC & CWC Winning Captain"],
            "recent": [4, 2, 3, 5, 2],
            "stats": [
                ("TEST", 67, 98, 1420, "64*", 16.9, 46.5, 0, 3, 160, 26, 294, "6/23", 22.43, 2.88),
                ("ODI", 90, 59, 537, "37", 14.13, 81.2, 0, 0, 48, 12, 143, "5/70", 28.78, 5.29),
                ("T20I", 57, 32, 158, "28", 10.5, 118.8, 0, 0, 12, 8, 66, "3/15", 23.57, 7.44),
            ],
        },
        {
            "id": "pl-dhoni",
            "slug": "ms-dhoni",
            "full_name": "MS Dhoni",
            "short_name": "MS Dhoni",
            "country": "India",
            "team_id": "tm-ind",
            "ipl_team_id": "tm-csk",
            "role": "Wicketkeeper Batter",
            "bat": "Right-hand bat",
            "bowl": "Right-arm medium",
            "jersey": 7,
            "bio": "Legendary Indian finisher, lightning-fast gloveman, and the only captain to win all three ICC white-ball trophies plus five IPL crowns.",
            "records": ["Only Captain with T20 WC, ODI WC & Champions Trophy", "5x IPL Winning Captain", "195+ IPL Dismissals"],
            "recent": [28, 37, 20, 26, 14],
            "stats": [
                ("ODI", 350, 297, 10773, "183*", 50.57, 87.56, 10, 73, 826, 229, 1, "1/14", 31.0, 5.16),
                ("T20I", 98, 85, 1617, "56", 37.60, 126.13, 0, 2, 116, 52, 0, "-", 0.0, 0.0),
                ("IPL", 264, 229, 5243, "84*", 39.12, 137.53, 0, 24, 363, 252, 0, "-", 0.0, 0.0),
            ],
        },
    ]

    for sp in players_spec:
        p = Player(
            id=sp["id"],
            slug=sp["slug"],
            full_name=sp["full_name"],
            short_name=sp["short_name"],
            country=sp["country"],
            team_id=sp["team_id"],
            ipl_team_id=sp["ipl_team_id"],
            playing_role=sp["role"],
            batting_style=sp["bat"],
            bowling_style=sp["bowl"],
            jersey_number=sp["jersey"],
            bio=sp["bio"],
            career_records_json=json.dumps(sp["records"]),
            recent_performances_json=json.dumps(sp["recent"]),
            is_popular=True,
        )
        db.add(p)
        db.flush()
        for fmt, mat, inn, runs, hs, bavg, sr, c100, c50, f4, f6, wkts, bbi, bwl_avg, econ in sp["stats"]:
            db.add(
                PlayerStatistic(
                    player_id=p.id,
                    format=fmt,
                    matches=mat,
                    innings_batted=inn,
                    runs=runs,
                    highest_score=hs,
                    batting_average=bavg,
                    strike_rate=sr,
                    hundreds=c100,
                    fifties=c50,
                    fours=f4,
                    sixes=f6,
                    wickets=wkts,
                    best_bowling=bbi,
                    bowling_average=bwl_avg,
                    economy=econ,
                )
            )

    # 5. Tournaments (IPL, ICC, Bilateral, Test Championship, Domestic)
    tournaments = [
        Tournament(
            id="trn-ipl",
            slug="indian-premier-league-demo",
            name="Indian Premier League (Demo Showcase)",
            short_name="IPL T20",
            category="IPL",
            format="T20",
            season="2026",
            host_country="India",
            status="LIVE",
            banner_color="#0EA5E9",
            standings_json=json.dumps(
                [
                    {"pos": 1, "team_code": "MI", "team_name": "Mumbai Indians", "p": 10, "w": 7, "l": 3, "nr": 0, "nrr": "+0.842", "pts": 14, "qualified_hint": "Top-2 Playoff Track"},
                    {"pos": 2, "team_code": "RCB", "team_name": "Royal Challengers Bengaluru", "p": 10, "w": 7, "l": 3, "nr": 0, "nrr": "+0.615", "pts": 14, "qualified_hint": "Top-2 Playoff Track"},
                    {"pos": 3, "team_code": "KKR", "team_name": "Kolkata Knight Riders", "p": 10, "w": 6, "l": 4, "nr": 0, "nrr": "+0.490", "pts": 12, "qualified_hint": "Playoff Contender"},
                    {"pos": 4, "team_code": "CSK", "team_name": "Chennai Super Kings", "p": 10, "w": 5, "l": 5, "nr": 0, "nrr": "+0.188", "pts": 10, "qualified_hint": "Needs 3 wins in last 4"},
                ]
            ),
            top_run_scorers_json=json.dumps(
                [
                    {"player_name": "Virat Kohli", "team": "RCB", "matches": 10, "runs": 518, "avg": 64.75, "sr": 148.4},
                    {"player_name": "Suryakumar Yadav", "team": "MI", "matches": 10, "runs": 462, "avg": 51.33, "sr": 171.1},
                    {"player_name": "Rohit Sharma", "team": "MI", "matches": 10, "runs": 398, "avg": 39.80, "sr": 154.2},
                ]
            ),
            top_wicket_takers_json=json.dumps(
                [
                    {"player_name": "Jasprit Bumrah", "team": "MI", "matches": 10, "wickets": 19, "econ": 6.42, "avg": 13.5},
                    {"player_name": "Matheesha Pathirana", "team": "CSK", "matches": 9, "wickets": 15, "econ": 7.65, "avg": 16.8},
                ]
            ),
            qualification_notes="16 points guarantees a Playoff berth; MI and RCB need 1 win from remaining 4 fixtures, while CSK must win at least 3 of 4 to stay ahead on NRR.",
            stats_summary_json=json.dumps({"sixes_hit": 412, "highest_team_total": "234/4 (MI)", "avg_first_innings": 186}),
            is_demo=True,
        ),
        Tournament(
            id="trn-icc-t20",
            slug="icc-champions-t20-series-demo",
            name="ICC Men's T20 Super Series (Demo)",
            short_name="ICC T20",
            category="ICC",
            format="T20",
            season="2026",
            host_country="India",
            status="LIVE",
            banner_color="#10B981",
            standings_json=json.dumps(
                [
                    {"pos": 1, "team_code": "IND", "team_name": "India", "p": 4, "w": 3, "l": 1, "nr": 0, "nrr": "+1.120", "pts": 6, "qualified_hint": "Semi-Finalist"},
                    {"pos": 2, "team_code": "AUS", "team_name": "Australia", "p": 4, "w": 3, "l": 1, "nr": 0, "nrr": "+0.740", "pts": 6, "qualified_hint": "Semi-Finalist"},
                    {"pos": 3, "team_code": "SA", "team_name": "South Africa", "p": 4, "w": 2, "l": 2, "nr": 0, "nrr": "+0.215", "pts": 4, "qualified_hint": "Must win final group match"},
                    {"pos": 4, "team_code": "ENG", "team_name": "England", "p": 4, "w": 1, "l": 3, "nr": 0, "nrr": "-0.510", "pts": 2, "qualified_hint": "Eliminated"},
                ]
            ),
            top_run_scorers_json=json.dumps(
                [
                    {"player_name": "Suryakumar Yadav", "team": "IND", "matches": 4, "runs": 214, "avg": 71.3, "sr": 169.8},
                    {"player_name": "Travis Head", "team": "AUS", "matches": 4, "runs": 196, "avg": 49.0, "sr": 164.7},
                ]
            ),
            top_wicket_takers_json=json.dumps(
                [
                    {"player_name": "Jasprit Bumrah", "team": "IND", "matches": 4, "wickets": 9, "econ": 5.45, "avg": 10.1},
                    {"player_name": "Pat Cummins", "team": "AUS", "matches": 4, "wickets": 7, "econ": 7.20, "avg": 16.4},
                ]
            ),
            qualification_notes="Top 2 teams from Super Group advance directly to Semi-Finals. India leads on Net Run Rate (+1.120).",
            stats_summary_json=json.dumps({"sixes_hit": 94, "highest_team_total": "212/5 (IND)", "avg_first_innings": 179}),
            is_demo=True,
        ),
        Tournament(
            id="trn-wtc",
            slug="icc-world-test-championship-demo",
            name="ICC World Test Championship (Demo)",
            short_name="WTC Test",
            category="TEST_CHAMPIONSHIP",
            format="TEST",
            season="2025-2027",
            host_country="Global",
            status="LIVE",
            banner_color="#F59E0B",
            standings_json=json.dumps(
                [
                    {"pos": 1, "team_code": "IND", "team_name": "India", "p": 12, "w": 8, "l": 3, "nr": 1, "nrr": "69.44% PCT", "pts": 100, "qualified_hint": "Final Track"},
                    {"pos": 2, "team_code": "AUS", "team_name": "Australia", "p": 12, "w": 8, "l": 4, "nr": 0, "nrr": "66.67% PCT", "pts": 96, "qualified_hint": "Final Track"},
                    {"pos": 3, "team_code": "SA", "team_name": "South Africa", "p": 10, "w": 6, "l": 4, "nr": 0, "nrr": "60.00% PCT", "pts": 72, "qualified_hint": "Chasing Top 2"},
                ]
            ),
            top_run_scorers_json=json.dumps([{"player_name": "Shubman Gill", "team": "IND", "matches": 12, "runs": 984, "avg": 51.7, "sr": 61.2}]),
            top_wicket_takers_json=json.dumps([{"player_name": "Jasprit Bumrah", "team": "IND", "matches": 10, "wickets": 54, "econ": 2.71, "avg": 17.8}]),
            qualification_notes="Teams ranked #1 and #2 by Points Percentage (PCT) qualify for the Lord's Ultimate Test Final.",
            stats_summary_json=json.dumps({"centuries": 28, "five_fers": 19}),
            is_demo=True,
        ),
        Tournament(
            id="trn-bilateral",
            slug="ind-vs-eng-odi-trophy-demo",
            name="India vs England Bilateral ODI Trophy (Demo)",
            short_name="IND v ENG ODI",
            category="BILATERAL",
            format="ODI",
            season="2026",
            host_country="India",
            status="UPCOMING",
            banner_color="#38BDF8",
            standings_json=json.dumps(
                [
                    {"pos": 1, "team_code": "IND", "team_name": "India", "p": 1, "w": 1, "l": 0, "nr": 0, "nrr": "+0.920", "pts": 2, "qualified_hint": "Leads 3-match series 1-0"},
                    {"pos": 2, "team_code": "ENG", "team_name": "England", "p": 1, "w": 0, "l": 1, "nr": 0, "nrr": "-0.920", "pts": 0, "qualified_hint": "Trails 0-1"},
                ]
            ),
            top_run_scorers_json=json.dumps([{"player_name": "Rohit Sharma", "team": "IND", "matches": 1, "runs": 95, "avg": 95.0, "sr": 110.4}]),
            top_wicket_takers_json=json.dumps([{"player_name": "Jasprit Bumrah", "team": "IND", "matches": 1, "wickets": 3, "econ": 4.20, "avg": 14.0}]),
            qualification_notes="3-match ODI bilateral series; 2 wins clinch the trophy.",
            stats_summary_json=json.dumps({"series_score": "IND leads 1-0"}),
            is_demo=True,
        ),
        Tournament(
            id="trn-ranji",
            slug="ranji-trophy-elite-demo",
            name="Ranji Trophy Elite Knockouts (Demo)",
            short_name="Ranji Trophy",
            category="DOMESTIC",
            format="TEST",
            season="2026",
            host_country="India",
            status="LIVE",
            banner_color="#A855F7",
            standings_json=json.dumps(
                [
                    {"pos": 1, "team_code": "MUM", "team_name": "Mumbai Ranji XI", "p": 7, "w": 5, "l": 0, "nr": 2, "nrr": "+1.410", "pts": 35, "qualified_hint": "Quarter-Final Seed #1"},
                    {"pos": 2, "team_code": "BEN", "team_name": "Bengal Ranji XI", "p": 7, "w": 4, "l": 1, "nr": 2, "nrr": "+0.620", "pts": 28, "qualified_hint": "Quarter-Final Seed #2"},
                ]
            ),
            top_run_scorers_json=json.dumps([{"player_name": "Ajinkya Rahane", "team": "MUM", "matches": 7, "runs": 612, "avg": 55.6, "sr": 56.0}]),
            top_wicket_takers_json=json.dumps([{"player_name": "Shams Mulani", "team": "MUM", "matches": 7, "wickets": 34, "econ": 2.85, "avg": 20.1}]),
            qualification_notes="First-innings lead decides drawn Ranji Trophy knockout clashes.",
            stats_summary_json=json.dumps({"format": "4-Day First Class"}),
            is_demo=True,
        ),
    ]
    db.add_all(tournaments)
    db.flush()

    # 6. Matches (2 LIVE Demo Matches + 2 UPCOMING + 2 COMPLETED)
    m_live_1 = Match(
        id="mat-ind-aus-live",
        slug="ind-vs-aus-t20-mumbai-demo",
        tournament_id="trn-icc-t20",
        home_team_id="tm-ind",
        away_team_id="tm-aus",
        match_number="Super Match 9",
        format="T20",
        status="LIVE",
        venue="Wankhede Stadium",
        city="Mumbai",
        country="India",
        start_time=now - timedelta(hours=2, minutes=15),
        toss_winner_team_id="tm-ind",
        toss_decision="FIELD",
        toss_text="India won the toss and elected to bowl first",
        status_text="DEMO MATCH · India need 32 runs in 22 balls (RRR 8.73)",
        current_innings=2,
        target_runs=193,
        max_overs=20,
        pitch_report="Hard red-soil Wankhede surface with true bounce and evening sea-breeze dew assisting stroke-makers in the chase.",
        weather_summary="Clear evening · 28°C · Dew factor: Moderate",
        umpires="Nitin Menon & Richard Kettleborough",
        referee="Javagal Srinath",
        playing_xi_json=json.dumps(
            {
                "IND": [
                    "Rohit Sharma (c)", "Shubman Gill", "Virat Kohli", "Suryakumar Yadav",
                    "Rishabh Pant (wk)", "Hardik Pandya", "Ravindra Jadeja", "Axar Patel",
                    "Kuldeep Yadav", "Jasprit Bumrah", "Arshdeep Singh"
                ],
                "AUS": [
                    "Travis Head", "Mitchell Marsh (c)", "Josh Inglis (wk)", "Glenn Maxwell",
                    "Marcus Stoinis", "Tim David", "Matthew Wade", "Pat Cummins",
                    "Mitchell Starc", "Adam Zampa", "Josh Hazlewood"
                ],
            }
        ),
        venue_stats_json=json.dumps({"avg_1st_innings": 189, "avg_2nd_innings": 178, "chasing_win_pct": 62}),
        h2h_summary_json=json.dumps({"total_played": 32, "home_wins": 20, "away_wins": 11, "no_result": 1}),
        is_featured=True,
        is_demo=True,
        provider_source="demo",
    )

    m_live_2 = Match(
        id="mat-mi-rcb-live",
        slug="mi-vs-rcb-ipl-bengaluru-demo",
        tournament_id="trn-ipl",
        home_team_id="tm-rcb",
        away_team_id="tm-mi",
        match_number="Match 42",
        format="T20",
        status="LIVE",
        venue="M. Chinnaswamy Stadium",
        city="Bengaluru",
        country="India",
        start_time=now - timedelta(hours=1, minutes=10),
        toss_winner_team_id="tm-mi",
        toss_decision="FIELD",
        toss_text="Mumbai Indians won the toss and opted to bowl",
        status_text="DEMO MATCH · RCB 138/3 (14.2 ov) — Kohli 68*(41)",
        current_innings=1,
        target_runs=None,
        max_overs=20,
        pitch_report="Flat Chinnaswamy belter with 64m square boundaries; par score exceeds 205.",
        weather_summary="Partly cloudy · 25°C · Humidity 61%",
        umpires="Anil Chaudhary & Michael Gough",
        referee="Manu Nayyar",
        playing_xi_json=json.dumps(
            {
                "RCB": [
                    "Virat Kohli", "Phil Salt", "Rajat Patidar (c)", "Liam Livingstone",
                    "Jitesh Sharma (wk)", "Tim David", "Krunal Pandya", "Bhuvneshwar Kumar",
                    "Josh Hazlewood", "Yash Dayal", "Suyash Sharma"
                ],
                "MI": [
                    "Rohit Sharma", "Ryan Rickelton (wk)", "Tilak Varma", "Suryakumar Yadav",
                    "Hardik Pandya (c)", "Naman Dhir", "Mitchell Santner", "Deepak Chahar",
                    "Trent Boult", "Jasprit Bumrah", "Karn Sharma"
                ],
            }
        ),
        venue_stats_json=json.dumps({"avg_1st_innings": 202, "avg_2nd_innings": 191, "chasing_win_pct": 56}),
        h2h_summary_json=json.dumps({"total_played": 33, "home_wins": 14, "away_wins": 19, "no_result": 0}),
        is_featured=True,
        is_demo=True,
        provider_source="demo",
    )

    m_up_1 = Match(
        id="mat-csk-kkr-up",
        slug="csk-vs-kkr-ipl-chennai-demo",
        tournament_id="trn-ipl",
        home_team_id="tm-csk",
        away_team_id="tm-kkr",
        match_number="Match 43",
        format="T20",
        status="UPCOMING",
        venue="M. A. Chidambaram Stadium",
        city="Chennai",
        country="India",
        start_time=now + timedelta(hours=18),
        status_text="DEMO FIXTURE · Starts tomorrow at 7:30 PM IST",
        max_overs=20,
        pitch_report="Traditional Chepauk black-soil surface offering grip for finger and wrist spin in middle overs.",
        playing_xi_json=json.dumps({"CSK": [], "KKR": []}),
        venue_stats_json=json.dumps({"avg_1st_innings": 171, "chasing_win_pct": 46}),
        h2h_summary_json=json.dumps({"total_played": 30, "home_wins": 19, "away_wins": 11}),
        is_featured=False,
        is_demo=True,
        provider_source="demo",
    )

    m_up_2 = Match(
        id="mat-ind-eng-odi-up",
        slug="ind-vs-eng-2nd-odi-kolkata-demo",
        tournament_id="trn-bilateral",
        home_team_id="tm-ind",
        away_team_id="tm-eng",
        match_number="2nd ODI",
        format="ODI",
        status="UPCOMING",
        venue="Eden Gardens",
        city="Kolkata",
        country="India",
        start_time=now + timedelta(days=2),
        status_text="DEMO FIXTURE · Day/Night ODI · 1:30 PM IST",
        max_overs=50,
        pitch_report="Sporting Eden Gardens deck with brisk carry under lights.",
        playing_xi_json=json.dumps({"IND": [], "ENG": []}),
        venue_stats_json=json.dumps({"avg_1st_innings": 288, "chasing_win_pct": 49}),
        h2h_summary_json=json.dumps({"total_played": 107, "home_wins": 58, "away_wins": 44}),
        is_featured=False,
        is_demo=True,
        provider_source="demo",
    )

    m_comp_1 = Match(
        id="mat-ind-sa-comp",
        slug="ind-vs-sa-t20-delhi-completed-demo",
        tournament_id="trn-icc-t20",
        home_team_id="tm-ind",
        away_team_id="tm-sa",
        match_number="Super Match 6",
        format="T20",
        status="COMPLETED",
        venue="Arun Jaitley Stadium",
        city="New Delhi",
        country="India",
        start_time=now - timedelta(days=1, hours=4),
        toss_winner_team_id="tm-ind",
        toss_decision="BAT",
        toss_text="India won the toss and elected to bat",
        status_text="DEMO RESULT · India won by 18 runs",
        current_innings=2,
        target_runs=205,
        max_overs=20,
        playing_xi_json=json.dumps({"IND": ["Rohit Sharma", "Virat Kohli", "Suryakumar Yadav", "Jasprit Bumrah"], "SA": ["Aiden Markram", "Heinrich Klaasen", "Kagiso Rabada"]}),
        venue_stats_json=json.dumps({"avg_1st_innings": 184, "chasing_win_pct": 52}),
        h2h_summary_json=json.dumps({"total_played": 28, "home_wins": 16, "away_wins": 11}),
        is_featured=False,
        is_demo=True,
        provider_source="demo",
    )

    m_comp_2 = Match(
        id="mat-mum-ben-ranji",
        slug="mumbai-vs-bengal-ranji-qf-demo",
        tournament_id="trn-ranji",
        home_team_id="tm-mum-dom",
        away_team_id="tm-ben-dom",
        match_number="Quarter-Final 1",
        format="TEST",
        status="COMPLETED",
        venue="BKC Ground",
        city="Mumbai",
        country="India",
        start_time=now - timedelta(days=4),
        status_text="DEMO RESULT · Mumbai won on 1st Innings Lead (Drawn)",
        current_innings=2,
        max_overs=90,
        playing_xi_json=json.dumps({"MUM": ["Ajinkya Rahane (c)", "Shams Mulani"], "BEN": ["Anustup Majumdar (c)", "Mukesh Kumar"]}),
        venue_stats_json=json.dumps({"avg_1st_innings": 335}),
        h2h_summary_json=json.dumps({"total_played": 18, "home_wins": 11, "away_wins": 2}),
        is_featured=False,
        is_demo=True,
        provider_source="demo",
    )

    db.add_all([m_live_1, m_live_2, m_up_1, m_up_2, m_comp_1, m_comp_2])
    db.flush()

    # 7. Detailed Innings, Batting, Bowling, Commentary & Predictions for Featured Live Match (IND vs AUS)
    inn1 = Innings(
        id="inn-ind-aus-1",
        match_id=m_live_1.id,
        innings_number=1,
        batting_team_id="tm-aus",
        bowling_team_id="tm-ind",
        runs=192,
        wickets=6,
        legal_balls=120,
        overs_display="20.0",
        extras_total=9,
        wides=5,
        no_balls=1,
        byes=1,
        leg_byes=2,
        is_completed=True,
        fow_json=json.dumps(
            [
                {"wicket": 1, "score": "48/1", "over": "5.1", "player": "Mitchell Marsh"},
                {"wicket": 2, "score": "112/2", "over": "11.4", "player": "Travis Head"},
                {"wicket": 3, "score": "139/3", "over": "14.5", "player": "Josh Inglis"},
                {"wicket": 4, "score": "165/4", "over": "17.2", "player": "Glenn Maxwell"},
                {"wicket": 5, "score": "178/5", "over": "18.5", "player": "Marcus Stoinis"},
                {"wicket": 6, "score": "188/6", "over": "19.4", "player": "Tim David"},
            ]
        ),
        partnerships_json=json.dumps(
            [
                {"pair": "T Head & M Marsh", "runs": 48, "balls": 31},
                {"pair": "T Head & J Inglis", "runs": 64, "balls": 39},
                {"pair": "G Maxwell & M Stoinis", "runs": 39, "balls": 24},
            ]
        ),
        over_progression_json=json.dumps(
            [
                {"over": 1, "runs": 9, "total": 9, "wkts": 0},
                {"over": 2, "runs": 11, "total": 20, "wkts": 0},
                {"over": 3, "runs": 14, "total": 34, "wkts": 0},
                {"over": 4, "runs": 8, "total": 42, "wkts": 0},
                {"over": 5, "runs": 6, "total": 48, "wkts": 0},
                {"over": 6, "runs": 10, "total": 58, "wkts": 1},
                {"over": 7, "runs": 9, "total": 67, "wkts": 1},
                {"over": 8, "runs": 12, "total": 79, "wkts": 1},
                {"over": 9, "runs": 11, "total": 90, "wkts": 1},
                {"over": 10, "runs": 10, "total": 100, "wkts": 1},
                {"over": 11, "runs": 8, "total": 108, "wkts": 1},
                {"over": 12, "runs": 9, "total": 117, "wkts": 2},
                {"over": 13, "runs": 10, "total": 127, "wkts": 2},
                {"over": 14, "runs": 7, "total": 134, "wkts": 2},
                {"over": 15, "runs": 11, "total": 145, "wkts": 3},
                {"over": 16, "runs": 12, "total": 157, "wkts": 3},
                {"over": 17, "runs": 8, "total": 165, "wkts": 3},
                {"over": 18, "runs": 9, "total": 174, "wkts": 4},
                {"over": 19, "runs": 8, "total": 182, "wkts": 5},
                {"over": 20, "runs": 10, "total": 192, "wkts": 6},
            ]
        ),
    )

    inn2 = Innings(
        id="inn-ind-aus-2",
        match_id=m_live_1.id,
        innings_number=2,
        batting_team_id="tm-ind",
        bowling_team_id="tm-aus",
        runs=161,
        wickets=3,
        legal_balls=98,
        overs_display="16.2",
        extras_total=7,
        wides=4,
        no_balls=1,
        leg_byes=2,
        is_completed=False,
        fow_json=json.dumps(
            [
                {"wicket": 1, "score": "54/1", "over": "5.3", "player": "Shubman Gill"},
                {"wicket": 2, "score": "89/2", "over": "9.4", "player": "Rohit Sharma"},
                {"wicket": 3, "score": "144/3", "over": "14.5", "player": "Suryakumar Yadav"},
            ]
        ),
        partnerships_json=json.dumps(
            [
                {"pair": "RG Sharma & S Gill", "runs": 54, "balls": 33},
                {"pair": "RG Sharma & V Kohli", "runs": 35, "balls": 25},
                {"pair": "V Kohli & SA Yadav", "runs": 55, "balls": 31},
                {"pair": "V Kohli & H Pandya*", "runs": 17, "balls": 9},
            ]
        ),
        over_progression_json=json.dumps(
            [
                {"over": 1, "runs": 10, "total": 10, "wkts": 0},
                {"over": 2, "runs": 12, "total": 22, "wkts": 0},
                {"over": 3, "runs": 9, "total": 31, "wkts": 0},
                {"over": 4, "runs": 13, "total": 44, "wkts": 0},
                {"over": 5, "runs": 8, "total": 52, "wkts": 0},
                {"over": 6, "runs": 9, "total": 61, "wkts": 1},
                {"over": 7, "runs": 7, "total": 68, "wkts": 1},
                {"over": 8, "runs": 10, "total": 78, "wkts": 1},
                {"over": 9, "runs": 8, "total": 86, "wkts": 1},
                {"over": 10, "runs": 9, "total": 95, "wkts": 2},
                {"over": 11, "runs": 11, "total": 106, "wkts": 2},
                {"over": 12, "runs": 12, "total": 118, "wkts": 2},
                {"over": 13, "runs": 10, "total": 128, "wkts": 2},
                {"over": 14, "runs": 11, "total": 139, "wkts": 2},
                {"over": 15, "runs": 8, "total": 147, "wkts": 3},
                {"over": 16, "runs": 10, "total": 157, "wkts": 3},
                {"over": 17, "runs": 4, "total": 161, "wkts": 3},
            ]
        ),
    )

    # RCB vs MI Live Innings + Completed Match Innings
    inn_rcb = Innings(
        id="inn-mi-rcb-1",
        match_id=m_live_2.id,
        innings_number=1,
        batting_team_id="tm-rcb",
        bowling_team_id="tm-mi",
        runs=138,
        wickets=3,
        legal_balls=86,
        overs_display="14.2",
        extras_total=6,
        wides=4,
        leg_byes=2,
        is_completed=False,
        fow_json=json.dumps([{"wicket": 1, "score": "42/1", "over": "4.2", "player": "Phil Salt"}]),
        partnerships_json=json.dumps([{"pair": "V Kohli & R Patidar", "runs": 68, "balls": 42}]),
        over_progression_json=json.dumps(
            [{"over": o, "runs": 9 + (o % 3), "total": o * 10 - 4, "wkts": 1 if o >= 5 else 0} for o in range(1, 15)]
        ),
    )

    inn_comp_1 = Innings(
        id="inn-ind-sa-1",
        match_id=m_comp_1.id,
        innings_number=1,
        batting_team_id="tm-ind",
        bowling_team_id="tm-sa",
        runs=204,
        wickets=4,
        legal_balls=120,
        overs_display="20.0",
        extras_total=8,
        is_completed=True,
    )
    inn_comp_2 = Innings(
        id="inn-ind-sa-2",
        match_id=m_comp_1.id,
        innings_number=2,
        batting_team_id="tm-sa",
        bowling_team_id="tm-ind",
        runs=186,
        wickets=8,
        legal_balls=120,
        overs_display="20.0",
        extras_total=6,
        is_completed=True,
    )

    inn_ranji_1 = Innings(
        id="inn-ranji-1",
        match_id=m_comp_2.id,
        innings_number=1,
        batting_team_id="tm-mum-dom",
        bowling_team_id="tm-ben-dom",
        runs=412,
        wickets=10,
        legal_balls=672,
        overs_display="112.0",
        is_completed=True,
    )
    inn_ranji_2 = Innings(
        id="inn-ranji-2",
        match_id=m_comp_2.id,
        innings_number=2,
        batting_team_id="tm-ben-dom",
        bowling_team_id="tm-mum-dom",
        runs=329,
        wickets=10,
        legal_balls=588,
        overs_display="98.0",
        is_completed=True,
    )

    db.add_all([inn1, inn2, inn_rcb, inn_comp_1, inn_comp_2, inn_ranji_1, inn_ranji_2])
    db.flush()

    # Batting & Bowling cards for IND vs AUS
    db.add_all(
        [
            BattingStatistic(innings_id=inn1.id, player_id="pl-head", player_name="Travis Head", batting_order=1, runs=74, balls=42, fours=8, sixes=4, strike_rate=176.19, dismissal_text="b Bumrah", is_not_out=False),
            BattingStatistic(innings_id=inn1.id, player_name="Mitchell Marsh (c)", batting_order=2, runs=24, balls=16, fours=3, sixes=1, strike_rate=150.0, dismissal_text="c Rohit b Arshdeep", is_not_out=False),
            BattingStatistic(innings_id=inn1.id, player_name="Josh Inglis (wk)", batting_order=3, runs=31, balls=21, fours=3, sixes=1, strike_rate=147.62, dismissal_text="c Gill b Kuldeep", is_not_out=False),
            BattingStatistic(innings_id=inn1.id, player_name="Glenn Maxwell", batting_order=4, runs=29, balls=17, fours=2, sixes=2, strike_rate=170.59, dismissal_text="b Bumrah", is_not_out=False),
            BattingStatistic(innings_id=inn1.id, player_id="pl-cummins", player_name="Pat Cummins", batting_order=7, runs=14, balls=8, fours=1, sixes=1, strike_rate=175.0, dismissal_text="not out", is_not_out=True),
            BowlingStatistic(innings_id=inn1.id, player_id="pl-bumrah", player_name="Jasprit Bumrah", bowling_order=1, overs_label="4.0", legal_balls=24, maidens=0, runs_conceded=23, wickets=3, wides=1, economy=5.75),
            BowlingStatistic(innings_id=inn1.id, player_name="Arshdeep Singh", bowling_order=2, overs_label="4.0", legal_balls=24, maidens=0, runs_conceded=39, wickets=1, wides=2, economy=9.75),
            BowlingStatistic(innings_id=inn1.id, player_name="Kuldeep Yadav", bowling_order=3, overs_label="4.0", legal_balls=24, maidens=0, runs_conceded=32, wickets=2, wides=0, economy=8.00),
            BowlingStatistic(innings_id=inn1.id, player_name="Hardik Pandya", bowling_order=4, overs_label="4.0", legal_balls=24, maidens=0, runs_conceded=44, wickets=0, wides=2, no_balls=1, economy=11.00),
            BowlingStatistic(innings_id=inn1.id, player_name="Axar Patel", bowling_order=5, overs_label="4.0", legal_balls=24, maidens=0, runs_conceded=51, wickets=0, economy=12.75),
            # Innings 2 (India Chase)
            BattingStatistic(innings_id=inn2.id, player_id="pl-rohit", player_name="Rohit Sharma (c)", batting_order=1, runs=46, balls=28, fours=5, sixes=3, strike_rate=164.29, dismissal_text="c Starc b Zampa", is_not_out=False),
            BattingStatistic(innings_id=inn2.id, player_id="pl-gill", player_name="Shubman Gill", batting_order=2, runs=24, balls=17, fours=3, sixes=1, strike_rate=141.18, dismissal_text="c Inglis b Cummins", is_not_out=False),
            BattingStatistic(innings_id=inn2.id, player_id="pl-kohli", player_name="Virat Kohli", batting_order=3, runs=54, balls=34, fours=5, sixes=2, strike_rate=158.82, dismissal_text="not out", is_not_out=True, at_crease=True, is_on_strike=True),
            BattingStatistic(innings_id=inn2.id, player_id="pl-sky", player_name="Suryakumar Yadav", batting_order=4, runs=22, balls=13, fours=2, sixes=2, strike_rate=169.23, dismissal_text="c Maxwell b Hazlewood", is_not_out=False),
            BattingStatistic(innings_id=inn2.id, player_name="Hardik Pandya", batting_order=5, runs=8, balls=6, fours=1, sixes=0, strike_rate=133.33, dismissal_text="not out", is_not_out=True, at_crease=True, is_on_strike=False),
            BowlingStatistic(innings_id=inn2.id, player_name="Mitchell Starc", bowling_order=1, overs_label="3.0", legal_balls=18, maidens=0, runs_conceded=31, wickets=0, wides=2, economy=10.33),
            BowlingStatistic(innings_id=inn2.id, player_name="Josh Hazlewood", bowling_order=2, overs_label="4.0", legal_balls=24, maidens=0, runs_conceded=34, wickets=1, economy=8.50),
            BowlingStatistic(innings_id=inn2.id, player_id="pl-cummins", player_name="Pat Cummins (c)", bowling_order=3, overs_label="3.2", legal_balls=20, maidens=0, runs_conceded=29, wickets=1, no_balls=1, economy=8.70, is_current_bowler=True),
            BowlingStatistic(innings_id=inn2.id, player_name="Adam Zampa", bowling_order=4, overs_label="4.0", legal_balls=24, maidens=0, runs_conceded=38, wickets=1, wides=1, economy=9.50),
            BowlingStatistic(innings_id=inn2.id, player_name="Marcus Stoinis", bowling_order=5, overs_label="2.0", legal_balls=12, maidens=0, runs_conceded=27, wickets=0, wides=1, economy=13.50),
            # RCB vs MI live batters
            BattingStatistic(innings_id=inn_rcb.id, player_id="pl-kohli", player_name="Virat Kohli", batting_order=1, runs=68, balls=41, fours=7, sixes=3, strike_rate=165.85, dismissal_text="not out", is_not_out=True, at_crease=True, is_on_strike=True),
            BattingStatistic(innings_id=inn_rcb.id, player_name="Rajat Patidar (c)", batting_order=3, runs=39, balls=24, fours=3, sixes=3, strike_rate=162.50, dismissal_text="not out", is_not_out=True, at_crease=True, is_on_strike=False),
            BowlingStatistic(innings_id=inn_rcb.id, player_id="pl-bumrah", player_name="Jasprit Bumrah", bowling_order=1, overs_label="3.2", legal_balls=20, maidens=0, runs_conceded=21, wickets=2, economy=6.30, is_current_bowler=True),
        ]
    )

    # Ball-by-ball multilingual commentary for IND vs AUS
    comm_balls = [
        (1, 14, 5, "14.5", "Suryakumar Yadav", "Virat Kohli", "Josh Hazlewood", 0, 0, None, False, False, True, "CAUGHT", "Suryakumar Yadav",
         "WICKET! Slower cutter into the pitch, SKY mistimes the lofted drive and Maxwell pouches a sharp catch at long-off!",
         "विकेट! हेज़लवुड की स्लोअर कटर पर सूर्यकुमार यादव लॉन्ग-ऑफ पर मैक्सवेल को कैच दे बैठे!",
         "উইকেট! হ্যাজলউডের স্লোয়ার বলে লং-অফে ম্যাক্সওয়েলের হাতে ক্যাচ দিলেন সূর্যকুমার যাদব!", 61.5),
        (2, 15, 2, "15.2", "Virat Kohli", "Hardik Pandya", "Adam Zampa", 6, 0, None, False, True, False, None, None,
         "SIX! Classic Virat Kohli! Dances down the track to Zampa and launches him effortlessly inside-out over extra cover!",
         "छक्का! विराट कोहली ने कदमों का इस्तेमाल किया और एक्स्ट्रा कवर के ऊपर से शानदार सिक्स जड़ दिया!",
         "ছক্কা! দুর্দান্ত ভিরাট কোহলি! এগিয়ে এসে এক্সট্রা কভারের ওপর দিয়ে বিশাল ছক্কা হাঁকালেন!", 69.2),
        (3, 15, 6, "15.6", "Hardik Pandya", "Virat Kohli", "Adam Zampa", 4, 0, None, True, False, False, None, None,
         "FOUR! Shortish wrong'un, Hardik rocks back and slaps it fiercely past point to bring up his boundary!",
         "चौका! थोड़ी छोटी गेंद और हार्दिक पांड्या ने पॉइंट के पास से करारा चौका जड़ा!",
         "চার! খাটো লেংথের বল, ব্যাকফুটে গিয়ে পয়েন্ট দিয়ে দুর্দান্ত বাউন্ডারি মারলেন হার্দিক পান্ডিয়া!", 72.8),
        (4, 16, 1, "16.1", "Virat Kohli", "Hardik Pandya", "Pat Cummins", 0, 1, "WD", False, False, False, None, None,
         "WIDE! Cummins attempts the wide yorker outside tramline; umpire stretches arms.",
         "वाइड! कमिंस ने ऑफ स्टंप के काफी बाहर यॉर्कर डालने की कोशिश की, अंपायर का इशारा वाइड।",
         "ওয়াইড! অফ স্টাম্পের অনেক বাইরে ইয়র্কারের চেষ্টা কামিন্সের, আম্পায়ারের ওয়াইড সংকেত।", 74.0),
        (5, 16, 1, "16.1", "Virat Kohli", "Hardik Pandya", "Pat Cummins", 2, 0, None, False, False, False, None, None,
         "FIFTY FOR VIRAT KOHLI! Tucks Cummins into the deep midwicket pocket and sprints back for two — vintage chase clinic!",
         "विराट कोहली का शानदार अर्धशतक! डीप मिडविकेट की ओर खेलकर बिजली की तेजी से दो रन पूरे किए!",
         "বিরাট কোহলির দুর্দান্ত অর্ধশতরান! ডিপ মিডউইকেটে ঠেলে দিয়েই দ্রুত দুই রান পূর্ণ করলেন!", 75.4),
        (6, 16, 2, "16.2", "Virat Kohli", "Hardik Pandya", "Pat Cummins", 1, 0, None, False, False, False, None, None,
         "Crisp push to long-on for a single. India need 32 off 22 balls with 7 wickets in hand.",
         "लॉन्ग-ऑन की तरफ सिंगल। भारत को अब 22 गेंदों में 32 रनों की जरूरत, हाथ में 7 विकेट।",
         "লং-অনে ঠেলে এক রান। ভারতের জয়ের জন্য ২২ বলে ৩২ রান প্রয়োজন, হাতে ৭ উইকেট।", 76.1),
    ]
    for seq, ov, ball, lbl, bat, non_s, bwl, rb, re, et, f4, f6, wkt, wt, dism, cen, chi, cbn, wp in comm_balls:
        db.add(
            Delivery(
                match_id=m_live_1.id,
                innings_id=inn2.id,
                seq_number=seq,
                over_number=ov,
                ball_in_over=ball,
                overs_label=lbl,
                batter_name=bat,
                non_striker_name=non_s,
                bowler_name=bwl,
                runs_batter=rb,
                runs_extras=re,
                runs_total=rb + re,
                extra_type=et,
                is_boundary_four=f4,
                is_boundary_six=f6,
                is_wicket=wkt,
                wicket_type=wt,
                dismissed_player_name=dism,
                commentary_en=cen,
                commentary_hi=chi,
                commentary_bn=cbn,
                win_prob_home=wp,
            )
        )

    db.add(
        Scorecard(
            match_id=m_live_1.id,
            player_of_the_match="In Progress (Demo Match)",
            summary_en="Travis Head's 74(42) powered Australia to 192/6 despite Jasprit Bumrah's 3/23. In reply, Virat Kohli's unbeaten 54*(34) keeps India ahead of the asking rate needing 32 off 22 balls.",
            summary_hi="ट्रेविस हेड के 74(42) की बदौलत ऑस्ट्रेलिया ने 192/6 बनाए, जबकि बुमराह ने 3/23 झटके। जवाब में विराट कोहली 54*(34) ने भारत को मजबूत स्थिति में पहुंचाया है।",
            summary_bn="ট্রাভিস হেডের ৭৪(৪২) রানে অস্ট্রেলিয়া ১৯২/৬ তোলে। জবাবে বিরাট কোহলির অপরাজিত ৫৪*(৩৪) ভারতকে জয়ের পথে এগিয়ে রেখেছে।",
            key_moments_json=json.dumps(
                [
                    "Powerplay Surge: Rohit & Gill added 54 in 5.3 overs",
                    "Bumrah Death Spell: 2 wickets in 18th & 20th overs kept AUS under 200",
                    "Kohli Half-Century off 33 balls anchors chase",
                ]
            ),
        )
    )

    # Seed Analytical Win-Probability Predictions
    wp_m1 = win_prob_engine.evaluate_match(
        match_format="T20",
        status="LIVE",
        current_innings=2,
        batting_is_home=True,
        runs=161,
        wickets=3,
        legal_balls=98,
        max_overs=20,
        target_runs=193,
        venue_par_score=189,
        home_strength_index=0.56,
        away_strength_index=0.52,
    )
    db.add(
        Prediction(
            match_id=m_live_1.id,
            home_win_prob=wp_m1["home_win_prob"],
            away_win_prob=wp_m1["away_win_prob"],
            tie_or_draw_prob=wp_m1["tie_or_draw_prob"],
            projected_score_low=191,
            projected_score_mid=197,
            projected_score_high=204,
            momentum_label=wp_m1["momentum_label"],
            uncertainty_margin=wp_m1["uncertainty_margin"],
            model_type=wp_m1["model_type"],
            model_version=wp_m1["model_version"],
            factors_json=json.dumps(wp_m1["factors"]),
            disclaimer=wp_m1["disclaimer"],
        )
    )

    # 8. Notifications & Audit Log
    db.add_all(
        [
            Notification(
                user_id=None,
                match_id=m_live_1.id,
                event_type="MILESTONE",
                title="FIFTY! Virat Kohli reaches 50*(33) — DEMO MATCH",
                body="India 160/3 (16.1 ov), needing 33 runs from 23 balls vs Australia at Wankhede.",
            ),
            Notification(
                user_id=None,
                match_id=m_live_1.id,
                event_type="WICKET",
                title="WICKET! Suryakumar Yadav c Maxwell b Hazlewood 22(13)",
                body="India 144/3 after 14.5 overs in the chase of 193.",
            ),
            Notification(
                user_id=None,
                match_id=m_live_1.id,
                event_type="TOSS",
                title="TOSS: India elected to bowl first vs Australia",
                body="Dew expected in second innings at Wankhede Stadium (Demo Match).",
            ),
            AuditLog(
                actor_user_id=admin.id,
                actor_email=admin.email,
                action="SYSTEM_SEED_INITIALIZED",
                resource_type="database",
                resource_id="0001",
                details_json=json.dumps({"mode": "DEMO_READY", "tables": 19}),
                ip_address="127.0.0.1",
            ),
        ]
    )

    db.commit()
