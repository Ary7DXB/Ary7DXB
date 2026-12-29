"""Offline tests for contribution data parsing and packaged assets."""
import json
import sys
import unittest
from datetime import date,timedelta
from pathlib import Path

from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from fetch_activity import PublicCalendarParser, parse_graphql, validate_days
from render_profile import validate

def sample_days():
    first=date(2026,1,1)
    return {(first+timedelta(days=i)).isoformat():(4 if i==15 else 0) for i in range(365)}

class ProfileTests(unittest.TestCase):
    def test_graphql_calendar(self):
        days=sample_days()
        content={"data":{"user":{"contributionsCollection":{"contributionCalendar":{
            "totalContributions":4, "weeks":[{"contributionDays":[
                {"date":d,"contributionCount":n} for d,n in days.items()]}]
        }}}}}
        self.assertEqual(parse_graphql(content),days)

    def test_public_grid_and_tooltips(self):
        days=sample_days()
        parser=PublicCalendarParser()
        for i,(day,n) in enumerate(days.items()):
            parser.feed(f'<td data-date="{day}" id="day-{i}"></td>')
            parser.feed(f'<tool-tip for="day-{i}">{"No" if not n else n} contributions on {day}.</tool-tip>')
        self.assertEqual(parser.counts(),days)

    def test_invalid_calendar_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_days({"2026-01-01":0})

    def test_current_snapshot(self):
        data=json.loads((ROOT/"data/activity.json").read_text())
        validate(data)
        validate_days(data["days"])

    def test_visual_assets(self):
        for path,animated in [("terminal.gif",True),("orbit-patrol.gif",True),("activity.png",False)]:
            with Image.open(ROOT/"assets"/path) as im:
                self.assertEqual(im.width,1000)
                self.assertEqual(getattr(im,"is_animated",False),animated)

if __name__=="__main__":
    unittest.main()
