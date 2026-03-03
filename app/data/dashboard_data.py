from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EnergyGroup:
    label: str
    value_range: str
    unit_caption: str
    bars: tuple[int, ...]


DASHBOARD_DATA = {
    "app": {
        "brand": "Nokaru Energy",
        "nav_items": ("Dashboard", "My apartments", "Reporting", "Settings"),
        "account_label": "Account",
        "account_name": "Marlene Novak",
    },
    "overview": {"title": "Overview", "time": "11:37 AM", "date": "9 September"},
    "energy_groups": (
        EnergyGroup(
            label="Lighting",
            value_range="52-71",
            unit_caption="kWh per month",
            bars=(30, 42, 24, 50, 68, 74, 80),
        ),
        EnergyGroup(
            label="Refrigerator",
            value_range="29-37",
            unit_caption="kWh per month",
            bars=(36, 40, 32, 48, 55, 57, 45),
        ),
        EnergyGroup(
            label="Air Conditioner",
            value_range="49-85",
            unit_caption="kWh per month",
            bars=(22, 31, 40, 56, 74, 86, 90),
        ),
    ),
    "connections": {
        "title": "Green connections",
        "site_label": "HQ + 2 branches",
        "state_label": "12 devices connected",
        "availability_label": "Available energy",
        "availability_value": "83%",
        "availability_percent": 83,
    },
    "recommendations": {
        "title": "Recommendations",
        "intro": "Personalized tips for cost and load optimization",
        "featured_text": "Solar forecast: High output expected from 11AM to 3PM.",
        "secondary_text": "Shift HVAC pre-cooling to 10:30AM and delay EV charging to 8PM for lower grid costs.",
        "tips": (
            "Storage battery can cover 18% of peak-hour usage today.",
            "Kitchen floor load rises at 1PM; stagger oven cycles to reduce spikes.",
        ),
        "meta_left": "AI analysis",
        "meta_right": "Updated 5 min ago",
    },
    "tracking": {
        "title": "Tracking",
        "subtitle": "Solar forecast tomorrow",
        "value": "5.7",
        "unit": "MWh",
        "trend": "+12% vs last week",
    },
    "detailed_report": {
        "title": "Detailed report",
        "subtitle": "Graphs of energy consumption",
        "period": "Week",
        "days": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
        "kwh": ("278", "282", "297", "269", "274", "175", "138"),
        "bars": (48, 52, 66, 55, 57, 30, 24),
    },
    "usage": {
        "title": "Green energy usage",
        "subtitle": "From solar + battery blend",
        "value": "47%",
        "range": "11AM - 3PM",
        "hours": ("11AM", "12PM", "1PM", "2PM", "3PM", "4PM"),
        "active_hours": ("12PM", "1PM", "2PM", "3PM"),
        "meta": "Target: 55% this week",
    },
    "custom_widget": {
        "title": "Starter widget",
        "subtitle": "Template quick-start",
        "body": "Use this area for your next feature module and replace the demo checklist below.",
        "checklist": (
            "Connect to a model or service endpoint.",
            "Add card-level loading and empty states.",
            "Track one success metric in this panel.",
        ),
        "action_primary": "Customize",
        "action_secondary": "Remove demo",
    },
}
