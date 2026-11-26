// GeoCoro — MCU側 (Arduino UNO Q, STM32)
// Linux側から Bridge.call("quake", x*100, y*100, mag*10) で届いた震源を、
// 13×8のLEDマトリクスに波紋として描く。描画は30fpsで独立して回す。

#include <Arduino_RouterBridge.h>
#include <Arduino_LED_Matrix.h>
#include <math.h>

Arduino_LED_Matrix matrix;

const uint8_t COLS = 13, ROWS = 8, LEVELS = 7;
// ケースに入れて USB が右下に来る向き(基板を180°回した向き)で使うので、表示も180°回す
const bool FLIP_180 = true;
// 明るさ(0〜7)。明るい部屋でも見えるよう、陸地と日本を底上げ。暗い部屋で眩しければ下げる
const uint8_t LAND_LV   = 2;  // 陸地
const uint8_t JAPAN_LV  = 3;  // 日本(静かなときは 3〜5 でゆっくり呼吸する)
const uint8_t STEADY_LV = 6;  // 発生から1時間以内の地震の震源: 点灯
const uint8_t BLINK_LV  = 7;  // 発生から10分以内の地震の震源: 点滅(日本の呼吸より明るく)
const uint16_t BLINK_MS = 500; // 点滅の半周期(500 → 毎秒1回)

// 太平洋中心(東経140°)、北76°〜南60°。0=海 1=陸 2=日本
const uint8_t LAND[104] = {
  1,0,1,1,1,1,1,1,1,1,1,1,1,
  0,1,1,1,1,1,1,0,0,0,1,1,0,
  0,1,1,1,1,1,2,0,0,0,1,1,0,
  0,1,1,1,1,1,0,0,0,0,0,0,0,
  0,1,1,0,0,0,0,0,0,0,0,1,1,
  0,0,1,0,0,0,1,0,0,0,0,0,1,
  0,0,0,0,0,0,1,0,0,0,0,0,1,
  0,0,0,0,0,0,0,0,0,0,0,0,0
};

struct Ripple {
  bool on;
  float x, y;        // 震源のLED座標(小数)
  float R, life, amp;
  uint32_t t0;       // 発生時刻(ms)
};
const uint8_t MAX_RIPPLES = 8;
Ripple rip[MAX_RIPPLES];
uint8_t frame[104];
uint8_t shown[104];
uint32_t lastQuake = 0;
uint8_t mark[104];            // 直近の地震の印。0=なし 1=点灯 2=点滅 (Linux側が Bridge.call("mark", 番号, 状態) で指示)

// 番号 = 行×13 + 列(回転前の座標)。番号が負なら全消去
void setMark(int idx, int mode) {
  if (idx < 0) { for (int i = 0; i < 104; i++) mark[i] = 0; return; }
  if (idx < 104) mark[idx] = (uint8_t)mode;
}

// ---- Linux側から呼ばれる (整数で受け取り、ここで小数に戻す) ----
//   x100 = LED座標x × 100, y100 = LED座標y × 100, mag10 = マグニチュード × 10
void quake(int x100, int y100, int mag10) {
  float x = x100 / 100.0f, y = y100 / 100.0f, mag = mag10 / 10.0f;
  // 空きスロット、なければ一番古いものを上書き
  int slot = -1; uint32_t oldest = 0xFFFFFFFF;
  for (int i = 0; i < MAX_RIPPLES; i++) {
    if (!rip[i].on) { slot = i; break; }
    if (rip[i].t0 < oldest) { oldest = rip[i].t0; slot = i; }
  }
  Ripple &r = rip[slot];
  r.on = true; r.x = x; r.y = y; r.t0 = millis();
  // 小さな地震(M2〜3)でも見えるよう、半径・寿命・強さに下限を置く
  r.R    = max(1.0f, 0.8f + (mag - 2.5f) * 0.75f);         // 広がる半径(マス)
  r.life = max(1.6f, 1.4f + (mag - 2.5f) * 0.55f);         // 寿命(秒)
  r.amp  = constrain(0.6f + (mag - 2.5f) * 0.2f, 0.8f, 1.0f);
  lastQuake = r.t0;
}

// ---- RGB LED3・4 (Linux側から色と明るさを指示される) ----
//   c3, c4 = 赤 | 緑<<1 | 青<<2 、level = 0〜255。LEDは LOW で点灯
//   USE_PWM を false にすると明るさ調整なし(オン・オフのみ)。点かない場合に切り替える
const bool USE_PWM = false;
const int LED3[3] = {LED3_R, LED3_G, LED3_B};
const int LED4[3] = {LED4_R, LED4_G, LED4_B};

void ledWrite(int pin, bool on, int level) {
  if (!on)          digitalWrite(pin, HIGH);
  else if (USE_PWM) analogWrite(pin, 255 - level);   // LOWで点灯なので反転
  else              digitalWrite(pin, LOW);
}

void rgb34(int c3, int c4, int level) {
  for (int i = 0; i < 3; i++) {
    ledWrite(LED3[i], (c3 >> i) & 1, level);
    ledWrite(LED4[i], (c4 >> i) & 1, level);
  }
}

void setup() {
  matrix.begin();
  matrix.setGrayscaleBits(3);   // 0〜7 の8段階
  for (int i = 0; i < 3; i++) {
    pinMode(LED3[i], OUTPUT); digitalWrite(LED3[i], HIGH);
    pinMode(LED4[i], OUTPUT); digitalWrite(LED4[i], HIGH);
  }
  Bridge.begin();
  // provide_safe: loop() と同じ流れで実行する(波紋の配列やピン操作の競合を避ける)
  Bridge.provide_safe("quake", quake);
  Bridge.provide_safe("rgb34", rgb34);
  Bridge.provide_safe("mark", setMark);
}

void loop() {
  uint32_t now = millis();
  float acc[104] = {0};

  for (int i = 0; i < MAX_RIPPLES; i++) {
    Ripple &r = rip[i];
    if (!r.on) continue;
    float age = (now - r.t0) / 1000.0f;
    if (age >= r.life) { r.on = false; continue; }
    float p = age / r.life;
    float rad = r.R * (1.0f - (1.0f - p) * (1.0f - p));   // 速く広がってゆっくり止まる
    float amp = LEVELS * r.amp * (1.0f - p);
    for (int row = 0; row < ROWS; row++) {
      for (int col = 0; col < COLS; col++) {
        float dx = fabsf(col + 0.5f - r.x);
        if (dx > COLS - dx) dx = COLS - dx;                 // 東西はつながっている
        float dy = row + 0.5f - r.y;
        float d  = sqrtf(dx * dx + dy * dy);
        float v  = amp * expf(-((d - rad) * (d - rad)) / 0.5f);
        if (age < 0.3f) {                                   // 発生直後は震源が強く光る
          float flash = LEVELS * (1.0f - age / 0.3f) * expf(-(d * d) / 0.5f);
          if (flash > v) v = flash;
        }
        acc[row * COLS + col] += v;
      }
    }
  }

  // 5分以上静かなら、日本のマスがゆっくり呼吸する
  float breath = 0;
  if (now - lastQuake > 300000UL) breath = 1.0f + 1.0f * sinf(now / 1000.0f * 1.2f);   // 0〜2 → 日本は 3〜5
  bool blinkOn = (now / BLINK_MS) % 2 == 0;

  for (int i = 0; i < 104; i++) {
    uint8_t base = 0;
    if (LAND[i] == 1) base = LAND_LV;
    if (LAND[i] == 2) base = min((int)LEVELS, JAPAN_LV + (int)(breath + 0.5f));
    // 直近の地震の印(日本のマスでは呼吸より優先)。点滅の消えている間は陸地の明るさ(海なら消灯)
    if (mark[i] == 1) base = STEADY_LV;
    if (mark[i] == 2) base = blinkOn ? BLINK_LV : (LAND[i] ? LAND_LV : 0);
    int v = (int)(acc[i] + 0.5f);
    if (v > LEVELS) v = LEVELS;
    frame[i] = (v > base) ? v : base;
  }
  for (int i = 0; i < 104; i++) shown[i] = FLIP_180 ? frame[103 - i] : frame[i];
  matrix.draw(shown);
  delay(33);
}
