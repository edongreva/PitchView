from django.shortcuts import render, get_object_or_404, redirect
from .models import Team, Player, Match
from itertools import groupby
from operator import attrgetter

def home(request):
    return render(request, 'matches/home.html')

def standings(request):
    leagues        = ['Premier League', 'La Liga', 'Bundesliga', 'Serie A', 'Ligue 1']
    seasons        = list(Team.objects.values_list('season', flat=True).distinct().order_by('-season'))
    default_season = seasons[0] if seasons else '2024/25'
    selected_league = request.GET.get('league', 'Premier League')
    selected_season = request.GET.get('season', default_season)
    teams          = list(Team.objects.filter(league=selected_league, season=selected_season).order_by('-points', '-goals_for'))
    total          = len(teams)

    UCL_SPOTS = {'Premier League': 4, 'La Liga': 4, 'Bundesliga': 4, 'Serie A': 4, 'Ligue 1': 3}
    EL_SPOTS  = {'Premier League': 2, 'La Liga': 2, 'Bundesliga': 2, 'Serie A': 2, 'Ligue 1': 2}

    ucl_end       = UCL_SPOTS.get(selected_league, 4)
    el_end        = ucl_end + EL_SPOTS.get(selected_league, 2)
    is_bundesliga = selected_league == 'Bundesliga'

    for i, team in enumerate(teams, 1):
        if i <= ucl_end:
            team.zone = 'ucl'
        elif i <= el_end:
            team.zone = 'uel'
        elif total and is_bundesliga and i == total - 2:
            team.zone = 'playoff'
        elif total and i >= (total - 1 if is_bundesliga else total - 2):
            team.zone = 'rel'

    return render(request, 'matches/standings.html', {
        'teams':           teams,
        'leagues':         leagues,
        'selected_league': selected_league,
        'selected_season': selected_season,
        'seasons':         seasons,
    })

def fixtures(request):
    from itertools import groupby
    from operator  import attrgetter

    seasons         = list(Match.objects.values_list('season', flat=True).distinct().order_by('-season'))
    default_season  = seasons[0] if seasons else '2024/25'
    selected_season = request.GET.get('season', default_season)

    matches = (Match.objects
               .filter(season=selected_season)
               .select_related('home_team', 'away_team')
               .order_by('-match_date'))

    grouped_matches = [
        {'date': date, 'matches': list(ms)}
        for date, ms in groupby(matches, attrgetter('match_date'))
    ]

    return render(request, 'matches/fixtures.html', {
        'grouped_matches': grouped_matches,
        'selected_season': selected_season,
        'seasons':         seasons,
    })

def teams(request):
    leagues = ['Premier League', 'La Liga', 'Bundesliga', 'Serie A', 'Ligue 1']
    seasons = list(Team.objects.values_list('season', flat=True).distinct().order_by('-season'))
    selected_league = request.GET.get('league', 'Premier League')
    selected_season = request.GET.get('season', seasons[0] if seasons else '2025/26')

    team_list = Team.objects.filter(
        league=selected_league,
        season=selected_season
    ).order_by('name')

    return render(request, 'matches/teams.html', {
        'team_list':       team_list,
        'leagues':         leagues,
        'seasons':         seasons,
        'selected_league': selected_league,
        'selected_season': selected_season,
    })
    
def team_detail(request, team_id):
    try:
        team = Team.objects.get(id=team_id)
    except Team.DoesNotExist:
        return redirect('home')

    all_seasons = list(
        Team.objects.filter(name__iexact=team.name, league=team.league)
        .order_by('-season')
        .values_list('id', 'season')
    )

    players = team.players.all().order_by('-goals')
    roster_note = None

    if not players.exists():
        fallback = (Team.objects
                    .filter(name__iexact=team.name, league=team.league)
                    .exclude(id=team.id)
                    .filter(players__isnull=False)
                    .order_by('-season')
                    .first())
        if fallback:
            players = fallback.players.all().order_by('-goals')
            roster_note = fallback.season

    recent_matches = Match.objects.filter(
        home_team=team
    ).union(
        Match.objects.filter(away_team=team)
    ).order_by('-match_date')[:5]

    played = team.wins + team.draws + team.losses
    return render(request, 'matches/team_detail.html', {
        'team':           team,
        'players':        players,
        'recent_matches': recent_matches,
        'played':         played,
        'all_seasons':    all_seasons,
        'roster_note':    roster_note,
    })

def players(request):
    seen = set()
    player_list = []
    for p in Player.objects.select_related('team').order_by('name', '-goals'):
        key = p.name.lower()
        if key not in seen:
            seen.add(key)
            player_list.append(p)
    player_list.sort(key=lambda p: -p.goals)

    positions = (Player.objects
                 .exclude(position__in=['Missing', 'Unknown', ''])
                 .values_list('position', flat=True)
                 .distinct()
                 .order_by('position'))
    return render(request, 'matches/players.html', {
        'player_list': player_list,
        'positions':   positions,
    })
    
def player_detail(request, player_id):
    player = get_object_or_404(Player, id=player_id)

    all_seasons = list(
        Player.objects.filter(name__iexact=player.name)
        .select_related('team')
        .order_by('-team__season')
        .values_list('id', 'team__season', 'team__name')
    )

    goals_per_game     = round(player.goals / player.appearances, 2) if player.appearances > 0 else 0
    assists_per_game   = round(player.assists / player.appearances, 2) if player.appearances > 0 else 0
    goal_contributions = player.goals + player.assists

    goals_bar         = min(int(goals_per_game * 100), 100)
    assists_bar       = min(int(assists_per_game * 100), 100)
    contributions_bar = min(int((goal_contributions / 30) * 100), 100)

    return render(request, 'matches/player_detail.html', {
        'player':             player,
        'all_seasons':        all_seasons,
        'goals_per_game':     goals_per_game,
        'assists_per_game':   assists_per_game,
        'goal_contributions': goal_contributions,
        'goals_bar':          goals_bar,
        'assists_bar':        assists_bar,
        'contributions_bar':  contributions_bar,
    })
    
def search(request):
    query = request.GET.get('q', '').strip()
    teams   = []
    players = []
    if query:
        seen_names = []
        for team in Team.objects.filter(name__icontains=query).order_by('-season'):
            n = team.name.lower()
            if not any(n in s or s in n for s in seen_names):
                seen_names.append(n)
                teams.append(team)
        players = Player.objects.filter(name__icontains=query).select_related('team').order_by('name')
    return render(request, 'matches/search.html', {
        'query': query, 'teams': teams, 'players': players,
    })

def search_autocomplete(request):
    from django.http import JsonResponse
    q = request.GET.get('q', '').strip()
    results = []
    if len(q) >= 2:
        seen = set()
        for team in Team.objects.filter(name__icontains=q).order_by('-season')[:20]:
            if team.name not in seen:
                seen.add(team.name)
                results.append({'type': 'team', 'label': team.name, 'url': f'/teams/{team.pk}/'})
        for p in Player.objects.filter(name__icontains=q).select_related('team')[:5]:
            results.append({'type': 'player', 'label': p.name, 'sub': p.team.name if p.team else '', 'url': f'/players/{p.pk}/'})
    return JsonResponse({'results': results[:10]})
    
def team_by_name(request):
    name = request.GET.get('name', '').strip()
    team = Team.objects.filter(name__iexact=name).order_by('-season').first()
    if not team:
        team = Team.objects.filter(name__icontains=name).order_by('-season').first()
    if not team and ' ' in name:
        first_word = name.split()[0]
        if len(first_word) > 4:
            team = Team.objects.filter(name__istartswith=first_word).order_by('-season').first()
    if team:
        return redirect('team_detail', team_id=team.id)
    return redirect('teams')