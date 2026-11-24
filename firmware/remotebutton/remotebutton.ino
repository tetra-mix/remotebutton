// RemoteButton firmware for Seeed Studio XIAO ESP32-C3
//
// Presses the PC's power / reset switch through photo-MOS relays (TLP225A) and
// reads the motherboard power LED through a photocoupler (PS817), so the PC
// can be switched on, shut down, reset and monitored over Wi-Fi.
//
// Board: "XIAO_ESP32C3" (esp32 by Espressif Systems, Arduino core 3.x or later;
//        build-tested with 4.0.0. Core 2.0.x is supported by the LEDC wrapper but untested)
// Libraries: only those bundled with the ESP32 Arduino core.
// See docs/ in the repository for wiring, usage and the HTTP API.

#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <DNSServer.h>
#include <ESPmDNS.h>
#include <Preferences.h>
#include <ArduinoOTA.h>
#include <esp_timer.h>

#include "config.h"
#include "types.h"
#include "web_pages.h"

// ===========================================================================
// Settings (stored in NVS)
// ===========================================================================
struct Settings {
  String ssid;
  String pass;
  String hostname;
  String webUser;
  String webPass;
  uint8_t brightness;
};

static Settings cfg;
static Preferences prefs;

static void loadSettings() {
  prefs.begin("rb", true);
  cfg.ssid = prefs.getString("ssid", "");
  cfg.pass = prefs.getString("pass", "");
  cfg.hostname = prefs.getString("host", DEFAULT_HOSTNAME);
  cfg.webUser = prefs.getString("wuser", DEFAULT_WEB_USER);
  cfg.webPass = prefs.getString("wpass", "");
  cfg.brightness = prefs.getUChar("bright", LED_DEFAULT_BRIGHTNESS);
  prefs.end();
}

static void saveSettings() {
  prefs.begin("rb", false);
  prefs.putString("ssid", cfg.ssid);
  prefs.putString("pass", cfg.pass);
  prefs.putString("host", cfg.hostname);
  prefs.putString("wuser", cfg.webUser);
  prefs.putString("wpass", cfg.webPass);
  prefs.putUChar("bright", cfg.brightness);
  prefs.end();
}

static void clearSettings() {
  prefs.begin("rb", false);
  prefs.clear();
  prefs.end();
}

// ===========================================================================
// Button outputs (TLP225A via 2SC1815)
// ===========================================================================
static volatile Btn pressBtn = Btn::None;   // currently pressed button
static volatile bool releasedFlag = false;  // set by the release timer
static uint32_t pressStartMs = 0;
static uint32_t pressDurationMs = 0;
static uint32_t lastReleaseMs = 0;
static bool everReleased = false;
static esp_timer_handle_t releaseTimer = nullptr;

static String lastAction;
static uint32_t lastActionMs = 0;

static void outputsOff() {
  digitalWrite(PIN_PWR_BTN, LOW);
  digitalWrite(PIN_RST_BTN, LOW);
}

// Runs in the esp_timer task, so the press length does not depend on loop().
static void releaseTimerCb(void *) {
  outputsOff();
  releasedFlag = true;
}

static void initOutputs() {
  // Drive both relay outputs LOW as early as possible.
  digitalWrite(PIN_PWR_BTN, LOW);
  digitalWrite(PIN_RST_BTN, LOW);
  pinMode(PIN_PWR_BTN, OUTPUT);
  pinMode(PIN_RST_BTN, OUTPUT);
  outputsOff();

  esp_timer_create_args_t args = {};
  args.callback = releaseTimerCb;
  args.name = "btn_release";
  esp_timer_create(&args, &releaseTimer);
}

static const char *btnName(Btn b) {
  switch (b) {
    case Btn::Power: return "power";
    case Btn::Reset: return "reset";
    default: return "none";
  }
}

// Starts a non-blocking press. Returns false with a reason in err.
static bool startPress(Btn b, uint32_t ms, const char *label, String &err) {
  if (pressBtn != Btn::None) {
    err = "別のボタン操作を実行中です";
    return false;
  }
  if (everReleased && millis() - lastReleaseMs < PRESS_COOLDOWN_MS) {
    err = "操作の間隔が短すぎます。少し待ってから再試行してください";
    return false;
  }
  ms = constrain(ms, (uint32_t)MIN_PRESS_MS, (uint32_t)MAX_PRESS_MS);

  outputsOff();
  releasedFlag = false;
  pressBtn = b;
  pressStartMs = millis();
  pressDurationMs = ms;
  digitalWrite(b == Btn::Power ? PIN_PWR_BTN : PIN_RST_BTN, HIGH);
  esp_timer_start_once(releaseTimer, (uint64_t)ms * 1000ULL);

  lastAction = label;
  lastActionMs = millis();
  Serial.printf("[btn] %s: %s %lu ms\n", label, btnName(b), (unsigned long)ms);
  return true;
}

static void cancelPress() {
  if (releaseTimer) esp_timer_stop(releaseTimer);
  outputsOff();
  if (pressBtn != Btn::None) {
    pressBtn = Btn::None;
    lastReleaseMs = millis();
    everReleased = true;
  }
}

static void updatePress() {
  if (pressBtn == Btn::None) return;
  // Normal release comes from the timer. The elapsed-time check is a backup.
  if (releasedFlag || millis() - pressStartMs >= pressDurationMs + 50 ||
      millis() - pressStartMs >= MAX_PRESS_MS) {
    cancelPress();
    releasedFlag = false;
    Serial.println("[btn] released");
  }
}

// ===========================================================================
// PC state from the motherboard power LED (PS817)
// ===========================================================================
static const char *pcStateName(PcState s) {
  switch (s) {
    case PcState::Off: return "off";
    case PcState::On: return "on";
    case PcState::Sleep: return "sleep";
    default: return "unknown";
  }
}

static const uint8_t PLED_EDGE_BUF = 8;

static struct {
  bool raw = false;      // last sampled level (true = PLED lit)
  bool lit = false;      // debounced level
  uint32_t rawSince = 0;
  uint32_t lastSampleMs = 0;
  uint32_t lastEdgeMs = 0;
  uint32_t edges[PLED_EDGE_BUF] = {};
  uint8_t edgeHead = 0;
  uint8_t edgeCount = 0;
  PcState state = PcState::Unknown;
} pled;

static bool readPledLit() {
  return digitalRead(PIN_PLED_SENSE) == PLED_ACTIVE_LEVEL;
}

static void initPled() {
  // R8 (47k) is the pull-up; the internal pull-up is not needed.
  pinMode(PIN_PLED_SENSE, INPUT);
  uint32_t now = millis();
  pled.raw = pled.lit = readPledLit();
  pled.rawSince = now;
  pled.lastSampleMs = now;
  // Treat the level at boot as steady so the state is known immediately.
  pled.lastEdgeMs = now - PLED_STEADY_MS;
  pled.state = pled.lit ? PcState::On : PcState::Off;
}

static uint8_t recentPledEdges(uint32_t now) {
  uint8_t n = 0;
  for (uint8_t i = 0; i < pled.edgeCount; i++) {
    uint8_t idx = (pled.edgeHead + PLED_EDGE_BUF - 1 - i) % PLED_EDGE_BUF;
    if (now - pled.edges[idx] <= PLED_BLINK_WINDOW_MS) n++;
  }
  return n;
}

static void updatePled() {
  uint32_t now = millis();
  if (now - pled.lastSampleMs < PLED_SAMPLE_MS) return;
  pled.lastSampleMs = now;

  bool r = readPledLit();
  if (r != pled.raw) {
    pled.raw = r;
    pled.rawSince = now;
  }
  if (pled.raw != pled.lit && now - pled.rawSince >= PLED_DEBOUNCE_MS) {
    pled.lit = pled.raw;
    pled.lastEdgeMs = now;
    pled.edges[pled.edgeHead] = now;
    pled.edgeHead = (pled.edgeHead + 1) % PLED_EDGE_BUF;
    if (pled.edgeCount < PLED_EDGE_BUF) pled.edgeCount++;
  }

  PcState next = pled.state;
  if (now - pled.lastEdgeMs >= PLED_STEADY_MS) {
    next = pled.lit ? PcState::On : PcState::Off;
  } else if (recentPledEdges(now) >= PLED_BLINK_EDGES) {
    next = PcState::Sleep;
  }
  // Otherwise keep the previous state while the level settles.
  if (next != pled.state) {
    Serial.printf("[pc] %s -> %s\n", pcStateName(pled.state), pcStateName(next));
    pled.state = next;
  }
}

// ===========================================================================
// RGB status LED (OSTA5131A, common cathode)
// ===========================================================================
#if defined(ESP_ARDUINO_VERSION_MAJOR) && ESP_ARDUINO_VERSION_MAJOR >= 3
static void ledAttach(uint8_t pin, uint8_t) { ledcAttach(pin, LED_PWM_FREQ, LED_PWM_BITS); }
static void ledWrite(uint8_t pin, uint8_t, uint32_t duty) { ledcWrite(pin, duty); }
#else
static void ledAttach(uint8_t pin, uint8_t ch) {
  ledcSetup(ch, LED_PWM_FREQ, LED_PWM_BITS);
  ledcAttachPin(pin, ch);
}
static void ledWrite(uint8_t, uint8_t ch, uint32_t duty) { ledcWrite(ch, duty); }
#endif

static void initLed() {
  ledAttach(PIN_LED_R, 0);
  ledAttach(PIN_LED_G, 1);
  ledAttach(PIN_LED_B, 2);
}

static void ledSet(uint8_t r, uint8_t g, uint8_t b) {
  uint16_t k = cfg.brightness;
  ledWrite(PIN_LED_R, 0, (uint32_t)r * k / 255);
  ledWrite(PIN_LED_G, 1, (uint32_t)g * k / 255);
  ledWrite(PIN_LED_B, 2, (uint32_t)b * k / 255);
}

// ===========================================================================
// Network
// ===========================================================================
static WebServer server(HTTP_PORT);
static DNSServer dns;
static bool apActive = false;
static bool wifiEverConnected = false;
static bool wifiWasConnected = false;
static bool netServicesStarted = false;
static uint32_t wifiAttemptMs = 0;
static uint32_t wifiLostMs = 0;
static String apName;
static String csrfToken;
static uint32_t restartAtMs = 0;

static bool wifiConnected() { return WiFi.status() == WL_CONNECTED; }

static void startSetupAp() {
  if (apActive) return;
  WiFi.mode(WIFI_AP_STA);  // STA is needed for the network scan on the setup page
  WiFi.softAP(apName.c_str(), SETUP_AP_PASSWORD);
  dns.start(53, "*", WiFi.softAPIP());
  apActive = true;
  Serial.printf("[wifi] setup AP \"%s\" (pass: %s) http://%s/setup\n", apName.c_str(),
                SETUP_AP_PASSWORD, WiFi.softAPIP().toString().c_str());
}

static void stopSetupAp() {
  if (!apActive) return;
  dns.stop();
  WiFi.softAPdisconnect(true);
  WiFi.mode(WIFI_STA);
  apActive = false;
  Serial.println("[wifi] setup AP closed");
}

static void beginStation() {
  WiFi.begin(cfg.ssid.c_str(), cfg.pass.c_str());
  wifiAttemptMs = millis();
}

static void startWifi() {
  WiFi.persistent(false);
  uint64_t mac = ESP.getEfuseMac();  // byte 0 = first MAC byte
  char suffix[5];
  snprintf(suffix, sizeof(suffix), "%02X%02X", (unsigned)((mac >> 32) & 0xff),
           (unsigned)((mac >> 40) & 0xff));
  apName = String(SETUP_AP_PREFIX) + suffix;

  if (cfg.ssid.isEmpty()) {
    startSetupAp();
    return;
  }
  WiFi.setHostname(cfg.hostname.c_str());
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  beginStation();
  wifiLostMs = millis();
  Serial.printf("[wifi] connecting to \"%s\"\n", cfg.ssid.c_str());
}

static void startNetServices() {
  if (netServicesStarted) return;
  netServicesStarted = true;
  ArduinoOTA.setHostname(cfg.hostname.c_str());
  if (!cfg.webPass.isEmpty()) ArduinoOTA.setPassword(cfg.webPass.c_str());
  ArduinoOTA.onStart([]() {
    cancelPress();
    Serial.println("[ota] start");
  });
  ArduinoOTA.begin();  // also starts mDNS (<hostname>.local)
  MDNS.addService("http", "tcp", HTTP_PORT);
}

static void updateWifi() {
  if (apActive) dns.processNextRequest();
  if (cfg.ssid.isEmpty()) return;

  bool c = wifiConnected();
  uint32_t now = millis();
  if (c && !wifiWasConnected) {
    Serial.printf("[wifi] connected: %s  http://%s.local/\n", WiFi.localIP().toString().c_str(),
                  cfg.hostname.c_str());
    wifiEverConnected = true;
    startNetServices();
    if (apActive && WiFi.softAPgetStationNum() == 0) stopSetupAp();
  }
  if (!c && wifiWasConnected) {
    wifiLostMs = now;
    Serial.println("[wifi] disconnected");
  }
  wifiWasConnected = c;

  if (!c) {
    if (!apActive && now - wifiLostMs >= WIFI_CONNECT_TIMEOUT_MS) startSetupAp();
    if (now - wifiAttemptMs >= WIFI_CONNECT_TIMEOUT_MS) beginStation();  // retry
  } else if (apActive && WiFi.softAPgetStationNum() == 0 && now - wifiLostMs > 60000) {
    stopSetupAp();
  }
}

// ===========================================================================
// Web server
// ===========================================================================
static String htmlEscape(const String &s) {
  String o;
  o.reserve(s.length() + 8);
  for (size_t i = 0; i < s.length(); i++) {
    char c = s[i];
    switch (c) {
      case '&': o += "&amp;"; break;
      case '<': o += "&lt;"; break;
      case '>': o += "&gt;"; break;
      case '"': o += "&quot;"; break;
      case '\'': o += "&#39;"; break;
      default: o += c;
    }
  }
  return o;
}

static String jsonEscape(const String &s) {
  String o;
  o.reserve(s.length() + 4);
  for (size_t i = 0; i < s.length(); i++) {
    char c = s[i];
    if (c == '"' || c == '\\') { o += '\\'; o += c; }
    else if ((uint8_t)c < 0x20) { char b[8]; snprintf(b, sizeof(b), "\\u%04x", c); o += b; }
    else o += c;
  }
  return o;
}

static void sendJson(int code, const String &body) {
  server.sendHeader("Cache-Control", "no-store");
  server.send(code, "application/json; charset=utf-8", body);
}

static void sendResult(bool ok, const String &text, int code = 0) {
  if (code == 0) code = ok ? 200 : 409;
  sendJson(code, String("{\"ok\":") + (ok ? "true" : "false") + ",\"" + (ok ? "message" : "error") +
                     "\":\"" + jsonEscape(text) + "\"}");
}

// Basic auth. Before a web password has been set (first setup) everything is open,
// but the setup AP itself is WPA2-protected.
static bool checkAuth() {
  if (cfg.webPass.isEmpty()) return true;
  if (server.authenticate(cfg.webUser.c_str(), cfg.webPass.c_str())) return true;
  server.requestAuthentication(BASIC_AUTH, "RemoteButton");
  return false;
}

// Actions must come from fetch()/curl with a custom header. Browsers cannot add
// it to cross-site form posts, which blocks CSRF using cached credentials.
static bool checkApiRequest() {
  if (!checkAuth()) return false;
  if (server.method() != HTTP_POST) {
    sendResult(false, "POST で送信してください", 405);
    return false;
  }
  if (!server.hasHeader("X-Requested-With")) {
    sendResult(false, "X-Requested-With ヘッダーが必要です", 403);
    return false;
  }
  return true;
}

static String statusJson() {
  uint32_t now = millis();
  String j = "{";
  j += "\"pc\":\"" + String(pcStateName(pled.state)) + "\"";
  j += ",\"pled\":" + String(pled.lit ? "true" : "false");
  j += ",\"busy\":" + String(pressBtn != Btn::None ? "true" : "false");
  j += ",\"pressing\":\"" + String(btnName(pressBtn)) + "\"";
  j += ",\"last_action\":\"" + jsonEscape(lastAction) + "\"";
  j += ",\"last_action_ago\":" + String(lastAction.isEmpty() ? 0 : (now - lastActionMs) / 1000);
  j += ",\"uptime\":" + String(now / 1000);
  j += ",\"ssid\":\"" + jsonEscape(cfg.ssid) + "\"";
  j += ",\"rssi\":" + String(wifiConnected() ? WiFi.RSSI() : 0);
  j += ",\"ip\":\"" + (wifiConnected() ? WiFi.localIP().toString() : String("")) + "\"";
  j += ",\"hostname\":\"" + jsonEscape(cfg.hostname) + "\"";
  j += ",\"version\":\"" FW_VERSION "\"";
  j += "}";
  return j;
}

// Runs a named action. Shared by the HTTP API and the serial console.
static bool runAction(const String &action, uint32_t customMs, String &msg) {
  String err;
  PcState s = pled.state;
  if (action == "power") {
    uint32_t ms = customMs ? customMs : POWER_PRESS_MS;
    if (!startPress(Btn::Power, ms, "power", err)) { msg = err; return false; }
    msg = "電源ボタンを押しました";
    return true;
  }
  if (action == "on") {
    if (s == PcState::On) { msg = "すでに電源ONです"; return false; }
    if (!startPress(Btn::Power, POWER_PRESS_MS, "on", err)) { msg = err; return false; }
    msg = s == PcState::Sleep ? "スリープから復帰します" : "電源を入れます";
    return true;
  }
  if (action == "off") {
    if (s != PcState::On) { msg = "電源ONではありません"; return false; }
    if (!startPress(Btn::Power, POWER_PRESS_MS, "off", err)) { msg = err; return false; }
    msg = "シャットダウンを要求しました（OS の電源ボタン設定に従います）";
    return true;
  }
  if (action == "force-off") {
    if (!startPress(Btn::Power, FORCE_OFF_PRESS_MS, "force-off", err)) { msg = err; return false; }
    msg = "電源ボタンを長押ししています（約" + String(FORCE_OFF_PRESS_MS / 1000) + "秒）";
    return true;
  }
  if (action == "reset") {
    if (!startPress(Btn::Reset, RESET_PRESS_MS, "reset", err)) { msg = err; return false; }
    msg = "リセットしました";
    return true;
  }
  msg = "不明な操作です";
  return false;
}

static void handleAction(const char *action) {
  if (!checkApiRequest()) return;
  uint32_t ms = 0;
  if (server.hasArg("ms")) ms = (uint32_t)server.arg("ms").toInt();
  String msg;
  bool ok = runAction(action, ms, msg);
  sendResult(ok, msg);
}

static void handleRoot() {
  if (cfg.ssid.isEmpty()) {
    server.sendHeader("Location", "/setup");
    server.send(302, "text/plain", "");
    return;
  }
  if (!checkAuth()) return;
  server.send_P(200, "text/html; charset=utf-8", PAGE_INDEX);
}

static void handleSetupGet() {
  if (!checkAuth()) return;
  if (WiFi.scanComplete() == WIFI_SCAN_FAILED) WiFi.scanNetworks(true);  // async

  String h;
  h.reserve(4096);
  h += F("<!doctype html><html lang=\"ja\"><head><meta charset=\"utf-8\">"
         "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
         "<title>RemoteButton 設定</title><link rel=\"stylesheet\" href=\"/style.css\"></head>"
         "<body><main><h1>RemoteButton 設定</h1>"
         "<form method=\"post\" action=\"/setup\" class=\"card\">");
  h += "<input type=\"hidden\" name=\"t\" value=\"" + csrfToken + "\">";
  h += F("<label>Wi-Fi の SSID（2.4GHz）</label><input name=\"ssid\" list=\"nets\" required value=\"");
  h += htmlEscape(cfg.ssid) + "\"><datalist id=\"nets\">";
  int n = WiFi.scanComplete();
  if (n > 0) {
    for (int i = 0; i < n; i++) h += "<option value=\"" + htmlEscape(WiFi.SSID(i)) + "\">";
    WiFi.scanDelete();
    WiFi.scanNetworks(true);
  }
  h += F("</datalist>");
  h += F("<label>Wi-Fi のパスワード</label><input name=\"pass\" type=\"password\" placeholder=\"");
  h += cfg.pass.isEmpty() ? "" : "変更しない場合は空欄";
  h += F("\"><label>ホスト名（http://ホスト名.local/）</label><input name=\"host\" pattern=\"[a-z0-9-]{1,32}\" value=\"");
  h += htmlEscape(cfg.hostname);
  h += F("\"><label>Web 画面のユーザー名</label><input name=\"wuser\" required value=\"");
  h += htmlEscape(cfg.webUser);
  h += F("\"><label>Web 画面 / OTA のパスワード（8 文字以上）</label><input name=\"wpass\" type=\"password\" minlength=\"8\"");
  h += cfg.webPass.isEmpty() ? " required>" : " placeholder=\"変更しない場合は空欄\">";
  h += F("<label>状態 LED の明るさ（0 で消灯）</label><input name=\"bright\" type=\"number\" min=\"0\" max=\"255\" value=\"");
  h += String(cfg.brightness);
  h += F("\"><p><button type=\"submit\">保存して再起動</button></p></form>"
         "<form method=\"post\" action=\"/setup/clear\" class=\"card\" "
         "onsubmit=\"return confirm('すべての設定を消去して再起動しますか？')\">");
  h += "<input type=\"hidden\" name=\"t\" value=\"" + csrfToken + "\">";
  h += F("<button class=\"danger\" type=\"submit\">設定を初期化</button></form>"
         "<p class=\"meta\">FW " FW_VERSION " / <a href=\"/\">操作画面へ</a></p>"
         "</main></body></html>");
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "text/html; charset=utf-8", h);
}

static void sendRestartPage(const String &text) {
  String h = F("<!doctype html><html lang=\"ja\"><head><meta charset=\"utf-8\">"
               "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
               "<link rel=\"stylesheet\" href=\"/style.css\"></head><body><main><div class=\"card\">");
  h += text;
  h += F("</div></main></body></html>");
  server.send(200, "text/html; charset=utf-8", h);
  restartAtMs = millis() + 1500;
}

static bool validHostname(const String &s) {
  if (s.length() < 1 || s.length() > 32) return false;
  for (size_t i = 0; i < s.length(); i++) {
    char c = s[i];
    if (!(isdigit(c) || (c >= 'a' && c <= 'z') || c == '-')) return false;
  }
  return true;
}

static void handleSetupPost() {
  if (!checkAuth()) return;
  if (server.arg("t") != csrfToken) {
    server.send(403, "text/plain; charset=utf-8", "ページを再読み込みしてからやり直してください");
    return;
  }
  String ssid = server.arg("ssid");
  String pass = server.arg("pass");
  String host = server.arg("host");
  String wuser = server.arg("wuser");
  String wpass = server.arg("wpass");
  long bright = server.arg("bright").toInt();
  host.toLowerCase();

  String err;
  if (ssid.isEmpty() || ssid.length() > 32) err = "SSID が不正です";
  else if (pass.length() > 63) err = "Wi-Fi パスワードが長すぎます";
  else if (!validHostname(host)) err = "ホスト名は英小文字・数字・ハイフンで 32 文字以内にしてください";
  else if (wuser.isEmpty()) err = "ユーザー名を入力してください";
  else if (wpass.isEmpty() && cfg.webPass.isEmpty()) err = "Web パスワードを設定してください";
  else if (!wpass.isEmpty() && wpass.length() < 8) err = "Web パスワードは 8 文字以上にしてください";
  if (!err.isEmpty()) {
    server.send(400, "text/plain; charset=utf-8", err);
    return;
  }

  if (pass.isEmpty() && ssid == cfg.ssid) pass = cfg.pass;  // keep current
  cfg.ssid = ssid;
  cfg.pass = pass;
  cfg.hostname = host;
  cfg.webUser = wuser;
  if (!wpass.isEmpty()) cfg.webPass = wpass;
  cfg.brightness = (uint8_t)constrain(bright, 0L, 255L);
  saveSettings();
  sendRestartPage("保存しました。再起動して「" + htmlEscape(ssid) + "」に接続します。<br>接続後は http://" +
                  htmlEscape(host) + ".local/ を開いてください。");
}

static void handleSetupClear() {
  if (!checkAuth()) return;
  if (server.arg("t") != csrfToken) {
    server.send(403, "text/plain; charset=utf-8", "ページを再読み込みしてからやり直してください");
    return;
  }
  clearSettings();
  sendRestartPage("設定を初期化しました。再起動後、Wi-Fi「" + apName + "」から再設定してください。");
}

static void handleNotFound() {
  if (apActive && server.hostHeader() != WiFi.softAPIP().toString()) {
    // Captive portal: send phones/PCs that joined the setup AP to the setup page.
    server.sendHeader("Location", "http://" + WiFi.softAPIP().toString() + "/setup");
    server.send(302, "text/plain", "");
    return;
  }
  server.send(404, "text/plain", "Not found");
}

static void startWebServer() {
  static const char *headers[] = {"X-Requested-With"};
  server.collectHeaders(headers, 1);

  server.on("/", HTTP_GET, handleRoot);
  server.on("/style.css", HTTP_GET, []() {
    server.sendHeader("Cache-Control", "max-age=86400");
    server.send_P(200, "text/css", PAGE_STYLE);
  });
  server.on("/setup", HTTP_GET, handleSetupGet);
  server.on("/setup", HTTP_POST, handleSetupPost);
  server.on("/setup/clear", HTTP_POST, handleSetupClear);
  server.on("/api/status", HTTP_GET, []() {
    if (!checkAuth()) return;
    sendJson(200, statusJson());
  });
  server.on("/api/power", []() { handleAction("power"); });
  server.on("/api/on", []() { handleAction("on"); });
  server.on("/api/off", []() { handleAction("off"); });
  server.on("/api/force-off", []() { handleAction("force-off"); });
  server.on("/api/reset", []() { handleAction("reset"); });
  server.onNotFound(handleNotFound);
  server.begin();
}

// ===========================================================================
// Status LED patterns
// ===========================================================================
static bool bootHeld = false;
static uint32_t bootHeldSince = 0;

static void updateLed() {
  uint32_t t = millis();
  bool blinkSlow = (t / 500) % 2;
  bool blinkFast = (t / 125) % 2;

  if (bootHeld) {  // holding BOOT for factory reset
    t - bootHeldSince >= FACTORY_RESET_HOLD_MS ? ledSet(255, 0, 0) : ledSet(blinkFast ? 255 : 0, blinkFast ? 80 : 0, 0);
    return;
  }
  if (pressBtn != Btn::None) {  // relay closed
    ledSet(255, 255, 255);
    return;
  }
  if (apActive && cfg.ssid.isEmpty()) {  // waiting for first setup
    ledSet(blinkSlow ? 255 : 0, 0, blinkSlow ? 255 : 0);
    return;
  }
  if (!cfg.ssid.isEmpty() && !wifiConnected()) {  // connecting / lost Wi-Fi
    if (apActive) ledSet(blinkSlow ? 255 : 0, 0, blinkSlow ? 255 : 0);
    else ledSet(0, 0, blinkFast ? 255 : 0);
    return;
  }
  switch (pled.state) {
    case PcState::On: ledSet(0, 255, 0); break;
    case PcState::Sleep: {  // breathing amber
      uint32_t p = t % 3000;
      uint32_t lvl = p < 1500 ? p * 255 / 1500 : (3000 - p) * 255 / 1500;
      ledSet(lvl, lvl * 90 / 255, 0);
      break;
    }
    case PcState::Off: ledSet(120, 0, 0); break;
    default: ledSet(0, 0, 0);
  }
}

// ===========================================================================
// BOOT button (factory reset) and serial console
// ===========================================================================
static void updateBootButton() {
  bool down = digitalRead(PIN_BOOT_BTN) == LOW;
  if (down && !bootHeld) {
    bootHeld = true;
    bootHeldSince = millis();
  } else if (!down && bootHeld) {
    bootHeld = false;
    if (millis() - bootHeldSince >= FACTORY_RESET_HOLD_MS) {
      Serial.println("[cfg] factory reset by BOOT button");
      clearSettings();
      delay(200);
      ESP.restart();
    }
  }
}

static String serialLine;

static void printHelp() {
  Serial.println(F("commands: status | power [ms] | on | off | force-off | reset | factory-reset | reboot | help"));
}

static void handleSerialCommand(String line) {
  line.trim();
  if (line.isEmpty()) return;
  int sp = line.indexOf(' ');
  String cmd = sp < 0 ? line : line.substring(0, sp);
  uint32_t ms = sp < 0 ? 0 : (uint32_t)line.substring(sp + 1).toInt();

  if (cmd == "status") {
    Serial.println(statusJson());
  } else if (cmd == "help") {
    printHelp();
  } else if (cmd == "reboot") {
    ESP.restart();
  } else if (cmd == "factory-reset") {
    clearSettings();
    Serial.println("settings cleared, rebooting");
    delay(200);
    ESP.restart();
  } else {
    String msg;
    bool ok = runAction(cmd, ms, msg);
    Serial.printf("%s: %s\n", ok ? "ok" : "error", msg.c_str());
  }
}

static void updateSerial() {
  while (Serial.available()) {
    char c = (char)Serial.read();
    if (c == '\n' || c == '\r') {
      handleSerialCommand(serialLine);
      serialLine = "";
    } else if (serialLine.length() < 64) {
      serialLine += c;
    }
  }
}

// ===========================================================================
// Arduino entry points
// ===========================================================================
void setup() {
  initOutputs();  // first: keep the relays open
  initPled();
  pinMode(PIN_BOOT_BTN, INPUT_PULLUP);

  Serial.begin(115200);
  delay(50);
  Serial.printf("\nRemoteButton FW %s\n", FW_VERSION);

  loadSettings();
  initLed();
  ledSet(0, 0, 0);

  char tok[17];
  snprintf(tok, sizeof(tok), "%08lx%08lx", (unsigned long)esp_random(), (unsigned long)esp_random());
  csrfToken = tok;

  startWifi();
  startWebServer();
  printHelp();
}

void loop() {
  updatePress();
  updatePled();
  updateWifi();
  server.handleClient();
  if (netServicesStarted) ArduinoOTA.handle();
  updateBootButton();
  updateSerial();
  updateLed();

  if (restartAtMs && (int32_t)(millis() - restartAtMs) >= 0) {
    cancelPress();
    ESP.restart();
  }
  delay(1);
}
