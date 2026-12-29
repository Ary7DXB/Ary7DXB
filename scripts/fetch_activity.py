#!/usr/bin/env python3
"""Fetch public GitHub activity; keep the prior snapshot if retrieval fails."""
from __future__ import annotations

import argparse
import json
import os
import re
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/activity.json"
QUERY = """
query ProfileCalendar($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def request(url, *, payload=None, token=None, accept="application/vnd.github+json"):
    headers = {"Accept": accept, "User-Agent": "mission-control-profile"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps(payload).encode() if payload is not None else None
    with urlopen(Request(url, data=body, headers=headers), timeout=30) as response:
        return response.read().decode("utf-8")


def validate_days(days):
    if not days:
        raise ValueError("No contribution dates returned")
    dates = [date.fromisoformat(day) for day in days]
    if not 350 <= len(dates) <= 370:
        raise ValueError(f"Expected a full-year calendar, got {len(dates)} days")
    if (max(dates)-min(dates)).days+1 != len(dates):
        raise ValueError("Contribution dates are not continuous")
    if any(not isinstance(n,int) or n<0 for n in days.values()):
        raise ValueError("Invalid contribution counts")
    return dict(sorted(days.items()))


def parse_graphql(result):
    if result.get("errors"):
        raise ValueError("GitHub GraphQL returned an error")
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = {}
    for week in calendar["weeks"]:
        for day in week["contributionDays"]:
            days[day["date"]] = day["contributionCount"]
    days = validate_days(days)
    if sum(days.values()) != calendar["totalContributions"]:
        raise ValueError("GitHub GraphQL total does not match daily data")
    return days


def parse_count(label):
    if not label:
        return None
    if re.search(r"\bNo contributions?\b",label,re.I):
        return 0
    match=re.search(r"\b([\d,]+) contributions?\b",label,re.I)
    return int(match.group(1).replace(",","")) if match else None


class PublicCalendarParser(HTMLParser):
    """Parse only GitHub's public contribution calendar date cells/tooltips."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cells={}
        self.labels={}
        self.tooltip=None
        self.parts=[]

    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag=="td" and a.get("data-date"):
            day=a["data-date"]
            ident=a.get("id",day)
            raw=a.get("data-count")
            value=int(raw) if raw and raw.isdigit() else parse_count(a.get("aria-label") or a.get("title"))
            self.cells[day]=(ident,value)
        if tag=="tool-tip" and a.get("for"):
            self.tooltip=a["for"];self.parts=[]

    def handle_data(self, value):
        if self.tooltip is not None:
            self.parts.append(value)

    def handle_endtag(self, tag):
        if tag=="tool-tip" and self.tooltip is not None:
            self.labels[self.tooltip]="".join(self.parts)
            self.tooltip=None

    def counts(self):
        out={}
        for day,(ident,value) in self.cells.items():
            if value is None:
                value=parse_count(self.labels.get(ident))
            if value is None:
                raise ValueError(f"No exact count for calendar date {day}")
            out[day]=value
        return validate_days(out)


def public_calendar(username):
    html=request(f"https://github.com/users/{quote(username)}/contributions",accept="text/html")
    parser=PublicCalendarParser()
    parser.feed(html)
    return parser.counts()


def fetch(username, token):
    # The repository-scoped Actions token is used only for the official API.
    # No personal access token or private-repository scopes are required.
    if token:
        try:
            result=json.loads(request("https://api.github.com/graphql",
                payload={"query":QUERY,"variables":{"login":username}},token=token))
            days=parse_graphql(result)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"GraphQL calendar unavailable ({type(exc).__name__}); trying the public calendar.")
            days=public_calendar(username)
    else:
        days=public_calendar(username)

    # Keep only public aggregate account metadata.
    try:
        profile=json.loads(request(f"https://api.github.com/users/{quote(username)}"))
        repos=int(profile["public_repos"])
    except (OSError, ValueError, KeyError, TypeError):
        # This field is optional and must not become an invented zero.
        repos=None
    return {"username":username,"source":"GitHub contribution calendar",
            "total_contributions":sum(days.values()),"public_repositories":repos,
            "days":days}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--username",default="Ary7DXB")
    p.add_argument("--output",type=Path,default=DATA)
    args=p.parse_args()
    profile=fetch(args.username, os.environ.get("GITHUB_TOKEN"))
    # Atomic write: failed requests never replace a valid snapshot.
    args.output.parent.mkdir(parents=True,exist_ok=True)
    tmp=args.output.with_suffix(".tmp")
    tmp.write_text(json.dumps(profile,indent=2)+"\n")
    tmp.replace(args.output)
    print(f"Updated calendar: {profile['total_contributions']} contributions.")


if __name__=="__main__":
    main()
