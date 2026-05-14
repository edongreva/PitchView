import requests
import time
from django.core.management.base import BaseCommand
from matches.models import Team, Player

API_KEY  = 'de57f609e1b414f013dac3e9489d73fc'
BASE_URL = 'https://v3.football.api-sports.io'
HEADERS  = {'x-apisports-key': API_KEY}

LEAGUES = {
    39:  'Premier League',
    140: 'La Liga',
    78:  'Bundesliga',
    135: 'Serie A',
    61:  'Ligue 1',
}

FETCH_SEASONS    = [2020, 2021, 2022, 2023, 2024]
PLAYER_SEASON    = 2024

MANUAL_OVERRIDES = {
    '1. fußball- und sportverein mainz 05':    'mainz 05',
    '1. fußball-club köln':                    'fc köln',
    '1. fußballclub heidenheim 1846':          'heidenheim',
    'fußball-club augsburg 1907':              'augsburg',
    'fußball-club st. pauli von 1910':         'st. pauli',
    'verein für bewegungsspiele stuttgart 1893':'stuttgart',
    'verein für leibesübungen wolfsburg':       'wolfsburg',
    'hamburger sport verein':                  'hamburg',
    'hannover 96':                             'hannover 96',
    'hertha bsc':                              'hertha bsc',
    'arminia bielefeld':                       'bielefeld',
    'sc paderborn 07':                         'paderborn',
    'fortuna düsseldorf':                      'düsseldorf',
    'sv darmstadt 98':                         'darmstadt 98',
    'spvgg greuther fürth':                    'greuther fürth',
    'fc ingolstadt 04':                        'ingolstadt',
    'schalke 04':                              'schalke 04',

    'club atlético de madrid s.a.d.':          'atletico madrid',
    'deportivo alavés s. a. d.':               'alaves',
    'elche club de fútbol s.a.d.':             'elche',
    'levante unión deportiva s.a.d.':          'levante',
    'real club celta de vigo s. a. d.':        'celta vigo',
    'granada cf':                              'granada',
    'sd eibar':                                'eibar',
    'sd huesca':                               'huesca',
    'cd leganés':                              'leganes',
    'córdoba cf':                              'cordoba',
    'real zaragoza':                           'zaragoza',
    'deportivo de la coruña':                  'deportivo',
    'cádiz cf':                                'cadiz',
    'sporting gijón':                          'sporting gijon',
    'ud almería':                              'almeria',
    'málaga cf':                               'malaga',

    'unione sportiva sassuolo calcio':         'sassuolo',
    'unione sportiva cremonese s.p.a.':        'cremonese',
    'us salernitana 1919':                     'salernitana',
    'uc sampdoria':                            'sampdoria',
    'verona hellas football club':             'hellas verona',
    'fc crotone':                              'crotone',
    'frosinone calcio':                        'frosinone',
    'benevento calcio':                        'benevento',
    'brescia calcio':                          'brescia',
    'delfino pescara 1936':                    'pescara',
    'spezia calcio':                           'spezia',
    'spal':                                    'spal',
    'ac carpi':                                'carpi',
    'us livorno 1915':                         'livorno',
    'siena fc':                                'siena',
    'catania fc':                              'catania',
    'cesena fc':                               'cesena',
    'chievo verona':                           'chievo',
    'palermo fc':                              'palermo',

    'football club lorient-bretagne sud':      'lorient',
    'association de la jeunesse auxerroise':   'auxerre',
    'psg':                                     'paris saint-germain',
    'sc bastia':                               'bastia',
    'as nancy-lorraine':                       'nancy',
    'dijon fco':                               'dijon',
    'ea guingamp':                             'guingamp',
    'estac troyes':                            'troyes',
    'fc sochaux-montbéliard':                  'sochaux',
    'fc girondins bordeaux':                   'bordeaux',
    'gfc ajaccio':                             'ajaccio',
    'ac ajaccio':                              'ajaccio',
    'nîmes olympique':                         'nimes',
    'sm caen':                                 'caen',
    'valenciennes fc':                         'valenciennes',
    'thonon évian grand genève fc':            'evian thonon gaillard',
    'as saint-étienne':                        'saint-etienne',
    'amiens sc':                               'amiens',
    'clermont':                                'clermont foot',

    'leeds united association football club':  'leeds',
    'sunderland association football club':    'sunderland',
    'burnley':                                 'burnley',
    'luton town':                              'luton town',
    'sheffield united':                        'sheffield united',
    'norwich city':                            'norwich',
    'west bromwich albion':                    'west brom',
    'huddersfield town':                       'huddersfield',
    'swansea city':                            'swansea',
    'hull city':                               'hull city',
    'middlesbrough fc':                        'middlesbrough',
    'stoke city':                              'stoke city',
    'reading fc':                              'reading',
    'wigan athletic':                          'wigan',
    'cardiff city':                            'cardiff',
    'watford fc':                              'watford',
    '1.fc nuremberg':                          'nurnberg',
}


def api_get(endpoint, params=None):
    r = requests.get(f'{BASE_URL}{endpoint}', headers=HEADERS, params=params)
    time.sleep(0.6)
    if r.status_code == 200:
        return r.json().get('response', [])
    return []


def find_logo(db_name, api_teams):
    key = db_name.lower().strip()

    if key in MANUAL_OVERRIDES:
        target = MANUAL_OVERRIDES[key]
        if target in api_teams:
            return api_teams[target]

    if key in api_teams:
        return api_teams[key]

    #    (e.g. "burnley" inside "burnley fc")
    for api_name, logo in api_teams.items():
        if key in api_name and len(key) >= 6:
            return logo

    words = [w for w in key.split() if len(w) >= 6]
    if words:
        for api_name, logo in api_teams.items():
            if api_name.startswith(words[0]):
                return logo

    return None


class Command(BaseCommand):
    help = 'Fetch team logos and player photos from API-Football'

    def handle(self, *args, **kwargs):
        requests_used = 0

        self.stdout.write('\nFetching team data from multiple seasons...')
        api_teams = {}

        for season in FETCH_SEASONS:
            for league_id, league_name in LEAGUES.items():
                results = api_get('/teams', {'league': league_id, 'season': season})
                requests_used += 1
                for item in results:
                    name = item['team']['name'].lower()
                    if name not in api_teams:
                        api_teams[name] = item['team']['logo']

        self.stdout.write(f'  ✓ {len(api_teams)} unique teams loaded from API')

        updated = 0
        missing = []
        for db_name in Team.objects.values_list('name', flat=True).distinct():
            logo = find_logo(db_name, api_teams)
            if logo:
                Team.objects.filter(name=db_name).update(logo_url=logo)
                updated += 1
            else:
                missing.append(db_name)

        self.stdout.write(f'  ✓ {updated} teams matched')
        if missing:
            self.stdout.write(f'\n  ⚠ Still unmatched ({len(missing)}):')
            for n in sorted(missing):
                self.stdout.write(f'    - {n}')

        self.stdout.write('\nFetching player photos...')
        api_players = {}

        for league_id, league_name in LEAGUES.items():
            if requests_used >= 85:
                self.stdout.write('  ⚠ Near daily limit — stopping player fetch')
                break
            self.stdout.write(f'  {league_name}...')
            page = 1
            while requests_used < 85:
                results = api_get('/players', {
                    'league': league_id,
                    'season': PLAYER_SEASON,
                    'page':   page,
                })
                requests_used += 1
                if not results:
                    break
                for item in results:
                    p = item['player']
                    api_players[p['name'].lower()] = p['photo']
                page += 1

        updated_photos = 0
        for player in Player.objects.filter(photo_url=None):
            photo = api_players.get(player.name.lower())
            if photo:
                player.photo_url = photo
                player.save(update_fields=['photo_url'])
                updated_photos += 1

        self.stdout.write(f'  ✓ {updated_photos} player photos saved')
        self.stdout.write(self.style.SUCCESS(f'\n✓ Done! ({requests_used} API requests used)'))