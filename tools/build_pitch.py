"""Build the zVentures upload PDF and a shared editable slide scene."""
from pathlib import Path
import json
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / 'build/pitch'
OUT = ROOT / 'output/pitch'
BUILD.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
W, H = 1280, 720
BG, WHITE, MUTED, GREEN = '#0B100D', '#F2F6F3', '#A8B6AC', '#44D62C'
SLIDES = []


def new(title, subtitle=None, source=None):
    slide = {'background': BG, 'elements': [], 'title': title, 'source': source or 'Product evidence: local prototype, README and development checks.'}
    SLIDES.append(slide)
    text(slide, title, 64, 54, 1152, 64, 44, bold=True, name='Title')
    if subtitle:
        text(slide, subtitle, 64, 132, 1152, 72, 24, color=MUTED, name='Subtitle')
    text(slide, 'LordVaderCW  /  Independent proposal to zVentures', 64, 670, 1080, 24, 14, color=MUTED)
    text(slide, str(len(SLIDES)), 1180, 670, 36, 24, 14, color=MUTED)
    return slide


def text(slide, value, x, y, w, h, size=28, color=WHITE, bold=False, name='Body'):
    slide['elements'].append(dict(type='text', text=value, x=x, y=y, w=w, h=h, size=size, color=color, bold=bold, name=name))


def rect(slide, x, y, w, h, color):
    slide['elements'].append(dict(type='rect', x=x, y=y, w=w, h=h, color=color))


def image(slide, path, x, y, w, h):
    slide['elements'].append(dict(type='image', path=path, x=x, y=y, w=w, h=h))


# A plain cover suits this technical partnership proposal and avoids implying
# that the pitch itself is an official Razer corporate presentation.
s = {'background': BG, 'elements': [], 'title': 'Razer Mouse Poller', 'source': 'Independent prototype by LordVaderCW. Razer branding remains with Razer, Inc.'}
SLIDES.append(s)
rect(s, 64, 76, 88, 8, GREEN)
text(s, 'Razer Mouse\nPoller', 64, 136, 1110, 190, 80, bold=True, name='Title')
text(s, 'Offline polling-rate control for the\nDeathAdder Essential', 68, 362, 1100, 96, 36, color=MUTED, name='Subtitle')
text(s, 'Technical pilot and commercial discussion', 68, 504, 1100, 44, 28, color=GREEN)
text(s, 'Prepared for zVentures by LordVaderCW', 68, 594, 1100, 36, 24)
text(s, '27 December 2026', 68, 638, 1100, 30, 20, color=MUTED)

s = new('A focused control for a narrow user need', 'The starting point is one developer experience on one Windows PC')
text(s, 'What prompted the build', 64, 238, 520, 44, 28, color=GREEN, bold=True, name='Panel heading')
text(s, 'I experienced CPU spikes associated\nwith mouse polling. Changing the rate\nresolved the issue I observed.', 64, 306, 530, 144, 28)
text(s, 'Personal observation. No controlled\nCPU or frame-time benchmark yet.', 64, 500, 530, 76, 24, color=MUTED)
text(s, 'The user choice', 684, 238, 532, 44, 28, color=GREEN, bold=True, name='Panel heading')
text(s, 'Adjust one existing mouse setting\nthrough an offline tray utility.', 684, 306, 532, 100, 28)
text(s, 'Hypothesis to test: some Razer users\nwould value a dedicated tool for\nbasic device controls.', 684, 464, 532, 132, 28)

s = new('The prototype already changes the setting', 'DeathAdder Essential v1, RZ01-0254 only. Other models are not yet supported')
image(s, 'docs/screenshots/controls.png', 64, 252, 540, 324)
image(s, 'docs/screenshots/tray-menu.png', 660, 238, 270, 316)
text(s, '125 Hz\n500 Hz\n1000 Hz', 976, 268, 244, 156, 36, color=GREEN, bold=True)
text(s, 'Apply on click\nRead back to verify', 976, 448, 244, 88, 24)
text(s, 'Actual application screenshots. Razer logos and branding copyright Razer, Inc. All rights reserved.', 64, 612, 1152, 32, 16, color=MUTED)

s = new('Working behavior and validation gaps', 'Configuration readback confirms the setting, not measured USB frequency or input latency')
text(s, 'Demonstrated', 64, 238, 530, 44, 28, color=GREEN, bold=True, name='Panel heading')
text(s, 'All three rates exercised on the\ntarget mouse and independently read back.', 64, 300, 540, 100, 26)
text(s, '24 automated tests pass.\nTray UI, Windows EXE and installer built.', 64, 422, 540, 92, 26)
text(s, 'No network requests, background service,\nor recurring idle USB reads.', 64, 538, 540, 76, 26)
text(s, 'Next validation', 690, 238, 526, 44, 28, color=GREEN, bold=True, name='Panel heading')
text(s, 'Controlled CPU and frame-time runs\nat each rate on affected systems.', 690, 300, 526, 100, 26)
text(s, 'Actual report frequency and latency.\nReconnect, reboot and device conflicts.', 690, 422, 526, 92, 26)
text(s, 'Broader Windows/device coverage and\nfinal elevated installer acceptance.', 690, 538, 526, 76, 26)

s = new('A small pilot can establish the value', 'Proposed scope for agreement with Razer. Expansion depends on the results', source='Pilot design proposed by LordVaderCW. Not a committed schedule or validated outcome.')
for x, number, heading, body in [
    (64, '01', 'Review together', 'Demonstrate the prototype.\nReview device commands,\nsource and distribution.\nAgree success criteria.'),
    (466, '02', 'Measure the benefit', 'Reproduce affected workloads.\nCompare rates under matched\nconditions. Record CPU,\nframe times and errors.'),
    (868, '03', 'Choose the next step', 'Review reliability and demand.\nAssess another device only\nafter validation. Decide\nwhether to pursue a deal.'),
]:
    text(s, number, x, 252, 340, 76, 52, color=GREEN, bold=True)
    text(s, heading, x, 360, 348, 48, 28, bold=True, name='Panel heading')
    text(s, body, x, 436, 348, 176, 24)

s = new('The ask: a technical introduction and pilot', 'Then explore acquisition or licensing if the evaluation shows a mutual fit', source='zVentures investment focus: https://www.zvntrs.com/ (accessed 27 December 2026). Project licensing: LICENSE and LICENSING.md. Razer identity: https://www.razer.com/about-razer.')
text(s, 'What I am asking for', 64, 236, 548, 44, 28, color=GREEN, bold=True, name='Panel heading')
text(s, 'An introduction to Razer product\nor engineering for a demonstration\nand a scoped technical evaluation.', 64, 302, 548, 132, 28)
text(s, 'If there is a fit, discuss acquisition\nor a licensing arrangement and\npossible support for more devices.', 64, 472, 548, 132, 28)
text(s, 'Commercial context', 690, 236, 526, 44, 28, color=GREEN, bold=True, name='Panel heading')
text(s, 'Independent prototype by LordVaderCW.\nNo financing amount or valuation\nproposed at this stage.', 690, 302, 526, 120, 24)
text(s, 'Code: GNU GPL v3. Any deal must\naccount for the existing release and\nthird-party rights. Razer retains its\nbranding copyright and trademarks.', 690, 468, 526, 144, 24)

data = {'width': W, 'height': H, 'slides': SLIDES}
(BUILD / 'deck-scene.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
pdfmetrics.registerFont(TTFont('Arial', 'C:/Windows/Fonts/arial.ttf'))
pdfmetrics.registerFont(TTFont('Arial-Bold', 'C:/Windows/Fonts/arialbd.ttf'))
pdf = OUT / 'RazerMousePoller-zVentures-Pitch.pdf'
c = canvas.Canvas(str(pdf), pagesize=(W, H), pageCompression=1)
c.setTitle('Razer Mouse Poller - zVentures partnership proposal')
c.setAuthor('LordVaderCW')
for slide in SLIDES:
    c.setFillColor(HexColor(slide['background']))
    c.rect(0, 0, W, H, fill=1, stroke=0)
    for e in slide['elements']:
        if e['type'] == 'rect':
            c.setFillColor(HexColor(e['color']))
            c.rect(e['x'], H-e['y']-e['h'], e['w'], e['h'], fill=1, stroke=0)
        elif e['type'] == 'image':
            c.drawImage(str(ROOT / e['path']), e['x'], H-e['y']-e['h'], e['w'], e['h'], mask='auto')
        else:
            font = 'Arial-Bold' if e['bold'] else 'Arial'
            lines=e['text'].split('\n')
            for line in lines:
                assert pdfmetrics.stringWidth(line, font, e['size']) <= e['w'], (slide['title'], line)
            assert len(lines)*e['size']*1.2 <= e['h']+2, (slide['title'], e['text'])
            c.setFont(font, e['size'])
            c.setFillColor(HexColor(e['color']))
            for i,line in enumerate(lines):
                c.drawString(e['x'], H-e['y']-e['size']-i*e['size']*1.2, line)
    c.showPage()
c.save()
assert pdf.stat().st_size < 5_000_000
brief = (ROOT / 'docs/pitch/zventures-brief.txt').read_text()
assert len(brief) >= 500
print(f'PDF: {pdf} ({pdf.stat().st_size:,} bytes); {len(SLIDES)} slides')
print(f'Brief pitch: {len(brief)} characters')
