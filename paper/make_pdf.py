import json
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import Color, black

# フォント: BIZ UDゴシック (https://github.com/googlefonts/morisawa-biz-ud-gothic) の TTF を font.ttf として同じ場所に置く
pdfmetrics.registerFont(TTFont("BIZ", "font.ttf"))
F = "BIZ"

coast = json.load(open("/home/claude/quake/coast.json"))
CW, CH = coast["w"], coast["h"]
polys = coast["polys"]

W, H = A4
c = canvas.Canvas("GeoCoro_paper_diffuser.pdf", pagesize=A4)
c.setTitle("GeoCoro 紙の拡散板")
GRAY_LINE = Color(0.35,0.35,0.35); GRAY_FILL = Color(0.90,0.90,0.90); GRID = Color(0.80,0.80,0.80)
MARGIN = 1.0

def tile(x0, y0, pitch_x, pitch_y, label):
    mw, mh = 13*pitch_x, 8*pitch_y
    tw, th = mw + 2*MARGIN, mh + 2*MARGIN
    c.saveState(); c.translate(x0*mm, y0*mm)
    ox, oy = MARGIN*mm, MARGIN*mm
    for poly in polys:
        p = c.beginPath()
        for i,(col,row) in enumerate(poly):
            px = ox + col/CW*mw*mm; py = oy + (1-row/CH)*mh*mm
            (p.moveTo if i==0 else p.lineTo)(px, py)
        p.close()
        c.setFillColor(GRAY_FILL); c.setStrokeColor(GRAY_LINE); c.setLineWidth(0.35)
        c.drawPath(p, stroke=1, fill=1)
    c.setStrokeColor(GRID); c.setLineWidth(0.15)
    for i in range(14): c.line(ox+i*pitch_x*mm, oy, ox+i*pitch_x*mm, oy+mh*mm)
    for j in range(9):  c.line(ox, oy+j*pitch_y*mm, ox+mw*mm, oy+j*pitch_y*mm)
    c.setFillColor(GRAY_LINE)
    c.circle(ox + 6.5*pitch_x*mm, oy + (8-2.5)*pitch_y*mm, 0.35*mm, stroke=0, fill=1)
    c.setStrokeColor(black); c.setLineWidth(0.3); c.setDash(1.5, 1.5)
    c.rect(0, 0, tw*mm, th*mm); c.setDash()
    p = c.beginPath(); p.moveTo(tw/2*mm-1*mm, th*mm+0.6*mm); p.lineTo(tw/2*mm+1*mm, th*mm+0.6*mm); p.lineTo(tw/2*mm, th*mm+2.2*mm); p.close()
    c.setFillColor(black); c.drawPath(p, stroke=0, fill=1)
    c.setFont(F, 8); c.drawString(0, -4.5*mm, f"{label}  （{tw:.1f} × {th:.1f} mm）")
    c.restoreState()

x = 20; y = 277
c.setFont(F, 16); c.drawString(x*mm, y*mm, "GeoCoro 紙の拡散板")
c.setFont(F, 9.5); y -= 8
for line in [
    "UNO Q の 13×8 LEDの上に載せる世界地図です。3Dプリンタがなくても、この紙で同じ効果が得られます。",
    "",
    "1. このPDFを「実際のサイズ（100%）」で印刷します。拡大・縮小や「用紙に合わせる」は切ってください。",
    "2. 下の目盛りを定規で確かめます。50 mm になっていなければ印刷設定を見直してください。",
    "3. LEDに当てて、格子の交点がLEDに重なるサイズを選び、点線で切り取ります。",
    "4. ▲を上（見る人から見て上。USBが右下に来る向き）にして、LEDの真上に密着させて置きます。",
    "",
    "紙はコピー用紙で十分です。LEDに密着させると光が紙の中で広がり、点が面になります。",
    "トレーシングペーパーに印刷できるプリンタなら、より柔らかく光ります。",
]:
    c.drawString(x*mm, y*mm, line); y -= 5.2

y -= 4
c.setStrokeColor(black); c.setLineWidth(0.4)
c.line(x*mm, y*mm, (x+50)*mm, y*mm)
for i in range(0, 51, 10): c.line((x+i)*mm, y*mm, (x+i)*mm, (y+2)*mm)
c.setFont(F, 8); c.drawString(x*mm, (y+3)*mm, "0"); c.drawString((x+47)*mm, (y+3)*mm, "50 mm")
c.drawString((x+56)*mm, (y+0.5)*mm, "印刷後にこの長さが 50 mm なら、拡大縮小なしで印刷できています")

y -= 16
c.setFont(F, 11); c.drawString(x*mm, y*mm, "標準サイズ（ピッチ 横 2.00 × 縦 1.84 mm）")
y -= 8
PX, PY = 2.00, 1.84
col_x = [20, 65, 110, 155]
for i in range(4):
    tile(col_x[i], y - 22, PX, PY, "標準")

y -= 22 + 12
c.setFont(F, 11); c.drawString(x*mm, y*mm, "縦の間隔違い（横は 2.00 mm のまま）")
y -= 8
for i, py in enumerate([1.76, 1.80, 1.88, 1.92]):
    tile(col_x[i], y - 22, PX, py, f"縦 {py:.2f}")

y -= 22 + 12
c.setFont(F, 11); c.drawString(x*mm, y*mm, "横の間隔違い（縦は 1.84 mm のまま）")
y -= 8
for i, px in enumerate([1.92, 1.96, 2.04, 2.08]):
    tile(col_x[i], y - 22, px, PY, f"横 {px:.2f}")

# ---- QRコード(ケースの左に貼る) ----
import re
qsrc = open("../case/qr_data.scad").read()
qrows = re.findall(r'"([01]+)"', qsrc)
qn = len(qrows); quiet = 3; qmod = 28.5 / (qn + 2*quiet); qsize = (qn + 2*quiet) * qmod
qext = 5.7      # 下へ延ばす白地(case の qr_ext と同じ)。台座の底で止まったときにQRが窓に収まる
qurl = re.search(r'qr_url = "([^"]+)"', qsrc).group(1)
qy = y - 22 - 20 - qsize + 2
c.setFillColor(black); c.setFont(F, 11)
c.drawString(x*mm, (qy + qsize + 6)*mm, "QRコード（ケースのカバーに差し込む。ホスト名やIPを変えたら作り直す）")
c.saveState(); c.translate(x*mm, qy*mm)
for r, row in enumerate(qrows):
    for col, v in enumerate(row):
        if v == "1":
            c.rect((quiet + col)*qmod*mm, (quiet + qn - 1 - r)*qmod*mm, qmod*mm + 0.05, qmod*mm + 0.05, stroke=0, fill=1)
c.setStrokeColor(black); c.setLineWidth(0.3); c.setDash(1.5, 1.5); c.rect(0, -qext*mm, qsize*mm, (qsize + qext)*mm); c.setDash()
c.setFont(F, 6); c.setFillColor(GRAY_LINE); c.drawCentredString(qsize/2*mm, -qext*0.6*mm, "こちらが下（最後に入る側）"); c.setFillColor(black)
c.restoreState()
# ---- ケース用の陸地パネル(トンネルの奥、右上の角に合わせて貼る) ----
def tile_case(x0, y0):
    LW, LH = 30.7, 17.9                 # 外形(ケースのガイドに合わせる。のりしろ込み)
    ox, oy, mw, mh = 2.35, 3.18, 13*2.0, 8*1.84  # 地図の位置(見る向きで、外形の左下から)
    c.saveState(); c.translate(x0*mm, y0*mm)
    for poly in polys:
        p = c.beginPath()
        for i,(col,row) in enumerate(poly):
            (p.moveTo if i==0 else p.lineTo)((ox + col/CW*mw)*mm, (oy + (1-row/CH)*mh)*mm)
        p.close(); c.setFillColor(GRAY_FILL); c.setStrokeColor(GRAY_LINE); c.setLineWidth(0.35); c.drawPath(p, stroke=1, fill=1)
    c.setStrokeColor(black); c.setLineWidth(0.3); c.setDash(1.5, 1.5); c.rect(0, 0, LW*mm, LH*mm); c.setDash()
    c.setLineWidth(0.8); c.line(0, 0, 4*mm, 0); c.line(0, 0, 0, 4*mm)   # 左下の角(突き当てに合わせる)
    c.restoreState()
cx0 = x + qsize + 6
c.setFillColor(black); c.setFont(F, 8)
c.drawString(cx0*mm, (qy + 17.4)*mm, "ケース用の陸地パネル（印刷面を前に向け、左下の角を突き当てに合わせて貼る）")
tile_case(cx0, qy); tile_case(cx0 + 34, qy)
c.setFillColor(black)

c.setFont(F, 8)
c.drawString((x + qsize + 6)*mm, (qy + qsize - 1)*mm, f"{qurl}")
c.drawString((x + qsize + 6)*mm, (qy + qsize - 4.5)*mm, f"点線で切り（{qsize:.1f}×{qsize+qext:.1f} mm）、下敷き板に貼り、QRの側からカバーの下に差し込みます（白地の広い辺が下）。")
c.drawString((x + qsize + 6)*mm, (qy + qsize - 8)*mm, "ボード名を変えた場合は case/make_qr.py で作り直してください。")

c.setFont(F, 8); c.setFillColor(GRAY_LINE)
c.drawString(x*mm, 18*mm, "地図：太平洋中心（中央が東経140°）、北緯76°〜南緯60°。中央列・上から3行目の点が日本。海岸線は GLOBE 標高データより生成。")
c.drawString(x*mm, 13*mm, "GeoCoro — CC BY-NC 4.0")
c.save()
print("PDF written")
