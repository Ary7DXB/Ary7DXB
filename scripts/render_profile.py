#!/usr/bin/env python3
"""Render the original Mission Control profile assets from public activity data."""
from __future__ import annotations

import argparse
import json
import math
import random
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
BG = "#0a1118"
PANEL = "#101c25"
EDGE = "#28434a"
MINT = "#64efb5"
GREEN = "#33aa80"
DIM = "#9db4bd"
WHITE = "#e5f1ef"
AMBER = "#efc981"
BLUE = "#7fc7eb"
CELL = "#162a33"
COLORS = [CELL, "#175943", "#258963", "#45bf8b", "#76efb2"]

FONT_PATHS = {
    False: ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/System/Library/Fonts/Menlo.ttc", "DejaVuSansMono.ttf"),
    True: ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
           "/System/Library/Fonts/Menlo.ttc", "DejaVuSansMono-Bold.ttf"),
}
_FONTS = {}


def font(size: int, bold: bool = False):
    key = (size, bold)
    if key not in _FONTS:
        for candidate in FONT_PATHS[bold]:
            try:
                _FONTS[key] = ImageFont.truetype(candidate, size, index=1 if bold and candidate.endswith(".ttc") else 0)
                break
            except (OSError, ValueError):
                pass
        else:
            raise RuntimeError("Install DejaVu Sans Mono or Menlo.")
    return _FONTS[key]


def text(draw, xy, value, size=18, color=WHITE, bold=False, anchor=None):
    draw.text(xy, value, font=font(size, bold), fill=color, anchor=anchor)


def panel(width, height, title, tag):
    im = Image.new("RGB", (width, height), BG)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((1, 1, width-2, height-2), radius=16, fill=PANEL, outline=EDGE, width=2)
    d.line((2, 46, width-3, 46), fill=EDGE, width=1)
    for i, col in enumerate(("#dd7966", AMBER, MINT)):
        d.ellipse((23+i*20, 18, 33+i*20, 28), fill=col)
    text(d, (100, 23), title, size=16, color=DIM, anchor="lm")
    text(d, (width-24, 23), tag, size=15, color=MINT, anchor="rm")
    return im, d


def gif(path, frames, durations):
    """Consistent adaptive palette per frame; first frame remains meaningful."""
    palettes = [im.quantize(colors=128, method=Image.Quantize.MEDIANCUT) for im in frames]
    palettes[0].save(path, save_all=True, append_images=palettes[1:],
                     duration=durations, loop=0, optimize=True, disposal=2)


def draw_ship(d, cx, cy, scale=4, color=MINT, thrust=False):
    """Original geometric single-pilot spacecraft, drawn in a pixel grid."""
    matrix = [
        "000010000",
        "000121000",
        "000121000",
        "001121100",
        "101121101",
        "111111111",
        "011030110",
        "001000100",
    ]
    if thrust:
        matrix += ["000030000", "000030000"]
    ox, oy = cx - (len(matrix[0])*scale)//2, cy - len(matrix)*scale//2
    for y, row in enumerate(matrix):
        for x, val in enumerate(row):
            if val != "0":
                col = {"1": color, "2": WHITE, "3": AMBER}[val]
                d.rectangle((ox+x*scale, oy+y*scale, ox+(x+1)*scale-1, oy+(y+1)*scale-1), fill=col)


def draw_signal(d, cx, cy, s=4, col=MINT, lit=False):
    """Original data-signal drones, rather than characters from another game."""
    rows = ["0011100", "0102010", "1102011", "1011101", "1000001"]
    ox, oy = cx-7*s//2, cy-5*s//2
    if lit:
        d.ellipse((cx-23, cy-21, cx+23, cy+21), outline=AMBER, width=1)
    for y, row in enumerate(rows):
        for x, value in enumerate(row):
            if value != "0":
                d.rectangle((ox+x*s, oy+y*s, ox+(x+1)*s-1, oy+(y+1)*s-1),
                            fill=WHITE if value=="2" else col)


def header():
    base, d = panel(1000, 286, "ary7dxb@mission-control:~", "PROFILE")
    text(d, (30, 74), "$ whoami", 20, MINT, True)
    text(d, (28, 109), "Aryan Satghare", 49, WHITE, True)
    text(d, (30, 164), "Final-year Computer Science student", 21, DIM)
    d.line((30, 226, 665, 226), fill=EDGE, width=1)
    text(d, (30, 250), "AI / ML", 16, MINT, True, "lm")
    text(d, (147, 250), "ROBOTICS", 16, MINT, True, "lm")
    text(d, (275, 250), "SOFTWARE", 16, MINT, True, "lm")
    text(d, (414, 250), "HUMAN-CENTRED DESIGN", 16, AMBER, True, "lm")
    # Original orbital insignia, distinct from a GitHub identicon.
    ox, oy = 837, 161
    for rad in [58, 76, 94]:
        d.ellipse((ox-rad, oy-rad, ox+rad, oy+rad), outline="#264c50", width=1)
    d.line((ox-104, oy, ox+104, oy), fill="#25474d", width=1)
    d.line((ox, oy-105, ox, oy+105), fill="#25474d", width=1)
    for a in range(0, 360, 45):
        x, y = ox+math.cos(math.radians(a))*94, oy+math.sin(math.radians(a))*94
        d.rectangle((x-2,y-2,x+2,y+2), fill=GREEN)
    d.ellipse((ox-42, oy-42, ox+42, oy+42), fill="#122d2d", outline=MINT, width=2)
    text(d, (ox,oy), ">_", 32, MINT, True, "mm")
    d.rectangle((ox+64,oy-49,ox+71,oy-42), fill=AMBER)
    d.rectangle((ox-75,oy+42,ox-68,oy+49), fill=MINT)
    text(d, (ox, 271), "MISSION CONTROL", 13, DIM, False, "mm")
    frames, times = [], []
    messages = ("Building intelligent systems.", "Engineering practical solutions.", "Designing for people.")
    # First frame shows a complete message, for static preview clients.
    def make(msg, cursor=True):
        im=base.copy(); dd=ImageDraw.Draw(im)
        text(dd, (30, 207), "> " + msg, 19, WHITE, anchor="lm")
        if cursor:
            tw=dd.textlength("> " + msg, font=font(19))
            dd.rectangle((32+tw, 198, 42+tw, 215), fill=MINT)
        return im
    frames.append(make(messages[0])); times.append(1800)
    for msg in (*messages[1:], messages[0]):
        for n in range(0, len(msg)+1, 3):
            frames.append(make(msg[:n])); times.append(65)
        if len(msg)%3:
            frames.append(make(msg)); times.append(65)
        frames.append(make(msg, False)); times.append(600)
        frames.append(make(msg)); times.append(1500)
    gif(ASSETS/"terminal.gif", frames, times)


def project_card(kind, metric, label, accent=MINT):
    im=Image.new("RGB", (520, 160), BG); d=ImageDraw.Draw(im)
    d.rounded_rectangle((1,1,518,158), radius=12, fill=PANEL, outline=EDGE, width=2)
    d.rectangle((18,19,22,141), fill=accent)
    text(d,(35,29),kind.upper(),15,DIM,True)
    text(d,(34,57),metric,30,WHITE,True)
    text(d,(35,109),label,15,accent)
    x,y=421,81
    d.rounded_rectangle((361,18,500,141),radius=10,fill="#0c161e",outline=EDGE)
    if kind=="machine learning":
        for xx,ys in [(382,[53,80,107]),(419,[44,70,96,122]),(461,[67,94])]:
            for yy in ys:
                if xx>382:
                    prev=[53,80,107] if xx==419 else [44,70,96,122]
                    for py in prev:d.line((xx-37,py,xx,yy),fill="#285448")
        for xx,ys in [(382,[53,80,107]),(419,[44,70,96,122]),(461,[67,94])]:
            for yy in ys:d.ellipse((xx-5,yy-5,xx+5,yy+5),fill=accent if xx!=419 else GREEN)
    elif kind=="robotics":
        d.line((389,44,389,66,414,66,414,124),fill=DIM,width=3)
        d.line((475,44,475,66,450,66,450,124),fill=DIM,width=3)
        d.line((389,44,475,44),fill=DIM,width=3)
        d.line((432,118,432,56,466,56),fill=accent,width=4)
        d.ellipse((425,112,439,126),fill=accent)
        d.rectangle((458,51,470,63),fill=AMBER)
    elif kind=="neural kinematics":
        for points,col in [([(387,120),(400,72),(440,48),(472,65)],accent), ([(478,120),(458,93),(425,100),(399,85)],BLUE)]:
            d.line(points,fill=col,width=5)
            for xx,yy in points:d.ellipse((xx-6,yy-6,xx+6,yy+6),fill=PANEL,outline=col,width=3)
    elif kind=="data engineering":
        for i in range(5):
            for j in range(5):
                d.rectangle((380+i*18,37+j*18,394+i*18,51+j*18),fill=accent if (i+j)%2 else CELL)
        d.rectangle((466,40,479,53),fill=AMBER)
        d.rectangle((466,68,479,81),fill=BLUE);d.rectangle((466,96,479,109),fill=GREEN)
    elif kind=="desktop software":
        for xx,yy in [(379,46),(425,74)]:
            d.rounded_rectangle((xx,yy,xx+47,yy+47),radius=7,outline=accent,fill="#20343b",width=2)
            for a,b in [(10,10),(35,10),(23,23),(10,35),(35,35)]:
                d.ellipse((xx+a-3,yy+b-3,xx+a+3,yy+b+3),fill=WHITE)
    else:
        for rx,ry in [(40,18),(55,31),(65,44)]:
            d.ellipse((x-rx-2,y-ry,x+rx-2,y+ry),outline=EDGE,width=2)
        d.ellipse((x-13,y-13,x+13,y+13),fill=AMBER)
        d.ellipse((x+36,y-21,x+47,y-10),fill=accent)
        d.ellipse((x-54,y+17,x-44,y+27),fill=BLUE)
        d.ellipse((x+14,y+39,x+22,y+47),fill=WHITE)
    return im


def projects():
    items=[
        ("project-ml.png","machine learning","130,339","data samples",MINT),
        ("project-robotics.png","robotics","120 trials","controlled benchmark",MINT),
        ("project-ik.png","neural kinematics","2 robot arms","shared neural model",BLUE),
        ("project-chess.png","data engineering","Streaming","chess analytics",MINT),
        ("project-yahtzee.png","desktop software","Strategy","layered game engine",BLUE),
        ("project-universe.png","interactive UX","Universe","navigable portfolio",AMBER),
    ]
    for filename,*info in items: project_card(*info).save(ASSETS/filename)


def activity_card(data):
    days={date.fromisoformat(k):int(v) for k,v in data["days"].items()}
    first,last=min(days),max(days)
    # Calendar grid begins Sunday with an explicit row for every weekday.
    start=first-timedelta(days=(first.weekday()+1)%7)
    columns=((last-start).days//7)+1
    active=sum(v>0 for v in days.values())
    total=sum(days.values())
    peak=max(days.values(), default=1)
    im,d=panel(1000,244,"git activity --year","PUBLIC DATA")
    x0,y0,pitch,size=30,83,12,9
    for day,count in days.items():
        offset=(day-start).days
        if count==0: idx=0
        else: idx=min(4, max(1, math.ceil(4*count/max(1,peak))))
        x=x0+(offset//7)*pitch
        y=y0+(offset%7)*pitch
        d.rounded_rectangle((x,y,x+size,y+size),radius=2,fill=COLORS[idx])
    last_label_col=-5
    for day in sorted(days):
        # Skip the few trailing days of a preceding month to avoid overlapping labels.
        if day.day==1 or (day==first and day.day<=21):
            col=(day-start).days//7
            if col-last_label_col>=3 and col<columns-1:
                text(d,(x0+col*pitch,y0-21),day.strftime("%b"),12,DIM)
                last_label_col=col
    d.line((696,63,696,216),fill=EDGE)
    text(d,(719,67),f"{total:,}",36,MINT,True)
    text(d,(720,109),"contributions",15,DIM)
    text(d,(720,143),f"{active}",26,WHITE,True)
    text(d,(775,150),"active days",14,DIM)
    repos=data.get("public_repositories")
    if repos is not None:
        text(d,(720,183),f"{repos}",26,WHITE,True);text(d,(775,190),"public repos",14,DIM)
    text(d,(30,190),f"{first:%d %b %Y} - {last:%d %b %Y}",15,DIM)
    text(d,(30,219),"Less",12,DIM)
    for i,color in enumerate(COLORS):
        d.rounded_rectangle((81+i*15,215,91+i*15,225),radius=2,fill=color)
    text(d,(163,219),"More",12,DIM)
    return im


def orbit(data):
    days=sorted((day,n) for day,n in data["days"].items() if n>0)
    shown=days[-24:]
    total=sum(data["days"].values())
    im,d=panel(1000,345,"./orbit-patrol","CONTRIBUTION ARCADE")
    text(d,(28,61),"ORBIT PATROL",28,WHITE,True)
    text(d,(972,65),f"SIGNALS  {total:03d}",22,MINT,True,"ra")
    text(d,(28,101),"Recent active days become signal drones",15,DIM)
    text(d,(972,106),f"ACTIVE DAYS  {len(days):02d}",15,AMBER,False,"ra")
    d.line((26,124,973,124),fill=EDGE)
    d.line((26,303,973,303),fill=EDGE)
    rng=random.Random(7)
    for _ in range(75):
        x,y=rng.randint(33,969),rng.randint(131,295)
        d.point((x,y),fill=("#30545a" if rng.randrange(3)==0 else "#19333c"))
    n=max(1,len(shown))
    cols=min(12,max(1,math.ceil(n/2)))
    rows=math.ceil(n/cols)
    dx=74
    positions=[]
    for i,(day,count) in enumerate(shown):
        row=i//cols; local=i%cols
        row_count=min(cols,n-row*cols)
        xx=500+(local-(row_count-1)/2)*dx
        yy=153+row*55
        positions.append((xx,yy,count))
    text(d,(28,324),"[ SIGNAL SCAN ]",15,MINT,True,"lm")
    text(d,(972,324),f"CALENDAR {max(data['days'])}",15,DIM,False,"rm")
    frames=[]; durations=[]
    for f in range(60):
        frame=im.copy(); dd=ImageDraw.Draw(frame)
        # Flight path sweeps smoothly, then returns; pulses travel up the field.
        phase=f/60
        ship_x=500+min(365,max(135,(cols-1)*dx/2+30))*math.sin(2*math.pi*phase)
        ship_y=275
        target=min(range(len(positions)),key=lambda i:abs(ship_x-positions[i][0])) if positions else None
        pulse=f%12
        for i,(x,y,count) in enumerate(positions):
            col=AMBER if count>=max(1, max(v for _,v in shown)*0.75) else MINT if count>=4 else GREEN
            # Idle pixel drones sway by only a few pixels, no strobe/flashing.
            xx=round(x+3*math.sin(2*math.pi*phase+i*0.3))
            draw_signal(dd,xx,y,4,col,lit=(i==target and 8<=pulse<=10))
            text(dd,(xx,y+20),str(count),11,DIM,False,"mt")
        if target is not None:
            tx,ty,_=positions[target]
            if pulse<=9:
                p=pulse/9
                lx=ship_x+(tx-ship_x)*p
                ly=242+(ty+16-242)*p
                dd.line((lx,ly,lx,ly-8),fill=AMBER,width=3)
        draw_ship(dd,round(ship_x),ship_y,4,MINT,thrust=f%8<4)
        frames.append(frame)
        durations.append(90)
    gif(ASSETS/"orbit-patrol.gif",frames,durations)


def validate(data):
    if not data["days"]:
        raise ValueError("No activity days")
    assert all(date.fromisoformat(k) and isinstance(v,int) and v>=0 for k,v in data["days"].items())
    assert sum(data["days"].values()) == data["total_contributions"], "Inconsistent calendar total"


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--activity-only",action="store_true",help="Render the two data-driven assets only")
    parser.add_argument("--data",type=Path,default=ROOT/"data/activity.json")
    args=parser.parse_args()
    ASSETS.mkdir(exist_ok=True)
    data=json.loads(args.data.read_text())
    validate(data)
    if not args.activity_only:
        header(); projects()
    activity_card(data).save(ASSETS/"activity.png")
    orbit(data)
    print(f"Rendered profile assets: {data['total_contributions']} contributions across {sum(v>0 for v in data['days'].values())} active days.")


if __name__=="__main__":
    main()
