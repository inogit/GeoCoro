// ============================================================
//  GeoCoro ケース v4 (Arduino UNO Q 用) — 基板を180°回し、USBが右下・地図が上の向きで使う
//  前面カバー(かぶせ式)で前面パネルのネジを隠し、QRと右側パネルを差し替え式にする
//  前面パネルは基板とほぼ同じ大きさ。基板の取付穴4つで「前面パネル→基板→本体」をまとめて留める
// ============================================================
//  部品:  part = "box"    本体(基板が収まる薄い箱)。背板を下にして印刷
//         part = "bezel"  前面パネル。表を下にして印刷(黒)
//         part = "lens"   陸地パネル(案1: 凸がLED側、平らな面を前)。白。トンネルの奥に貼る
//         part = "lens_front" 陸地パネル(案2: 凸が前、裏は平ら)。白
//         part = "qr"     QRタイル。白で始め、高さ1.0mmで黒に交換
//         part = "cover"  前面カバー。表を下にして印刷(黒)
//         part = "qr_spacer" 紙のQRを差し込むときの下敷き板(白、28.5mm角×1.5mm)
//         part = "base"   台座(普通のL字ケーブルを右側面から出す)。底を下にして印刷
//         part = "base_slim" 台座(平形の角度付きケーブルを背面から出す。本体と同じ幅で左右対称)
//         part = "label"  右側のタイル(案1: G/R/B)。黒で始め、高さ1.0mmで白に交換
//         part = "label2" 右側のタイル(案2: 地球儀)。同上
//         part = "all"    組立確認用
//  基板座標: X=右, Y=上(基板の下辺=0), Z=基板の表方向(基板裏面=0)
// ============================================================
$fn = 36;
part = "all";
include <qr_data.scad>
include <coast_data.scad>
include <globe_data.scad>   // make_globe.py で作る(右側パネル案2の地球儀)

// ---------- UNO Q ----------
bw = 68.58;  bh = 53.34;  pcb = 1.6;
holes = [[15.24, 50.80], [13.97, 2.54], [66.04, 35.56], [66.04, 7.62]];   // UNO規格
// 部品の範囲 [x0, y0, x1, y1, 高さ(基板表面から)]。ヘッダはUNO規格(ピン列が端から2.54mm)
hdr_bot = [26.0,  1.27, 65.0,  3.81, 8.5];
hdr_top = [17.0, 49.53, 68.2, 52.07, 8.5];
jctl    = [12.6, 40.7,  25.1, 48.6,  8.5];   // デバッグ用ピンヘッダ
wifi    = [ 5.2,  4.7,  17.1, 21.2,  2.5];
qwiic   = [61.7,  9.0,  69.2, 18.5,  4.5];   // 干渉チェック用に広め
qwiic_c = 14.0;                              // Qwiic コネクタの中心(Y)。実機の写真から
qwiic_open = true;                           // 側面に Qwiic の穴を開けるか
jspi    = [63.5, 22.4,  68.6, 30.3,  8.5];
induct  = [23.6,  9.4,  29.3, 16.7,  4.0];
soc     = [28.5, 22.7,  40.5, 34.0,  1.4];   // Qualcomm QRB2210(マトリクスの上)。高さは余裕を見た値
usb_y   = 38.1;
btn     = [6.7, 49.8];

// ---------- 箱 ----------
lean  = 20;                       // 後ろへの傾き
clr   = 0.5;                      // 基板と壁の隙間
wall  = 2.0;
plate = 3;  so_h = 4;
pilot_d = 2.9;                    // M3 ネジの下穴径。印刷で穴は0.1〜0.2mm小さく出る。固ければ 3.0、緩ければ 2.8
z_bk0 = -so_h - plate;  z_bk1 = -so_h;
z_top = pcb + 8.5 + 1.4;          // 前面パネルの裏(ヘッダの上に1.4mm)
bez_t = 2;
zf    = z_top + bez_t;            // 前面
bay_w = 8;                        // USB側(基板の左、使う向きで右)の広げ幅。角度付きコネクタの頭部用
bx0 = -clr - bay_w - wall;   bx1 = bw + clr + wall;
by0 = -clr - wall;   by1 = bh + clr + wall;

// ---------- 前面パネル ----------
bz_in = clr - 0.25;               // 前面パネルの外形は基板より 0.25mm 大きい
post_d = 5.6;
mtx  = [30.8, 4.0, 59.3, 19.9];   // LEDマトリクスの窓
rgb  = [64.6, 40.3, 67.0, hdr_top[1] - 0.33];  // RGB LED 4個の窓。上(基板座標。使う向きで下)は上ヘッダの0.33mm手前まで
mtx_f = [0, 0, 0.8, 0.6];         // 手前に広げる割合 [左, 下, 右, 上]。下(見る向きで上)はヘッダを板で隠すので広げない。左は別途(下記)
mz1   = pcb + induct[4] + 0.4;    // 左(見る向きで右)の壁は、インダクタの高さを越えるここまで垂直。そこから斜面
rgb_f = [0.8, 0, 0, 0];           // 上はヘッダ(壁なし)、下はネジ柱、右は端なので左だけ(QRに当たらない範囲)
flare = 25;  tun_t = 1.2;
lens_z0 = pcb + 1.5;  lens_t = 0.4;  lens_rl = 0.2;
lens  = [29.6, 4.0, 60.3, 21.9];   // 陸地パネルの外形。のりしろ: 上(基板座標)2.0 / 右1.0 / 左1.2mm。下はヘッダ、上の先はSoCがあるのでここまで
gl_t  = 1.2;                       // 接着面(フランジ)の厚み
led_p = [2.00, 1.84];  led_c = [44.95, 11.25];
fence_w = 0.6;
well_z = lens_z0 + lens_t + lens_rl;

// QR
// QR: 地図の窓と同じ幅で、地図の真下(基板座標では上)に
qr_quiet = 3;  qr_base = 1.0;  qr_dot = 0.6;   // 余白3マス(カバーの窓の縁がかかっても読めるように)
qr_mod = (mtx[2] - mtx[0]) / (qr_n + 2*qr_quiet);
qr_c   = [(mtx[0] + mtx[2]) / 2, mtx[3] + (zf - well_z) * tan(flare) * mtx_f[3] + 1.0 + (mtx[2] - mtx[0]) / 2];
qr_size = (qr_n + 2*qr_quiet) * qr_mod;

// 右側エリアのタイル(使う向きで右。基板座標では左)。黒い板＋白い文字、高さ1.0mmで白に交換
lab_w = 28.5;  lab_h = 39.0;
jp_font = "Noto Sans CJK JP:style=Black";   // 盛り上げ文字がつぶれないよう太め
label_style = 1;                             // 1: G/R/B の説明  2: 線だけの地球儀
base_style  = 1;                             // 組立図の台座 1: base  2: base_slim

// ---------- 前面カバー(かぶせ式) ----------
cov_t   = 3.0;     // 板の厚み
skirt_d = 4.0;     // 本体の前端にかぶさる深さ
skirt_t = 1.6;     // かぶさる縁の厚み
cov_clr = 0.15;    // 本体との隙間(きつい/ゆるいはここで調整)
pk_d    = 1.8;     // 差し込みポケットの深さ(タイル1.6mm + 0.2)
pk_c    = 0.3;     // ポケットの横の余裕
qr_lip  = 0.7;     // QRの窓の縁のかかり
lab_lip = 1.0;     // 右側パネルの窓の縁のかかり
cx0 = bx0 - cov_clr - skirt_t;  cx1 = bx1 + cov_clr + skirt_t;
cy0 = by0 - cov_clr - skirt_t;  cy1 = by1 + cov_clr + skirt_t;
// 右側パネルの中心(基板座標): 地図の窓の端(カバー表面)とカバーの端のちょうど中央
lab_c = [(mrect(zf + cov_t)[0] + cx0) / 2, 6.8 + lab_h/2];
// カバーの抜け止め(スナップ): カバーの縁の内側に三角の山、本体の外壁にV溝。4辺に1か所ずつ
sn_h   = 0.40;     // 山の高さ(きつい/ゆるいはここで調整)
sn_w   = 1.2;      // 山の幅(前後方向)
sn_gd  = 0.45;     // 本体側の溝の深さ
sn_z   = zf - 2.6; // 山の中心(本体の前端から2.6mm奥)
// 位置 [辺, 始点, 終点]。辺: 0=左(x=bx0) 1=右(x=bx1) 2=下(y=by0) 3=上(y=by1)。USB側面の穴と差し込み口を避ける
sn_pos = [[0, 1, 27], [1, 14, 40], [2, 35, 60], [3, 0, 25]];
// QRの抜け止め(返し): 差し込み口の両端に山、タイルの下端近くの両端に突起
lt_w   = 1.5;      // 山の幅(差し込み口の両端。QRの白い余白の外側)
lt_len = 1.6;      // 山の長さ(差し込む方向)
lt_h   = 0.4;      // 山の高さ。タイルの突起(0.6mm)との重なり = lt_h - (pk_d - qr_base - qr_dot) = 0.2mm
// QRは下から差し込むので、重さで台座の受け口の底まで滑る。底で止まったときにQRが窓に収まるよう、白地を下へ延ばす
qr_ext = (cy1 + 0.25) - (qr_c[1] - qr_size/2) - qr_size;   // ポケットの奥には0.3mmの余裕が残る

// ---------- 台座 ----------
yy_low = by0 - (cy1 - by1);       // 180°回したとき一番下に来る面(基板座標の上端側)
h0     = 2 - (yy_low * cos(lean) + z_bk0 * sin(lean));   // 一番低い点が床から2mm
sock_h = 10;                      // 受け口の高さ
base_t = 4;

module place() { translate([0, 0, h0]) rotate([-lean, 0, 0]) rotate([90, 0, 0]) children(); }
// 使う向き: 基板を180°回す(USBが右下、地図が上)
module placeR() { place() translate([bx0 + bx1, by0 + by1, 0]) rotate([0, 0, 180]) children(); }
module box_rect(m, z0, z1, y1 = by1) translate([bx0 - m, by0 - m, z0 - m]) cube([bx1 - bx0 + 2*m, y1 - by0 + 2*m, z1 - z0 + 2*m]);

// ============================================================
//  本体(箱)
// ============================================================
module box() {
  difference() {
    union() {
      difference() {
        translate([bx0, by0, z_bk0]) cube([bx1 - bx0, by1 - by0, zf - z_bk0]);
        translate([-clr - bay_w, -clr, z_bk1]) cube([bw + 2*clr + bay_w, bh + 2*clr, 100]);
      }
      for (h = holes) translate([h[0], h[1], z_bk1]) cylinder(d = 6, h = so_h);
    }
    for (h = holes) translate([h[0], h[1], 0]) {                                            // M3 下穴(M3×18〜20 の皿ネジ)
      translate([0, 0, z_bk0 + 0.4]) cylinder(d = pilot_d, h = 20);
      translate([0, 0, -1.0]) cylinder(d1 = pilot_d, d2 = 3.6, h = 1.01);                   // 入口の面取り(ネジ先を導く)
    }
    translate([bx0 - 1, usb_y - 8, -3]) cube([wall + 2, 16, 13]);                           // USB-C 側面(他のL字ケーブル用)
    translate([-clr - bay_w + 0.5, usb_y - 7, z_bk0 - 1]) cube([bay_w - 0.5, 14, plate + 2]);  // 背面(平形の角度付きケーブル用)
    if (qwiic_open) translate([bx1 - wall - 1, qwiic_c - 5, pcb - 0.5]) cube([wall + 2, 10, 6]);    // Qwiic(幅10mm)
    for (x = [20:5:60]) translate([x, by0 - 1, z_bk1 + 2]) cube([2.4, wall + 2, 6]);        // 放熱(見る向きで上の壁)
    for (y = [24:4.5:42]) translate([24, y, z_bk0 - 1]) cube([24, 2.2, plate + 2]);         // 放熱(背面)
    for (q = sn_pos) snap_bar(q, sn_gd, sn_w + 0.3, 1.0, true);                             // カバーの抜け止めのV溝
  }
}

// スナップの山/溝。三角柱。inward=true で本体の壁に食い込む向き(溝)、false でカバーの縁から内側へ出る向き(山)
//   q = [辺, 始点, 終点], h = 高さ(深さ), w = 幅(Z方向), ext = 両端の延長, groove = 溝か
module snap_bar(q, h, w, ext, groove) {
  a = q[1] - ext;  len = q[2] - q[1] + 2*ext;
  off = groove ? 0 : cov_clr;                       // 山はカバーの縁の内面(本体から cov_clr 離れた面)から出る
  if (q[0] == 0) translate([bx0, a, sn_z]) rotate([0, 0, 90])  prism_x(len, off, h, w);
  if (q[0] == 1) translate([bx1, a, sn_z]) rotate([0, 0, 90])  mirror([0, 1, 0]) prism_x(len, off, h, w);
  if (q[0] == 2) translate([a, by0, sn_z]) mirror([0, 1, 0]) prism_x(len, off, h, w);
  if (q[0] == 3) translate([a, by1, sn_z]) prism_x(len, off, h, w);
}
// X方向に長い三角柱。Y=+off の面(壁の外)から Y=off-h(壁の中)へ向かう山
module prism_x(len, off, h, w) rotate([90, 0, 90]) linear_extrude(len) polygon([[off + 0.01, -w/2], [off - h, 0], [off + 0.01, w/2]]);

// ============================================================
//  前面パネル
// ============================================================
// 地図の窓の、高さ z での開口 [x0, y0, x1, y1]
//   右: 奥から斜面 / 左: mz1 まで垂直、そこから斜面(正面 zf での開き幅を右と同じに) / 上(基板座標): zf まで斜面、カバーの中は垂直(QRがあるため)
//   下(基板座標。ヘッダ側): 前面パネルの中は垂直(板でヘッダを隠す)、カバーの中は手前に開く
function mrect(z) = let(k = tan(flare), side = (zf - well_z) * k * mtx_f[2])
  [ mtx[0] - (z > mz1 ? (z - mz1) * side / (zf - mz1) : 0),
    mtx[1] - (z > zf ? (z - zf) * k : 0),
    mtx[2] + (z - well_z) * k * mtx_f[2],
    mtx[3] + (min(z, zf) - well_z) * k * mtx_f[3] ];
module mtx_hole() {
  hull() { slab(mrect(well_z), 0, well_z - 0.2, 0.01); slab(mrect(mz1), 0, mz1, 0.01); }
  hull() { slab(mrect(mz1), 0, mz1 - 0.01, 0.01);      slab(mrect(zf), 0, zf + 0.2, 0.01); }
}
module mtx_tunnel() {
  difference() {
    union() {
      hull() { slab(mrect(well_z), tun_t, well_z, 0.01); slab(mrect(mz1), tun_t, mz1, 0.01); }
      hull() { slab(mrect(mz1), tun_t, mz1 - 0.01, 0.01); slab(mrect(zf), tun_t, zf - 0.01, 0.01); }
    }
    mtx_hole();
    translate([mtx[0] - 50, mtx[1] - 60, well_z - 1]) cube([200, 60, z_top - well_z + 1]);   // ヘッダ側は壁なし
  }
}
function wide(r, f) = let(e = (zf - well_z) * tan(flare)) [r[0] - e*f[0], r[1] - e*f[1], r[2] + e*f[2], r[3] + e*f[3]];
module slab(q, d, z, h) translate([q[0] - d, q[1] - d, z]) cube([q[2] - q[0] + 2*d, q[3] - q[1] + 2*d, h]);
module tunnel(r, f, open_bottom = false, open_top = false) {
  w = wide(r, f);
  difference() {
    hull() { slab(r, tun_t, well_z, 0.01); slab(w, tun_t, zf - 0.01, 0.01); }
    hull() { slab(r, 0, well_z - 0.1, 0.01); slab(w, 0, zf + 0.1, 0.01); }
    if (open_bottom) translate([r[0] - 50, r[1] - 60, well_z - 1]) cube([200, 60, z_top - well_z + 1]);
    if (open_top)    translate([r[0] - 50, r[3], well_z - 1]) cube([200, 60, z_top - well_z + 1]);   // ヘッダ側は壁なし
  }
}
module tunnel_hole(r, f) { w = wide(r, f); hull() { slab(r, 0, well_z - 0.2, 0.01); slab(w, 0, zf + 0.2, 0.01); } }

// 前面パネルの柱(基板の取付穴の上)。周りの部品を避けて削る
module post(i) {
  h = holes[i];
  difference() {
    translate([h[0], h[1], pcb]) cylinder(d = post_d, h = z_top - pcb + 0.01);
    if (i == 0) {                                        // 右に上ヘッダ、下にJCTL
      translate([hdr_top[0] - 0.15, h[1] - 10, 0]) cube([10, 20, 30]);
      translate([h[0] - 10, jctl[3] + 0.2 - 20, 0]) cube([20, 20, 30]);
    }
    if (i == 1) translate([h[0] - 10, wifi[1] - 0.2, 0]) cube([20, 10, pcb + wifi[4] + 0.5]);     // 上にWi-Fiモジュール
    if (i == 3) translate([h[0] - 10, qwiic[1] - 0.2, 0]) cube([20, 10, pcb + qwiic[4] + 0.5]);   // 上にQwiic
  }
}

module bezel() {
  difference() {
    union() {
      translate([-bz_in, -bz_in, z_top]) cube([bw + 2*bz_in, bh + 2*bz_in, bez_t]);
      intersection() {
        union() { mtx_tunnel(); tunnel(rgb, rgb_f, open_top = true); }
        translate([-50, -50, well_z]) cube([200, 200, z_top - well_z + 0.01]);
      }
      for (i = [0:3]) post(i);
      // 陸地パネルの接着面(フランジ): トンネルの奥の縁を外へ張り出す。印刷時に浮かないよう斜めに肉付け
      fx1 = lens[2] + 0.1 + fence_w;  fy1 = lens[3] + 0.1 + fence_w;  zw = well_z + gl_t + 3.0;
      hull() {                                                           // 上(基板座標)
        translate([mtx[0] - tun_t, mtx[3], well_z]) cube([fx1 - (mtx[0] - tun_t), fy1 - mtx[3], gl_t]);
        translate([mtx[0] - tun_t, mtx[3], zw]) cube([mrect(zw)[2] + tun_t - (mtx[0] - tun_t), mrect(zw)[3] + tun_t - mtx[3], 0.01]);
      }
      hull() {                                                           // 右
        translate([mtx[2], mtx[1], well_z]) cube([fx1 - mtx[2], fy1 - mtx[1], gl_t]);
        translate([mtx[2], mtx[1], zw]) cube([mrect(zw)[2] + tun_t - mtx[2], mrect(zw)[3] + tun_t - mtx[1], 0.01]);
      }
      // 陸地パネルの突き当て(右と上)。接着面の外周
      translate([lens[2] + 0.1, lens[1], lens_z0]) cube([fence_w, fy1 - lens[1], well_z - lens_z0 + 0.01]);
      translate([lens[0], lens[3] + 0.1, lens_z0]) cube([fx1 - lens[0], fence_w, well_z - lens_z0 + 0.01]);
    }
    mtx_hole();  tunnel_hole(rgb, rgb_f);
    translate([btn[0], btn[1], z_top - 1]) cylinder(d = 6, h = 10);           // 電源ボタン(カバーを外して細い棒で押す)
    for (h = holes) translate([h[0], h[1], 0]) {
      cylinder(d = 3.4, h = 30);
      translate([0, 0, zf - 1.6]) cylinder(d1 = 3.4, d2 = 6.6, h = 1.61);     // 皿ネジ
    }
  }
}

// ============================================================
//  前面カバー
// ============================================================
module cover() {
  zc = zf + cov_t;
  ql = qr_c[0] - qr_size/2 - pk_c;  qr_r = qr_c[0] + qr_size/2 + pk_c;
  qb = qr_c[1] - qr_size/2 - pk_c;  qt   = qr_c[1] + qr_size/2 + pk_c;
  ll = lab_c[0] - lab_w/2 - pk_c;   lr   = lab_c[0] + lab_w/2 + pk_c;
  lb = lab_c[1] - lab_h/2 - pk_c;   lt   = lab_c[1] + lab_h/2 + pk_c;
  // 抜け止めの山(カバーの縁の内側)
  for (q = sn_pos) snap_bar(q, sn_h + cov_clr, sn_w, 0, false);
  // QRの返し(差し込み口の両端。入口側と奥側の両方が斜面)
  for (x = [ql, qr_r - lt_w]) hull() {
    translate([x, cy1 - lt_len, zf + pk_d]) cube([lt_w, lt_len, 0.01]);
    translate([x, cy1 - lt_len/2 - 0.1, zf + pk_d - lt_h]) cube([lt_w, 0.2, 0.01]);
  }
  difference() {
    union() {
      translate([cx0, cy0, zf]) cube([cx1 - cx0, cy1 - cy0, cov_t]);
      difference() {                                                   // かぶさる縁
        translate([cx0, cy0, zf - skirt_d]) cube([cx1 - cx0, cy1 - cy0, skirt_d + 0.01]);
        translate([bx0 - cov_clr, by0 - cov_clr, zf - skirt_d - 1]) cube([bx1 - bx0 + 2*cov_clr, by1 - by0 + 2*cov_clr, skirt_d + 1]);
      }
    }
    // 地図の開口: 前面パネルの斜面を延長(左右と、ヘッダ側)。電源ボタンの穴はなし
    hull() { slab(mrect(zf), 0, zf - 0.1, 0.01); slab(mrect(zc), 0, zc + 0.1, 0.01); }
    // RGB LED の開口
    w2 = wide(rgb, rgb_f);                                  // ヘッダ側(基板座標で +Y)は手前へ斜めに開く
    hull() { slab(w2, 0, zf - 0.1, 0.01); slab([w2[0], w2[1], w2[2], w2[3] + cov_t * tan(flare)], 0, zc + 0.1, 0.01); }
    // QR: ポケット(裏側) + 窓 + 下(基板座標で +Y)へ抜ける差し込み口
    translate([ql, qb, zf - 0.01]) cube([qr_r - ql, qt - qb, pk_d + 0.01]);
    translate([ql, qt - 1, zf - skirt_d - 1]) cube([qr_r - ql, cy1 - qt + 2, skirt_d + pk_d + 1]);
    translate([ql + pk_c + qr_lip, qb + pk_c + qr_lip, zf]) cube([qr_size - 2*qr_lip, qr_size - 2*qr_lip, cov_t + 1]);
    // 右側パネル: ポケット + 窓 + 上(基板座標で -Y)へ抜ける差し込み口
    translate([ll, lb, zf - 0.01]) cube([lr - ll, lt - lb, pk_d + 0.01]);
    translate([ll, cy0 - 1, zf - skirt_d - 1]) cube([lr - ll, lb - cy0 + 2, skirt_d + pk_d + 1]);
    translate([ll + pk_c + lab_lip, lb + pk_c + lab_lip, zf]) cube([lab_w - 2*lab_lip, lab_h - 2*lab_lip, cov_t + 1]);
  }
}

// ============================================================
//  陸地パネル / QRタイル
// ============================================================
module land_lens_local() {
  mw = 13 * led_p[0];
  mh = 8 * led_p[1];
  translate([lens[0], lens[1], lens_z0 + lens_rl]) cube([lens[2] - lens[0], lens[3] - lens[1], lens_t]);
  intersection() {
    translate([led_c[0], led_c[1], lens_z0]) rotate([0, 0, 180]) translate([-mw/2, -mh/2, 0])   // 180°回して見る向きで正立
      linear_extrude(lens_rl + 0.01) for (poly = coast) polygon([for (q = poly) [q[0]*mw, q[1]*mh]]);
    translate([lens[0], lens[1], lens_z0 - 1]) cube([lens[2] - lens[0], lens[3] - lens[1], 5]);
  }
}
module land_lens() { translate([0, 0, lens_z0 + lens_rl + lens_t]) rotate([180, 0, 0]) land_lens_local(); }

// 案2: 陸地の凸を表(見る側)に。裏は平ら。外周の表面は案1と同じ高さ(突き当てとの接着面)で、凸だけが開口の中へ出る
module land_lens_front_local() {
  mw = 13 * led_p[0];
  mh = 8 * led_p[1];
  translate([lens[0], lens[1], lens_z0 + lens_rl]) cube([lens[2] - lens[0], lens[3] - lens[1], lens_t]);
  intersection() {
    translate([led_c[0], led_c[1], lens_z0 + lens_rl + lens_t - 0.01]) rotate([0, 0, 180]) translate([-mw/2, -mh/2, 0])
      linear_extrude(lens_rl + 0.01) for (poly = coast) polygon([for (q = poly) [q[0]*mw, q[1]*mh]]);
    translate([lens[0], lens[1], lens_z0 - 1]) cube([lens[2] - lens[0], lens[3] - lens[1], 5]);
  }
}
module land_lens_front() { translate([0, 0, -(lens_z0 + lens_rl)]) land_lens_front_local(); }   // 平らな裏を下にして印刷

module qr_dots() {
  for (r = [0:qr_n-1]) for (c = [0:qr_n-1]) if (qr[r][c] == "1")
    translate([(qr_quiet + c) * qr_mod, (qr_quiet + qr_n - 1 - r) * qr_mod, qr_base - 0.01])
      cube([qr_mod + 0.01, qr_mod + 0.01, qr_dot + 0.01]);
}
// 差し込む向き: 白地が長い辺を先に(下側に)して、カバーの下から入れる
// 返しに掛かる突起(タイルの下端近くの両端)。台座に載せた状態で、山の0.2mm奥に来る位置
module qr_latch() {
  y0 = -qr_ext + 0.25 + lt_len + 0.2;
  for (x = [0.1, qr_size - 1.3]) translate([x, y0, qr_base - 0.01]) cube([1.2, 1.5, qr_dot + 0.01]);
}
module qr_tile() { translate([0, -qr_ext, 0]) cube([qr_size, qr_size + qr_ext, qr_base]); qr_dots(); qr_latch(); }
// 紙のQR用の下敷き板。両端は返しの下を通るよう 1.0mm、中央は 1.5mm(紙を貼って 1.6mm)
module qr_spacer() {
  translate([0, -qr_ext, 0]) cube([qr_size, qr_size + qr_ext, qr_base]);
  translate([lt_w + 0.2, -qr_ext, 0]) cube([qr_size - 2*(lt_w + 0.2), qr_size + qr_ext, 1.5]);
  qr_latch();
}

// 右側のタイル。使う向きで正立した座標(左下が原点)
module label_marks() {
  translate([0, 0, qr_base - 0.01]) linear_extrude(qr_dot + 0.01) {
    translate([lab_w/2, 30.0]) text("GeoCoro", size = 4.2, font = jp_font, halign = "center", valign = "center");
    // 普段の運用状態の順。色は1文字(G=緑, R=赤, B=青)
    rows = [["G", "LIVE"], ["R", "QUAKE"], ["B", "DEMO"]];
    tx = 4.17;                                  // 表の左端(一番長い「R QUAKE」が中央に来る位置)
    for (i = [0:2]) {
      y = 19.5 - i * 6.5;
      translate([tx, y])       text(rows[i][0], size = 3.2, font = jp_font, valign = "center");
      translate([tx + 4.8, y]) text(rows[i][1], size = 3.2, font = jp_font, valign = "center");
    }
  }
}
// 案2: ロゴ＋線だけの地球儀
module label2_marks() {
  translate([0, 0, qr_base - 0.01]) linear_extrude(qr_dot + 0.01) {
    translate([lab_w/2, 32.0]) text("GeoCoro", size = 4.2, font = jp_font, halign = "center", valign = "center");
    translate([lab_w/2, 14.4]) globe2d();
  }
}
module label_tile()  { cube([lab_w, lab_h, qr_base]); label_marks(); }
module label2_tile() { cube([lab_w, lab_h, qr_base]); label2_marks(); }
module label_any_marks() { if (label_style == 2) label2_marks(); else label_marks(); }

// ============================================================
//  台座: 箱を20°で差し込む受け口 + ケーブルを掛ける柱
// ============================================================
// 床面での奥行き(世界座標 Y)と左右
fy0 = -(zf + cov_t) * cos(lean) + yy_low * sin(lean) - 3;
fy1 = -z_bk0 * cos(lean) + yy_low * sin(lean) + 3;
wx0 = bx0 + bx1 - cx1;  wx1 = bx0 + bx1 - cx0;    // 180°回したときの左右(USB側が右)
gx0 = wx0 - 8;   gx1 = wx1 + 24;      // 右はケーブルの通り道
gy0 = fy0 - 8;   gy1 = fy1 + 44;      // 後ろはケーブルを掛ける場所
cx  = (wx0 + wx1) / 2;

// 受け口の外側: 傾いた枠の足元を床まで垂直に埋める(下向きの張り出しが出ないように)
module socket_block() {
  linear_extrude(sock_h) projection() intersection() {
    placeR() env_rect(2.4, cy1 - 30, cy1);
    translate([-500, -500, 0]) cube([1000, 1000, sock_h]);
  }
}
module env_rect(m, ylo, yhi) translate([cx0 - m, ylo - m, z_bk0 - m]) cube([cx1 - cx0 + 2*m, yhi - ylo + 2*m, zf + cov_t - z_bk0 + 2*m]);

module base() {
  difference() {
    union() {
      translate([gx0, gy0, 0]) cube([gx1 - gx0, gy1 - gy0, base_t]);
      socket_block();                                    // 受け口の外側(床まで埋めて張り出しをなくす)
      for (p = [[wx1 + 12, fy1 + 6], [wx1 + 4, fy1 + 15], [wx1 + 12, fy1 + 24], [cx + 14, fy1 + 33], [cx + 4, fy1 + 40]])
        translate([p[0], p[1], 0]) cylinder(d = 6, h = base_t + 9);
    }
    placeR() env_rect(0.25, cy0 - 100, cy1);             // 受け口(本体＋カバーが上から入る)
    translate([0, 0, -50]) cube([1000, 1000, 100], center = true);
    for (x = [gx0 + 8, gx1 - 8], y = [gy0 + 8, gy1 - 8]) translate([x, y, -1]) cylinder(d = 10, h = 2);
  }
}

// ============================================================
//  台座(スリム): 背面から出す平形ケーブル用。本体と同じ幅で左右対称
// ============================================================
sl_m     = 3;       // 左右の余白
sl_front = 4;       // 前の余白
sl_back  = 22;      // 後ろの張り出し(傾けた本体の重心を支える)
sl_t     = 6;       // 板の厚み(ケーブルの溝の分だけ厚く)
gr_w     = 7.0;     // ケーブルの溝の幅(平形ケーブル 約5.2mm)
gr_d     = 4.0;     // 溝の深さ
slit_w   = 2.0;     // 押さえの中央のスリット幅。ケーブルを縦にしてここから溝へ落とし、溝の中で寝かせる
// 押さえは下面が斜め(溝の底の端からスリットの縁まで)。片持ちの庇にならないのでサポート不要
sx0 = wx0 - sl_m;   sx1 = wx1 + sl_m;
sy0 = fy0 - sl_front;   sy1 = fy1 + sl_back;
// 背面の出口の真下(世界座標)から後ろ中央へ
slot_x = bx0 + bx1 - (-clr - bay_w/2 - 0.25);
gr_pts = [[slot_x, fy1 + 1], [slot_x, fy1 + 7], [cx, sy1 - 7], [cx, sy1 + 1]];

module groove_path(w) {
  for (i = [0:len(gr_pts) - 2]) hull() {
    translate(gr_pts[i]) circle(d = w);
    translate(gr_pts[i + 1]) circle(d = w);
  }
}
module base_slim() {
  difference() {
    union() {
      translate([sx0, sy0, 0]) cube([sx1 - sx0, sy1 - sy0, sl_t]);
      socket_block();                                    // 受け口の外側(床まで埋めて張り出しをなくす)
    }
    placeR() env_rect(0.25, cy0 - 100, cy1);             // 受け口
    translate([0, 0, -50]) cube([1000, 1000, 100], center = true);
    translate([0, 0, sl_t - gr_d]) linear_extrude(sock_h + 1) groove_path(gr_w);   // ケーブルの溝(受け口の壁にかかる所は上まで抜く)
    for (x = [sx0 + 8, sx1 - 8], y = [sy0 + 8, sy1 - 8]) translate([x, y, -1]) cylinder(d = 10, h = 2);  // ゴム足
  }
  // 溝の押さえ(2か所)。中央にスリット、下面は斜め(サポート不要)
  fl = sl_t - gr_d;                                       // 溝の底
  for (k = [[1, 2, 0.5], [2, 3, 0.3]]) {
    a = gr_pts[k[0]];  b = gr_pts[k[1]];  t = k[2];
    q = a + (b - a) * t;  ang = atan2(b[1] - a[1], b[0] - a[0]);
    translate([q[0], q[1], 0]) rotate([0, 0, ang])
      for (sgn = [-1, 1]) hull() {                        // 左右の斜めの押さえ
        translate([-2, sgn > 0 ? gr_w/2 : -gr_w/2 - 0.01, fl]) cube([4, 0.01, 0.01]);
        translate([-2, sgn > 0 ? slit_w/2 : -gr_w/2 - 0.01, sl_t - 0.01]) cube([4, gr_w/2 - slit_w/2 + 0.01, 0.01]);
      }
  }
}

// ============================================================
//  確認用
// ============================================================
module part_box(r) translate([r[0], r[1], pcb]) cube([r[2] - r[0], r[3] - r[1], r[4]]);
module board_keepout() {
  cube([bw, bh, pcb]);
  for (r = [hdr_bot, hdr_top, jctl, wifi, qwiic, jspi, induct, soc]) part_box(r);
  translate([-1, usb_y - 4.5, pcb]) cube([7.5, 9, 3.3]);
  translate([mtx[0] + 0.3, 4.3, pcb]) cube([28, 15.2, 0.6]);       // LED
  translate([59.4, 4.0, pcb]) cube([2.1, 15, 0.8]);                 // マトリクス右の抵抗
}
module board_dummy() {
  color("#1E4D7A") cube([bw, bh, pcb]);
  color("#222") for (r = [hdr_bot, hdr_top, jctl, jspi]) part_box(r);
  color("#ddd") part_box(wifi);  color("#ccc") part_box(qwiic);  color("#555") part_box(induct);
  color("#9EC9FF") translate([mtx[0] + 0.3, 4.3, pcb]) cube([28, 15.2, 0.6]);
  color("#B6F") translate([65.3, 40.6, pcb]) cube([1.2, 6.8, 0.6]);
  color("#AAA") translate([-1, usb_y - 4.5, pcb]) cube([7.5, 9, 3.3]);
}

if (part == "box")   box();
if (part == "bezel") bezel();
if (part == "lens")  land_lens();
if (part == "lens_front") land_lens_front();
if (part == "qr")    qr_tile();
if (part == "label")  label_tile();
if (part == "label2") label2_tile();
if (part == "base")  base();
if (part == "base_slim") base_slim();
if (part == "cover") cover();
if (part == "qr_spacer") qr_spacer();
if (part == "all") {
  color("#3A3A3A") placeR() box();
  color("#222") placeR() bezel();
  color("#1a1a1a") placeR() cover();
  color("white") placeR() land_lens_local();
  color("#555") if (base_style == 2) base_slim(); else base();
  placeR() board_dummy();
  placeR() translate([qr_c[0] - qr_size/2, qr_c[1] - qr_size/2, zf]) { color("white") cube([qr_size, qr_size, qr_base]); color("black") qr_dots(); }
  placeR() translate([lab_c[0], lab_c[1], zf]) rotate([0, 0, 180]) translate([-lab_w/2, -lab_h/2, 0]) { color("#111") cube([lab_w, lab_h, qr_base]); color("white") label_any_marks(); }
}
// 正面から見た完成イメージ(使う向き)
if (part == "front") {
  translate([bx0 + bx1, by0 + by1, 0]) rotate([0, 0, 180]) {
    color("#1b1b1b") box();
    color("#1b1b1b") cover();
    color("#EDEDED") land_lens_local();
    color("#1E4D7A") cube([bw, bh, pcb]);
    color("#2a2a2a") bezel();
    translate([qr_c[0] - qr_size/2, qr_c[1] - qr_size/2, zf + 0.1]) { color("white") cube([qr_size, qr_size, qr_base]); color("black") qr_dots(); }
    translate([lab_c[0], lab_c[1], zf + 0.1]) rotate([0, 0, 180]) translate([-lab_w/2, -lab_h/2, 0]) { color("#111") cube([lab_w, lab_h, qr_base]); color("white") label_any_marks(); }
  }
}
