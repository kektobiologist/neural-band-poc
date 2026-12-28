"""Generate the reviewed schematic as SVG and PNG; no third-party art assets."""
from pathlib import Path
from html import escape
from PIL import Image, ImageDraw, ImageFont
OUT = Path(__file__).resolve().parent
W,H=1600,1900
im=Image.new('RGB',(W,H),'#ffffff'); d=ImageDraw.Draw(im)
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', '<title>ESP32-S3 light and fan low-voltage control schematic</title>', '<rect width="1600" height="1900" fill="white"/>']
ink='#152836'; wire='#244858'; red='#b32936'; muted='#536773'
def line(pts,color=wire,width=4):
 d.line(pts,fill=color,width=width,joint='curve'); svg.append(f'<polyline points="{" ".join(f"{x},{y}" for x,y in pts)}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"/>')
def text(x,y,t,size=25,color=ink,bold=False):
 font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',size)
 d.text((x,y),t,font=font,fill=color)
 svg.append(f'<text x="{x}" y="{y+size*.92}" font-family="Arial,sans-serif" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}">{escape(t)}</text>')
def rect(x,y,w,h,fill='white',stroke=ink,width=3):
 d.rectangle((x,y,x+w,y+h),fill=fill,outline=stroke,width=width)
 svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')
def circle(x,y,r,fill='white',stroke=ink,width=3):
 d.ellipse((x-r,y-r,x+r,y+r),fill=fill,outline=stroke,width=width)
 svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')
def poly(pts,fill=ink):
 d.polygon(pts,fill=fill); svg.append(f'<polygon points="{" ".join(f"{x},{y}" for x,y in pts)}" fill="{fill}"/>')
def dot(x,y): circle(x,y,6,wire,wire,1)
def ground(x,y):
 line([(x,y),(x,y+15)]); line([(x-24,y+15),(x+24,y+15)]);line([(x-16,y+25),(x+16,y+25)]);line([(x-7,y+35),(x+7,y+35)])
def resistor_v(x,y,label):
 line([(x,y),(x,y+10)]); rect(x-12,y+10,24,48);line([(x,y+58),(x,y+70)]);text(x+30,y+19,label,24)
def arrow(x1,y1,x2,y2):
 import math
 line([(x1,y1),(x2,y2)],ink,3)
 a=math.atan2(y2-y1,x2-x1); l=14; w=6
 poly([(x2,y2),(x2-l*math.cos(a)+w*math.sin(a),y2-l*math.sin(a)-w*math.cos(a)),(x2-l*math.cos(a)-w*math.sin(a),y2-l*math.sin(a)+w*math.cos(a))])

text(55,35,'Light + fan — USB-only bench schematic',40,bold=True)
text(55,90,'One ESP32-S3 controls both modules • all mains terminals disconnected for initial tests',25,color=muted)
rect(60,255,280,410,fill='#f2f6f8')
text(85,280,'U1  ESP32-S3',28,bold=True)
text(85,325,'USB power only',23)
text(85,360,'Use board pin labels',22)
text(270,410,'5V',22);line([(340,425),(390,425),(390,190),(1270,190)],red)
text(410,153,'+5 V',25,red,bold=True)
text(240,505,'GPIO4',22);line([(340,520),(460,520)])
text(250,610,'GND',22);line([(340,625),(390,625),(390,790),(1450,790)])
rect(460,508,100,24);line([(560,520),(780,520)])
text(450,468,'R1  470 Ω',24)
# base pull-down
line([(630,520),(630,620)]);dot(630,520)
resistor_v(630,620,'R2  10 kΩ');line([(630,690),(630,790)]);dot(630,790)
# transistor
circle(805,520,64)
line([(780,485),(780,555)],ink,5)
line([(780,502),(830,470),(830,420),(1090,420)])
line([(780,540),(830,573),(830,790)]);arrow(809,558,830,573);dot(830,790)
text(750,525,'B',21);text(842,442,'C',21);text(846,570,'E',21)
text(885,520,'Q1  PN2222ATA',25,bold=True)
text(885,555,'NPN transistor',23)
# pull-up
line([(990,190),(990,280)]);dot(990,190)
resistor_v(990,280,'R3  10 kΩ');line([(990,350),(990,420)]);dot(990,420)
# SSR block low voltage + output separate
rect(1090,370,390,320,fill='#f2f6f8')
text(1120,455,'U2  HY-M285',28,bold=True)
text(1120,495,'Low Level Trigger',24)
text(1110,392,'CH1',22)
line([(1270,190),(1270,370)],red);text(1280,330,'DC+',23)
line([(1450,690),(1450,790)]);dot(1450,790);text(1370,650,'DC−',23)
line([(1120,545),(1445,545)],muted,2)
circle(1190,600,10);circle(1340,600,10)
text(1170,565,'AC',22);text(1320,565,'AC',22)
text(1120,625,'Leave BOTH terminals empty',21,red,bold=True)
# capacitors left of signal, above controller
# use separately drawn same-named power nets to avoid crossings
for x,label,value,polar in [(120,'C1','100 µF / 25 V',True),(550,'C2','100 nF',False)]:
 text(x-40,850,label+'  '+value,24,bold=True)
 line([(x,900),(x,925)],red);text(x+35,895,'+5 V',21,red)
 line([(x-23,925),(x+23,925)],ink)
 line([(x-23,945),(x+23,945)],ink)
 line([(x,945),(x,970)]);ground(x,970)
 if polar:text(x-45,900,'+',22,red)
 text(x+35,955,'GND',21)
ground(830,790);text(855,790,'GND — common low-voltage return',23)
text(875,865,'GPIO4 HIGH → request ON',25,bold=True)
text(875,905,'GPIO4 LOW / reset → request OFF',25,bold=True)
text(875,950,'Verify input behavior before appliance testing.',22,color=muted)
text(55,1040,'Dots = connected wires. +5 V / GND labels denote the same nets. B/C/E are functions, not physical lead order.',22)

line([(55,1100),(1545,1100)],muted,2)
text(55,1125,'Fan dimmer — low-voltage interface',34,bold=True)
text(55,1175,'Provisional 3.3 V interface based on board marking; verify Z-C voltage before closing JP1.',24,color=muted)
rect(60,1240,280,410,fill='#f2f6f8')
text(85,1265,'Same U1',28,bold=True)
text(85,1305,'ESP32-S3',26,bold=True)
text(260,1365,'3V3',23);line([(340,1380),(1090,1380)],red)
text(240,1435,'GPIO5',23);line([(340,1450),(1090,1450)])
text(240,1505,'GPIO6',23);line([(340,1520),(740,1520)])
circle(748,1520,8);circle(828,1520,8);line([(836,1520),(1090,1520)])
text(700,1550,'JP1: OPEN',23,red,bold=True)
text(250,1615,'GND',23);line([(340,1630),(390,1630),(390,1700),(1010,1700),(1010,1590),(1090,1590)])
# control pull-down
line([(560,1450),(560,1600)]);dot(560,1450)
resistor_v(560,1600,'R4  10 kΩ');line([(560,1670),(560,1700)]);dot(560,1700)
# local supply capacitor; crossing control wire is NOT connected
line([(940,1380),(940,1410)]);dot(940,1380)
line([(920,1410),(960,1410)],ink);line([(920,1430),(960,1430)],ink)
line([(940,1430),(940,1700)]);dot(940,1700)
text(690,1325,'C3  100 nF: VCC to GND',23)
text(955,1395,'C3',20)
rect(1090,1260,390,415,fill='#f2f6f8')
text(1120,1285,'RobotDyn dimmer',27,bold=True)
for y,label in [(1365,'VCC'),(1435,'PSM'),(1505,'Z-C'),(1575,'GND')]:text(1110,y,label,23)
line([(1240,1350),(1240,1635)],muted,2)
text(1270,1365,'IN',23);text(1270,1435,'N',23);text(1270,1505,'OUT',23)
for y in [1380,1450,1520]:circle(1410,y,8)
text(1260,1570,'ALL EMPTY',20,red,bold=True)
ground(1010,1700)
text(55,1760,'PSM = timed trigger input, not ordinary PWM. Z-C = zero-cross output to GPIO6 through JP1.',24)
text(55,1805,'Use 3V3 for dimmer VCC; SSR remains on 5 V. All GND labels share the low-voltage return.',24)
text(55,1850,'Boot: GPIO4 / GPIO5 LOW. Initial power check: disconnect GPIO5 too. No fan or mains connected.',23,red)

svg.append('</svg>')
(OUT/'light-fan-schematic.svg').write_text('\n'.join(svg))
im.save(OUT/'light-fan-schematic.png')
