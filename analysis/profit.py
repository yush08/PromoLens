"""Retailer profit per household. Shared by worth_it.py and the app. See docs/recommendation.md."""
import math

POWER_Z = 1.96 + 0.8416  # 5% two-sided significance, 80% power


def net_profit(weekly_lift, weeks, margin, contact, match):
    return margin * (weekly_lift * weeks + match) - match - contact


def break_even_lift(weeks, margin, contact, match):
    return ((contact + match) / margin - match) / weeks


def households_per_arm(sd, effect):
    return math.ceil(2 * (POWER_Z * sd / effect) ** 2)
