import time
import re as _re
import requests
from django.core.management.base import BaseCommand
from matches.models import Team, Match, Player
from datetime import datetime

API_KEY = '75e0a4c5af5f48ecab0189db663662e8'

LEAGUE_IDS = {
    2021: 'Premier League',
    2014: 'La Liga',
    2002: 'Bundesliga',
    2019: 'Serie A',
    2015: 'Ligue 1',
}

SEASONS_TO_SYNC = {
    '2025': '2025/26',
}

HEADERS = {'X-Auth-Token': API_KEY}

POSITION_MAP = {
    'Goalkeeper': 'Goalkeeper',
    'Defence':    'Defender',
    'Midfield':   'Midfield',
    'Offence':    'Attack',
}

FDO_SHORTCUTS = {
    'man city':             'Manchester City',
    'man united':           'Manchester United',
    'spurs':                'Tottenham',
    'newcastle utd':        'Newcastle',
    'notts forest':         'Nottingham Forest',
    'wolverhampton':        'Wolves',
    'brighton hove':        'Brighton',
    'brighton & hove':      'Brighton',
    'fc bayern':            'Bayern Munich',
    'bayern':               'Bayern Munich',
    'hsv':                  'Hamburg',
    "m'gladbach":           'Gladbach',
    'borussia m\'gladbach': 'Gladbach',
    'dortmund':             'Borussia Dortmund',
    'leverkusen':           'Bayer Leverkusen',
    'gladbach':             'Gladbach',
    'mainz':                'Mainz 05',
    '1. fc köln':           'Köln',
    '1. fußballclub union berlin': 'Union Berlin',
    '1. fc union berlin':   'Union Berlin',
    'union berlin':         'Union Berlin',
    'barça':                'Barcelona',
    'athletic club bilbao': 'Athletic Club',
    'athletic bilbao':      'Athletic Club',
    'athletic club':        'Athletic Club',
    'inter':                'Inter Milan',
    'como 1907':            'Como',
    'stade rennais':        'Rennes',
    'olympique lyonnais':   'Lyon',
    'olympique lyon':       'Lyon',
    'angers sco':           'Angers',
    'fc metz':              'Metz',
    'stade brestois 29':    'Brest',
    'stade brestois':       'Brest',
    'racing club de lens':  'Lens',
    'rc lens':              'Lens',
    'paris fc':             'Paris FC',
}

_FC_SUFFIX = _re.compile(r'\s+(F\.?C\.?|A\.?F\.?C\.?)$', _re.IGNORECASE)
_FC_PREFIX = _re.compile(r'^(F\.?C\.?|A\.?F\.?C\.?)\s+', _re.IGNORECASE)


def resolve_canonical_name(short_name, full_name, league_name):
    prev = {}
    for t in Team.objects.filter(league=league_name).order_by('season'):
        prev[t.name.lower()] = t.name

    if short_name.lower() in prev:
        return prev[short_name.lower()]

    shortcut = FDO_SHORTCUTS.get(short_name.lower())
    if shortcut:
        if shortcut.lower() in prev:
            return prev[shortcut.lower()]
        return shortcut 

    if full_name.lower() in prev:
        return prev[full_name.lower()]

    stripped = _FC_SUFFIX.sub('', full_name).strip()
    if stripped.lower() in prev:
        return prev[stripped.lower()]

    stripped = _FC_PREFIX.sub('', full_name).strip()
    if stripped.lower() in prev:
        return prev[stripped.lower()]

    stripped = _FC_PREFIX.sub('', short_name).strip()
    if stripped.lower() in prev:
        return prev[stripped.lower()]

    api_words = {w.lower() for w in (short_name + ' ' + full_name).split() if len(w) >= 4}
    best, best_score = None, 0
    for stored_lower, stored in prev.items():
        stored_words = {w for w in stored_lower.split() if len(w) >= 4}
        overlap = len(api_words & stored_words)
        if overlap >= 2 and overlap > best_score:
            best_score, best = overlap, stored

    if best:
        return best

    return short_name


def api_get(url):
    r = requests.get(url, headers=HEADERS)
    if r.status_code == 429:
        time.sleep(65)
        r = requests.get(url, headers=HEADERS)
    return r


def get_standings(competition_id, api_season):
    if api_season == '2025':
        url = f'https://api.football-data.org/v4/competitions/{competition_id}/standings'
    else:
        url = f'https://api.football-data.org/v4/competitions/{competition_id}/standings?season={api_season}'
    r = api_get(url)
    if r.status_code != 200:
        return []
    table = r.json()['standings'][0]['table']
    return [{
        'short_name':    entry['team'].get('shortName') or entry['team']['name'],
        'full_name':     entry['team']['name'],
        'team_id':       entry['team']['id'],
        'logo_url':      entry['team'].get('crest', ''),
        'wins':          entry['won'],
        'draws':         entry['draw'],
        'losses':        entry['lost'],
        'goals_for':     entry['goalsFor'],
        'goals_against': entry['goalsAgainst'],
        'points':        entry['points'],
    } for entry in table]


def fetch_squad(team_id, team_obj):
    r = api_get(f'https://api.football-data.org/v4/teams/{team_id}')
    if r.status_code != 200:
        return 0
    count = 0
    for p in r.json().get('squad', []):
        age = None
        dob = p.get('dateOfBirth', '')
        if dob:
            try:
                age = 2025 - int(dob[:4])
            except (ValueError, IndexError):
                pass
        position = POSITION_MAP.get(p.get('position', ''), p.get('position') or 'Unknown')
        Player.objects.create(
            name=p.get('name', 'Unknown'),
            team=team_obj,
            position=position,
            nationality=p.get('nationality', '') or '',
            age=age,
            photo_url=None,
            goals=0,
            assists=0,
            appearances=0,
        )
        count += 1
    return count


class Command(BaseCommand):
    help = 'Sync 2025/26 standings and fixtures from football-data.org'

    def handle(self, *args, **kwargs):
        STATUS_MAP = {
            'FINISHED':  'ft',
            'IN_PLAY':   'live',
            'TIMED':     'upcoming',
            'SCHEDULED': 'upcoming',
            'PAUSED':    'live',
        }

        self.stdout.write('Clearing synced season data...')
        for display_season in SEASONS_TO_SYNC.values():
            Team.objects.filter(season=display_season).delete()
            Match.objects.filter(season=display_season).delete()

        for api_season, display_season in SEASONS_TO_SYNC.items():
            self.stdout.write(f'\n── {display_season} ───────────────────────────')

            for comp_id, league_name in LEAGUE_IDS.items():
                self.stdout.write(f'  {league_name}...')

                standing_rows = get_standings(comp_id, api_season)
                if not standing_rows:
                    self.stdout.write(f'    ⚠ No standings returned — skipping')
                    time.sleep(7)
                    continue

                teams = {}
                new_teams = []

                for row in standing_rows:
                    canonical = resolve_canonical_name(
                        row['short_name'], row['full_name'], league_name
                    )

                    logo = row['logo_url']
                    if not logo:
                        prev_t = (Team.objects
                                  .filter(name=canonical, league=league_name)
                                  .exclude(logo_url='').exclude(logo_url=None)
                                  .order_by('-season').first())
                        if prev_t:
                            logo = prev_t.logo_url

                    team = Team.objects.create(
                        name=canonical,
                        league=league_name,
                        season=display_season,
                        logo_url=logo,
                        wins=row['wins'],
                        draws=row['draws'],
                        losses=row['losses'],
                        goals_for=row['goals_for'],
                        goals_against=row['goals_against'],
                        points=row['points'],
                    )
                    teams[row['short_name']] = team
                    teams[row['full_name']]  = team
                    teams[canonical]         = team

                    has_history = Player.objects.filter(
                        team__name__iexact=canonical,
                        team__league=league_name
                    ).exists()
                    if not has_history:
                        new_teams.append((row['team_id'], team, canonical))

                time.sleep(7)

                r = api_get(f'https://api.football-data.org/v4/competitions/{comp_id}/matches?season={api_season}')
                created = 0
                if r.status_code == 200:
                    for m in r.json().get('matches', []):
                        home_name = m['homeTeam'].get('shortName') or m['homeTeam']['name']
                        away_name = m['awayTeam'].get('shortName') or m['awayTeam']['name']
                        home = teams.get(home_name) or teams.get(m['homeTeam']['name'])
                        away = teams.get(away_name) or teams.get(m['awayTeam']['name'])
                        if not home or not away:
                            continue
                        try:
                            match_date = datetime.strptime(m['utcDate'][:10], '%Y-%m-%d').date()
                        except ValueError:
                            continue
                        status = STATUS_MAP.get(m['status'], 'upcoming')
                        Match.objects.create(
                            home_team=home,
                            away_team=away,
                            home_score=m['score']['fullTime']['home'] or 0,
                            away_score=m['score']['fullTime']['away'] or 0,
                            match_date=match_date,
                            season=display_season,
                            status=status,
                        )
                        created += 1

                self.stdout.write(f'    ✓ {len(standing_rows)} teams, {created} matches')

                if new_teams:
                    self.stdout.write(f'    Fetching squads for {len(new_teams)} new teams...')
                    for team_id, team_obj, canonical in new_teams:
                        time.sleep(7)
                        n = fetch_squad(team_id, team_obj)
                        if n:
                            self.stdout.write(f'      + {n} players: {canonical}')

                time.sleep(7)

        self.stdout.write(self.style.SUCCESS('\n✓ Sync complete!'))