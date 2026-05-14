from django.db import models

# Create your models here.
class Team(models.Model):
    name = models.CharField(max_length=100)
    league = models.CharField(max_length=100)
    season = models.CharField(max_length=10, default='2025/26')
    wins = models.IntegerField(default=0)
    draws = models.IntegerField(default=0)
    losses = models.IntegerField(default=0)
    goals_for = models.IntegerField(default=0)
    goals_against = models.IntegerField(default=0)
    points = models.IntegerField(default=0)
    logo_url = models.URLField(blank=True, null=True)

    def __str__(self):
        return self.name

    def goal_difference(self):
        return self.goals_for - self.goals_against


class Player(models.Model):
    name = models.CharField(max_length=100)
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='players')
    position = models.CharField(max_length=50)
    nationality = models.CharField(max_length=100, blank=True, default='')
    age = models.IntegerField(null=True, blank=True)
    goals = models.IntegerField(default=0)
    assists = models.IntegerField(default=0)
    appearances = models.IntegerField(default=0)
    photo_url = models.URLField(blank=True, null=True)

    def __str__(self):
        return self.name


class Match(models.Model):
    STATUS_CHOICES = [
        ('upcoming', 'Upcoming'),
        ('live', 'Live'),
        ('ft', 'Full Time'),
    ]
    home_team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='home_matches')
    away_team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='away_matches')
    home_score = models.IntegerField(default=0)
    away_score = models.IntegerField(default=0)
    match_date = models.DateTimeField(null=True, blank=True)
    season = models.CharField(max_length=10, default='2025/26')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='ft')
    
    class Meta:
        verbose_name_plural = 'Matches'

    def __str__(self):
        return f"{self.home_team} vs {self.away_team} ({self.match_date})"