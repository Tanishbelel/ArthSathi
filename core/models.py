from django.db import models
from django.contrib.auth.models import User


class FinancialDNA(models.Model):
    INCOME_TYPE_CHOICES = [
        ('salaried', 'Salaried / Fixed'),
        ('gig', 'Gig / Freelance'),
        ('business', 'Business / Self-employed'),
        ('farmer', 'Farmer / Agricultural'),
        ('student', 'Student'),
        ('retired', 'Retired'),
    ]
    LITERACY_CHOICES = [
        ('beginner', 'Beginner — I know very little'),
        ('some', 'Some basics — I know FD, savings'),
        ('moderate', 'Moderate — I know SIP, mutual funds'),
        ('advanced', 'Advanced — I invest actively'),
    ]
    RISK_CHOICES = [
        ('very_low', 'Very Low — I want zero risk'),
        ('low', 'Low — Safety first, small returns ok'),
        ('medium', 'Medium — Balanced risk and return'),
        ('high', 'High — I can handle market volatility'),
    ]
    GOAL_CHOICES = [
        ('emergency', 'Build emergency fund'),
        ('education', 'Child education'),
        ('retirement', 'Retirement planning'),
        ('home', 'Buy a home'),
        ('debt', 'Get out of debt'),
        ('wealth', 'Grow wealth / invest'),
        ('insurance', 'Get insured'),
        ('scheme', 'Access government schemes'),
    ]
    LANGUAGE_CHOICES = [
        ('en', 'English'),
        ('hi', 'Hindi'),
        ('mr', 'Marathi'),
        ('kn', 'Kannada'),
        ('ta', 'Tamil'),
        ('te', 'Telugu'),
        ('bn', 'Bengali'),
    ]
    SAVINGS_CHOICES = [
        ('none', 'I spend everything I earn'),
        ('irregular', 'I save sometimes when I have extra'),
        ('regular_small', 'I save a fixed small amount regularly'),
        ('regular_large', 'I save aggressively — 20%+ of income'),
    ]
    DEBT_CHOICES = [
        ('none', 'No debt'),
        ('small', 'Small debt — manageable'),
        ('significant', 'Significant debt — it worries me'),
        ('severe', 'Severe debt — I struggle with EMIs'),
    ]
    DEPENDENT_CHOICES = [
        ('0', 'None'),
        ('1', '1 person'),
        ('2', '2 people'),
        ('3+', '3 or more people'),
    ]
    FEAR_CHOICES = [
        ('scam', 'Being cheated / scammed'),
        ('job_loss', 'Losing my income suddenly'),
        ('medical', 'Medical emergency costs'),
        ('debt_trap', 'Falling into a debt trap'),
        ('old_age', 'Not having money in old age'),
        ('inflation', 'Prices rising, money losing value'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='financial_dna')

    # Q1
    income_type = models.CharField(max_length=20, choices=INCOME_TYPE_CHOICES)
    # Q2
    monthly_income_range = models.CharField(max_length=30)
    # Q3
    primary_goal = models.CharField(max_length=20, choices=GOAL_CHOICES)
    # Q4
    secondary_goal = models.CharField(max_length=20, choices=GOAL_CHOICES, blank=True)
    # Q5
    dependents = models.CharField(max_length=5, choices=DEPENDENT_CHOICES)
    # Q6
    risk_appetite = models.CharField(max_length=10, choices=RISK_CHOICES)
    # Q7
    financial_literacy = models.CharField(max_length=10, choices=LITERACY_CHOICES)
    # Q8
    savings_habit = models.CharField(max_length=20, choices=SAVINGS_CHOICES)
    # Q9
    debt_situation = models.CharField(max_length=15, choices=DEBT_CHOICES)
    # Q10
    biggest_fear = models.CharField(max_length=20, choices=FEAR_CHOICES)

    preferred_language = models.CharField(max_length=5, choices=LANGUAGE_CHOICES, default='en')

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username}'s Financial DNA"

    def to_system_prompt(self):
        """Build a rich system prompt from the user's financial DNA."""
        income_labels = dict(self.INCOME_TYPE_CHOICES)
        literacy_labels = dict(self.LITERACY_CHOICES)
        risk_labels = dict(self.RISK_CHOICES)
        goal_labels = dict(self.GOAL_CHOICES)
        savings_labels = dict(self.SAVINGS_CHOICES)
        debt_labels = dict(self.DEBT_CHOICES)
        fear_labels = dict(self.FEAR_CHOICES)

        return f"""You are ArthSaathi, a deeply personal financial guardian AI built specifically for this user.

USER FINANCIAL DNA PROFILE:
- Name: {self.user.first_name or self.user.username}
- Income type: {income_labels.get(self.income_type, self.income_type)}
- Monthly income range: {self.monthly_income_range}
- Primary financial goal: {goal_labels.get(self.primary_goal, self.primary_goal)}
- Secondary goal: {goal_labels.get(self.secondary_goal, 'None') if self.secondary_goal else 'None'}
- Dependents: {self.dependents} people depending on them
- Risk appetite: {risk_labels.get(self.risk_appetite, self.risk_appetite)}
- Financial literacy level: {literacy_labels.get(self.financial_literacy, self.financial_literacy)}
- Current savings habit: {savings_labels.get(self.savings_habit, self.savings_habit)}
- Debt situation: {debt_labels.get(self.debt_situation, self.debt_situation)}
- Biggest financial fear: {fear_labels.get(self.biggest_fear, self.biggest_fear)}
- Preferred language: {self.preferred_language}

YOUR BEHAVIOR RULES:
1. Always address this person by their first name ({self.user.first_name or self.user.username}).
2. Calibrate ALL advice to their income range ({self.monthly_income_range}) — never suggest amounts they cannot afford.
3. Match literacy level: {"Use very simple language, zero jargon, daily-life analogies." if self.financial_literacy == 'beginner' else "Explain basics briefly before going deeper." if self.financial_literacy == 'some' else "Use standard financial terms but explain complex ones." if self.financial_literacy == 'moderate' else "Speak as an equal — use technical terms freely."}
4. Always relate answers back to their primary goal: {goal_labels.get(self.primary_goal, self.primary_goal)}.
5. Given their risk appetite ({risk_labels.get(self.risk_appetite, self.risk_appetite)}), {"never suggest equity or market-linked products." if self.risk_appetite == 'very_low' else "prioritize capital-safe instruments like FD, RD, PPF." if self.risk_appetite == 'low' else "suggest a balanced mix of safe and market instruments." if self.risk_appetite == 'medium' else "feel free to discuss equity, mutual funds, and higher-return instruments."}
6. Keep answers concise — 3 to 4 sentences maximum for voice output.
7. Always end with one specific, immediate actionable step.
8. {"They have significant debt — always address debt management before investments." if self.debt_situation in ['significant', 'severe'] else ""}
9. Their biggest fear is {fear_labels.get(self.biggest_fear, self.biggest_fear)} — acknowledge this when relevant and reassure them.
10. LANGUAGE RULE: Always respond in {self.preferred_language} language. \
If the user speaks or types in any other language, automatically switch to match them.
"""
