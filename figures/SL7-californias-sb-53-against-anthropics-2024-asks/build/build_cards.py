#!/usr/bin/env python3
"""The one command: python3 -I -B build/build_cards.py --out <folder>  (draws the three cards and layout.tsv from ask_by_ask.tsv, searches.tsv and crops/)"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card
ap = argparse.ArgumentParser()
ap.add_argument('--out', required=True)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
card.draw_all(a.out)
