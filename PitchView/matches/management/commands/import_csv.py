import csv
import os
import re as _re
_LEGAL_SUFFIX = _re.compile(
    r'\s+(S\.?\s*p\.?\s*[Aa]\.?|S\.?\s*[Aa]\.?\s*[Dd]\.?|S\.?\s*[Aa]\.?'
    r'|e\.?\s*V\.?|GmbH.*|KGaA.*|Fußball-Spielbetriebs.*|Team\s+Dubai.*)$'
)
from django.core.management.base import BaseCommand
from matches.models import Team, Player, Match
from datetime import datetime
from collections import defaultdict

TOP_5_LEAGUES = {
    'GB1': 'Premier League',
    'ES1': 'La Liga',
    'L1':  'Bundesliga',
    'IT1': 'Serie A',
    'FR1': 'Ligue 1',
}

IMPORT_SEASONS = {
    '2012': '2012/13',
    '2013': '2013/14',
    '2014': '2014/15',
    '2015': '2015/16',
    '2016': '2016/17',
    '2017': '2017/18',
    '2018': '2018/19',
    '2019': '2019/20',
    '2020': '2020/21',
    '2021': '2021/22',
    '2022': '2022/23',
    '2023': '2023/24',
    '2024': '2024/25',
}

TEAM_NAMES = {
'RasenBallsport Leipzig':              'RB Leipzig',
'FC Bayern München':                   'Bayern Munich',
'Bayer 04 Leverkusen':                 'Bayer Leverkusen',
'VfL Wolfsburg':                       'Wolfsburg',
'Sport-Club Freiburg':                 'Freiburg',
'TSG 1899 Hoffenheim':                 'Hoffenheim',
'1. FC Union Berlin':                  'Union Berlin',
'1. FSV Mainz 05':                    'Mainz 05',
'VfB Stuttgart':                       'Stuttgart',
'SV Werder Bremen':                    'Werder Bremen',
'Borussia Mönchengladbach':            'Gladbach',
'FC Augsburg':                         'Augsburg',
'FC Schalke 04':                       'Schalke 04',
'Fútbol Club Barcelona':               'Barcelona',
'Real Madrid Club de Fútbol':          'Real Madrid',
'Club Atlético de Madrid':             'Atlético Madrid',
'Real Betis Balompié':                 'Real Betis',
'Real Sociedad de Fútbol':             'Real Sociedad',
'Villarreal Club de Fútbol':           'Villarreal',
'Sevilla Fútbol Club':                 'Sevilla',
'Valencia Club de Fútbol':             'Valencia',
'Rayo Vallecano de Madrid':            'Rayo Vallecano',
'Getafe Club de Fútbol':               'Getafe',
'RC Celta de Vigo':                    'Celta Vigo',
'Deportivo Alavés':                    'Alavés',
'RCD Mallorca':                        'Mallorca',
'RCD Espanyol de Barcelona':           'Espanyol',
'Girona Fútbol Club':                  'Girona',
'UD Las Palmas':                       'Las Palmas',
'Real Valladolid Club de Fútbol':      'Valladolid',
'Cádiz Club de Fútbol':               'Cádiz',
'Football Club Internazionale Milano': 'Inter Milan',
'Associazione Calcio Milan':           'AC Milan',
'Juventus Football Club':              'Juventus',
'Società Sportiva Lazio':              'Lazio',
'Associazione Sportiva Roma':          'AS Roma',
'Atalanta Bergamasca Calcio':          'Atalanta',
'ACF Fiorentina':                      'Fiorentina',
'Torino Football Club':                'Torino',
'Genoa Cricket and Football Club':     'Genoa',
'Bologna Football Club 1909':          'Bologna',
'Società Sportiva Calcio Napoli':      'Napoli',
'Udinese Calcio':                      'Udinese',
'Hellas Verona Football Club':         'Hellas Verona',
'Cagliari Calcio':                     'Cagliari',
'Empoli Football Club':                'Empoli',
'Unione Calcio Sampdoria':             'Sampdoria',
'Venezia Football Club':               'Venezia',
'Paris Saint-Germain Football Club':   'PSG',
'Olympique de Marseille':              'Marseille',
'Olympique Lyonnais':                  'Lyon',
'AS Monaco Football Club':             'Monaco',
'Lille Olympique Sporting Club':       'Lille',
'Stade Rennais Football Club':         'Rennes',
'Montpellier Hérault Sport Club':      'Montpellier',
'Stade de Reims':                      'Reims',
'Stade Brestois 29':                   'Brest',
'RC Strasbourg Alsace':                'Strasbourg',
'Toulouse Football Club':              'Toulouse',
'Havre Athletic Club':                 'Le Havre',
'Angers SCO':                          'Angers',
'Clermont Foot 63':                    'Clermont',
'Manchester City Football Club':       'Manchester City',
'Arsenal Football Club':               'Arsenal',
'Liverpool Football Club':             'Liverpool',
'Chelsea Football Club':               'Chelsea',
'Tottenham Hotspur Football Club':     'Tottenham',
'Manchester United Football Club':     'Manchester United',
'Newcastle United Football Club':      'Newcastle',
'West Ham United Football Club':       'West Ham',
'Aston Villa Football Club':           'Aston Villa',
'Brighton & Hove Albion Football Club':'Brighton',
'Wolverhampton Wanderers Football Club':'Wolves',
'Crystal Palace Football Club':        'Crystal Palace',
'Everton Football Club':               'Everton',
'Nottingham Forest Football Club':     'Nottingham Forest',
'Leicester City Football Club':        'Leicester City',
'AFC Bournemouth':                     'Bournemouth',
'Luton Town Football Club':            'Luton Town',
'Burnley Football Club':               'Burnley',
'Sheffield United Football Club':      'Sheffield United',
'Brentford Football Club':             'Brentford',
'Fulham Football Club':                'Fulham',
'Southampton Football Club':           'Southampton',
'Leeds United Football Club':          'Leeds United',
'Watford Football Club':               'Watford',
'Norwich City Football Club':          'Norwich City',
    
'1. Fußball- und Sportverein Mainz 05':     'Mainz 05',
'1. Fußball-Club Köln':                     'Köln',
'1. Fußballclub Heidenheim 1846':           'Heidenheim',
'1.FC Nuremberg':                           'Nürnberg',
'Fußball-Club Augsburg 1907':               'Augsburg',
'Fußball-Club St. Pauli von 1910':          'St. Pauli',
'Verein für Bewegungsspiele Stuttgart 1893':'Stuttgart',
'Verein für Leibesübungen Wolfsburg':       'Wolfsburg',
'Hamburger Sport Verein':                   'Hamburg',
'Arminia Bielefeld':                        'Bielefeld',
'SC Paderborn 07':                          'Paderborn',
'Fortuna Düsseldorf':                       'Düsseldorf',
'SV Darmstadt 98':                          'Darmstadt 98',
'SpVgg Greuther Fürth':                     'Greuther Fürth',
'FC Ingolstadt 04':                         'Ingolstadt',
'1. FC Nürnberg':                           'Nürnberg',
'VfL Bochum 1848':                          'Bochum',
'VfL Bochum':                               'Bochum',
'Karlsruher SC':                            'Karlsruhe',

'RCD Espanyol de Barcelona':                'Espanyol',
'Deportivo Alavés S. A. D.':               'Alavés',
'Levante Unión Deportiva S.A.D.':          'Levante',
'Real Club Celta de Vigo S. A. D.':        'Celta Vigo',
'Elche Club de Fútbol S.A.D.':             'Elche',
'Club Atlético de Madrid S.A.D.':          'Atlético Madrid',
'Granada Club de Fútbol':                  'Granada CF',
'Granada CF':                               'Granada CF',
'SD Eibar':                                 'Eibar',
'SD Huesca':                                'Huesca',
'CD Leganés':                               'Leganés',
'Córdoba CF':                               'Córdoba',
'Real Zaragoza':                            'Real Zaragoza',
'Deportivo de La Coruña':                   'Deportivo',
'Cádiz CF':                                 'Cádiz',
'Sporting Gijón':                           'Sporting Gijón',
'UD Almería':                               'Almería',
'Málaga CF':                                'Málaga',
'Real Valladolid CF':                       'Valladolid',
'Osasuna':                                  'Osasuna',
'Club Atlético Osasuna':                    'Osasuna',

'Unione Sportiva Sassuolo Calcio':          'Sassuolo',
'Unione Sportiva Cremonese S.p.A.':        'Cremonese',
'US Salernitana 1919':                      'Salernitana',
'UC Sampdoria':                             'Sampdoria',
'Verona Hellas Football Club':              'Hellas Verona',
'Delfino Pescara 1936':                     'Pescara',
'Spezia Calcio':                            'Spezia',
'Frosinone Calcio':                         'Frosinone',
'Benevento Calcio':                         'Benevento',
'Brescia Calcio':                           'Brescia',
'FC Crotone':                               'Crotone',
'Chievo Verona':                            'Chievo',
'US Livorno 1915':                          'Livorno',
'Siena FC':                                 'Siena',
'Catania FC':                               'Catania',
'Cesena FC':                                'Cesena',
'Palermo FC':                               'Palermo',
'SPAL':                                     'SPAL',
'AC Carpi':                                 'Carpi',
'Pisa Sporting Club':                       'Pisa',
'Calcio Como':                              'Como',
'Parma Calcio 1913':                        'Parma',

'Football Club Lorient-Bretagne Sud':       'Lorient',
'Association de la Jeunesse auxerroise':    'Auxerre',
'AS Saint-Étienne':                         'Saint-Étienne',
'FC Girondins Bordeaux':                    'Bordeaux',
'AS Nancy-Lorraine':                        'Nancy',
'Dijon FCO':                                'Dijon',
'EA Guingamp':                              'Guingamp',
'ESTAC Troyes':                             'Troyes',
'FC Sochaux-Montbéliard':                  'Sochaux',
'GFC Ajaccio':                              'Ajaccio',
'AC Ajaccio':                               'Ajaccio',
'Nîmes Olympique':                          'Nîmes',
'SM Caen':                                  'Caen',
'Valenciennes FC':                          'Valenciennes',
'Thonon Évian Grand Genève FC':            'Évian',
'Amiens SC':                                'Amiens',
'SC Bastia':                                'Bastia',
'Clermont Foot 63':                         'Clermont',
'Stade Malherbe Caen':                      'Caen',
'Football Club de Metz':                    'Metz',

'Leeds United Association Football Club':   'Leeds United',
'Sunderland Association Football Club':     'Sunderland',
'Watford Football Club':                    'Watford',
'Watford FC':                               'Watford',
'West Bromwich Albion Football Club':       'West Brom',
'West Bromwich Albion':                     'West Brom',
'Huddersfield Town Association Football Club': 'Huddersfield',
'Huddersfield Town':                        'Huddersfield',
'Swansea City Association Football Club':   'Swansea',
'Swansea City':                             'Swansea',
'Hull City Association Football Club':      'Hull City',
'Hull City':                                'Hull City',
'Middlesbrough Football Club':              'Middlesbrough',
'Middlesbrough FC':                         'Middlesbrough',
'Stoke City Football Club':                 'Stoke City',
'Stoke City':                               'Stoke City',
'Reading Football Club':                    'Reading',
'Reading FC':                               'Reading',
'Wigan Athletic Football Club':             'Wigan',
'Wigan Athletic':                           'Wigan',
'Cardiff City Football Club':               'Cardiff',
'Cardiff City':                             'Cardiff',
'Norwich City Football Club':               'Norwich City',
'Burnley Football Club':                    'Burnley',
'Sheffield United Football Club':           'Sheffield United',
'Luton Town Football Club':                 'Luton Town',
'Ipswich Town Football Club':               'Ipswich Town',

'Futbol Club Barcelona':                              'Barcelona',
'Reial Club Deportiu Espanyol de Barcelona S.A.D.':  'Espanyol',
'Reial Club Deportiu Espanyol de Barcelona':          'Espanyol',
'Club Atletico de Madrid':                            'Atlético Madrid',
'Real Club Deportivo de La Coruña':                   'Deportivo',

'Fußball-Club Bayern München':             'Bayern Munich',
'FC Bayern München':                        'Bayern Munich',
'Bayer 04 Leverkusen Fußball GmbH':        'Bayer Leverkusen',
'Bayer 04 Leverkusen Fußball':             'Bayer Leverkusen',
'Bayer 04 Leverkusen':                     'Bayer Leverkusen',
'Borussia Dortmund GmbH & Co. KGaA':      'Borussia Dortmund',
'Borussia VfL 1900 Mönchengladbach':       'Mönchengladbach',
'Sport-Club Freiburg':                     'Freiburg',
'TSG 1899 Hoffenheim Fußball-Spielbetriebs GmbH': 'Hoffenheim',
'Rasenballsport Leipzig':                  'RB Leipzig',
'1. FSV Mainz 05':                         'Mainz 05',
'Eintracht Frankfurt Fußball AG':          'Eintracht Frankfurt',
'VfL Wolfsburg-Fußball GmbH':             'Wolfsburg',
'Werder Bremen':                           'Werder Bremen',
'1. FC Union Berlin':                      'Union Berlin',

'Association Football Club Bournemouth':                              'Bournemouth',
'Association sportive de Monaco Football Club':                       'Monaco',
'Borussia Verein für Leibesübungen 1900 Mönchengladbach':            'Gladbach',
'Brighton and Hove Albion Football Club':                             'Brighton',
'Olympique Gymnaste Club Nice Côte d\'Azur':                         'Nice',
'Racing Club de Strasbourg Alsace':                                   'Strasbourg',
'Real Club Deportivo Mallorca':                                       'Mallorca',
'Real Club Deportivo Mallorca S.A.D.':                               'Mallorca',
'Sportverein Werder Bremen von 1899':                                 'Werder Bremen',
'Turn- und Sportgemeinschaft 1899 Hoffenheim Fußball-Spielbetriebs': 'Hoffenheim',
}


def clean_name(raw):
    name = raw.strip()
    if name in TEAM_NAMES:
        return TEAM_NAMES[name]
    stripped = _LEGAL_SUFFIX.sub('', name).strip()
    if stripped != name and stripped in TEAM_NAMES:
        return TEAM_NAMES[stripped]
    return stripped if stripped != name else name

def get_tm_logo(club_url):
    m = _re.search(r'/verein/(\d+)', club_url or '')
    if m:
        return f'https://tmssl.akamaized.net/images/wappen/head/{m.group(1)}.png'
    return None

class Command(BaseCommand):
    help = 'Import Transfermarkt CSV — all seasons, game-centric approach'

    def handle(self, *args, **kwargs):
        DATA_DIR = 'data'

        self.stdout.write('Clearing old data...')
        Match.objects.all().delete()
        Player.objects.all().delete()
        Team.objects.all().delete()

        self.stdout.write('\nStep 1/4 — Loading club info...')
        clubs_info = {}

        with open(os.path.join(DATA_DIR, 'clubs.csv'), encoding='utf-8') as f:
            for row in csv.DictReader(f):
                clubs_info[row['club_id'].strip()] = {
                    'name':     clean_name(row.get('name', '')),
                    'logo_url': get_tm_logo(row.get('url', '')),
                }

        self.stdout.write(f'  ✓ {len(clubs_info)} clubs loaded into memory')

        self.stdout.write('\nStep 2/4 — Processing games (all seasons)...')

        team_map    = defaultdict(dict)
        stats       = defaultdict(lambda: defaultdict(
            lambda: {'wins': 0, 'draws': 0, 'losses': 0, 'gf': 0, 'ga': 0}
        ))
        total_matches = 0

        with open(os.path.join(DATA_DIR, 'games.csv'), encoding='utf-8') as f:
            for row in csv.DictReader(f):
                comp_id = row.get('competition_id', '').strip()
                season  = str(row.get('season', '')).strip()

                if comp_id not in TOP_5_LEAGUES:
                    continue
                if season not in IMPORT_SEASONS:
                    continue

                display_season = IMPORT_SEASONS[season]
                league         = TOP_5_LEAGUES[comp_id]
                home_id        = row.get('home_club_id', '').strip()
                away_id        = row.get('away_club_id', '').strip()

                if home_id not in clubs_info or away_id not in clubs_info:
                    continue

                try:
                    home_goals = int(row.get('home_club_goals', 0) or 0)
                    away_goals = int(row.get('away_club_goals', 0) or 0)
                    match_date = datetime.strptime(row['date'].strip(), '%Y-%m-%d').date()
                except (ValueError, KeyError):
                    continue

                for club_id in (home_id, away_id):
                    if display_season not in team_map[club_id]:
                        team_map[club_id][display_season] = Team.objects.create(
                            name=clubs_info[club_id]['name'],
                            league=league,
                            season=display_season,
                            logo_url=clubs_info[club_id].get('logo_url'),
                        )

                home_team = team_map[home_id][display_season]
                away_team = team_map[away_id][display_season]

                Match.objects.create(
                    home_team=home_team,
                    away_team=away_team,
                    home_score=home_goals,
                    away_score=away_goals,
                    match_date=match_date,
                    season=display_season,
                    status='ft',
                )
                total_matches += 1

                key = display_season
                stats[home_id][key]['gf'] += home_goals
                stats[home_id][key]['ga'] += away_goals
                stats[away_id][key]['gf'] += away_goals
                stats[away_id][key]['ga'] += home_goals

                if home_goals > away_goals:
                    stats[home_id][key]['wins']   += 1
                    stats[away_id][key]['losses'] += 1
                elif away_goals > home_goals:
                    stats[away_id][key]['wins']   += 1
                    stats[home_id][key]['losses'] += 1
                else:
                    stats[home_id][key]['draws'] += 1
                    stats[away_id][key]['draws'] += 1

        for club_id, season_teams in team_map.items():
            for display_season, team in season_teams.items():
                s = stats[club_id][display_season]
                team.wins          = s['wins']
                team.draws         = s['draws']
                team.losses        = s['losses']
                team.goals_for     = s['gf']
                team.goals_against = s['ga']
                team.points        = s['wins'] * 3 + s['draws']
                team.save()

        total_teams = sum(len(v) for v in team_map.values())
        self.stdout.write(f'  ✓ {total_teams} team-season records, {total_matches} matches')

        self.stdout.write('\nStep 3/4 — Loading player info...')
        players_info = {}
        with open(os.path.join(DATA_DIR, 'players.csv'), encoding='utf-8') as f:
            for row in csv.DictReader(f):
                pid  = row['player_id'].strip()
                name = row.get('name', '').strip()
                if not name:
                    name = f"{row.get('first_name','').strip()} {row.get('last_name','').strip()}".strip()
                age = None
                dob = row.get('date_of_birth', '').strip()
                if dob:
                    try:
                        age = 2025 - int(dob[:4])
                    except (ValueError, IndexError):
                        pass
                players_info[pid] = {
                    'name':        name,
                    'position':    row.get('position', '').strip() or row.get('sub_position', '').strip() or 'Unknown',
                    'nationality': row.get('country_of_citizenship', '').strip(),
                    'age':         age,
                    'photo_url':   row.get('image_url', '').strip() or None,
                }
        self.stdout.write(f'  ✓ {len(players_info)} players loaded into memory')

        self.stdout.write('\nStep 4/4 — Building season rosters from appearances...')

        game_season = {}
        with open(os.path.join(DATA_DIR, 'games.csv'), encoding='utf-8') as f:
            for row in csv.DictReader(f):
                season  = str(row.get('season', '')).strip()
                comp_id = row.get('competition_id', '').strip()
                gid     = row.get('game_id', '').strip()
                if season in IMPORT_SEASONS and comp_id in TOP_5_LEAGUES:
                    game_season[gid] = IMPORT_SEASONS[season]

        agg = defaultdict(lambda: defaultdict(lambda: defaultdict(
            lambda: {'goals': 0, 'assists': 0, 'apps': 0}
        )))
        with open(os.path.join(DATA_DIR, 'appearances.csv'), encoding='utf-8') as f:
            for row in csv.DictReader(f):
                pid     = row.get('player_id', '').strip()
                club_id = row.get('player_club_id', '').strip()
                gid     = row.get('game_id', '').strip()
                if pid not in players_info or club_id not in team_map:
                    continue
                season = game_season.get(gid)
                if not season or season not in team_map[club_id]:
                    continue
                try:
                    agg[pid][club_id][season]['goals']   += int(row.get('goals',   0) or 0)
                    agg[pid][club_id][season]['assists']  += int(row.get('assists', 0) or 0)
                    agg[pid][club_id][season]['apps']     += 1
                except ValueError:
                    pass

        player_count = 0
        for pid, clubs in agg.items():
            info = players_info[pid]
            for club_id, seasons in clubs.items():
                for season, s in seasons.items():
                    if club_id not in team_map or season not in team_map[club_id]:
                        continue
                    Player.objects.create(
                        name=info['name'],
                        team=team_map[club_id][season],
                        position=info['position'],
                        nationality=info['nationality'],
                        age=info['age'],
                        photo_url=info['photo_url'],
                        goals=s['goals'],
                        assists=s['assists'],
                        appearances=s['apps'],
                    )
                    player_count += 1

        self.stdout.write(f'  ✓ {player_count} player-season records created')
        self.stdout.write(self.style.SUCCESS('\n✓ Import complete — all seasons loaded!'))