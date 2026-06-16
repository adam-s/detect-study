"""Camoufox-based auto-parts scraper (estimates + by-vehicle offers/prices)."""
from .browser import Browser
from .models import Vehicle, Offer, Estimate, Part
from .antibot import datadome
from .sources import repairpal, napa, autozone

__all__ = ["Browser", "Vehicle", "Offer", "Estimate", "Part", "datadome", "repairpal", "napa", "autozone"]
