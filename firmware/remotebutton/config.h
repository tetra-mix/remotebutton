// RemoteButton firmware configuration
//
// Pin numbers below are taken from remotebutton/remotebutton.kicad_sch (v0.5).
// Change them only if you change the schematic.
#pragma once

#define FW_VERSION "1.0.0"

// ---------------------------------------------------------------------------
// Pins (ESP32-C3 GPIO numbers; XIAO pin names in comments)
// ---------------------------------------------------------------------------
// XIAO D3 / GPIO5 -> R1 1k -> Q1 2SC1815 -> U2 TLP225A -> J1/J2 (PWRBTN#)
// HIGH = "button pressed". R2 100k pulls the base down, so the relay stays
// open while the ESP32 is booting or unpowered.
#define PIN_PWR_BTN 5
// XIAO D4 / GPIO6 -> R4 1k -> Q2 2SC1815 -> U3 TLP225A -> J3/J4 (RESET#)
#define PIN_RST_BTN 6
// XIAO D5 / GPIO7 <- U4 PS817 collector, pulled up to 3V3 by R8 47k.
// LOW = motherboard power LED (PLED) is lit.
#define PIN_PLED_SENSE 7
// RGB LED D1 OSTA5131A (common cathode): HIGH / PWM = lit.
#define PIN_LED_R 3   // XIAO D1 / GPIO3 -> R9 330R
#define PIN_LED_G 4   // XIAO D2 / GPIO4 -> R10 100R
#define PIN_LED_B 10  // XIAO D10 / GPIO10 -> R11 100R
// XIAO on-board BOOT button (GPIO9, LOW when pressed). After start-up it is
// used as the "clear Wi-Fi settings" button (hold 5 s).
#define PIN_BOOT_BTN 9

// PLED_SENSE polarity: the PS817 pulls the input LOW while PLED is lit.
#define PLED_ACTIVE_LEVEL LOW

// ---------------------------------------------------------------------------
// Button timing (ms)
// ---------------------------------------------------------------------------
#define POWER_PRESS_MS 300     // short press: power on / OS shutdown / wake
#define RESET_PRESS_MS 300     // reset press
#define FORCE_OFF_PRESS_MS 6000  // long press: forced power off (ATX: >4 s)
#define MAX_PRESS_MS 10000     // hard limit for any press (safety)
#define MIN_PRESS_MS 50
#define PRESS_COOLDOWN_MS 1000 // minimum gap between two presses

// ---------------------------------------------------------------------------
// PLED classification (ms)
// ---------------------------------------------------------------------------
// The PLED is steady on in S0, off in S5 and blinks in sleep (S3).
#define PLED_SAMPLE_MS 5        // sampling period
#define PLED_DEBOUNCE_MS 30     // level must be stable this long to count
#define PLED_STEADY_MS 3000     // no edge for this long -> ON / OFF
#define PLED_BLINK_WINDOW_MS 6000  // >= PLED_BLINK_EDGES edges in window -> SLEEP
#define PLED_BLINK_EDGES 3

// ---------------------------------------------------------------------------
// Wi-Fi / network
// ---------------------------------------------------------------------------
// Setup access point (opened when no Wi-Fi is configured, or when the saved
// network cannot be reached). SSID becomes "RemoteButton-XXXX".
#define SETUP_AP_PREFIX "RemoteButton-"
#define SETUP_AP_PASSWORD "remotebutton"  // WPA2, 8+ characters
#define WIFI_CONNECT_TIMEOUT_MS 30000     // open the setup AP after this long
#define DEFAULT_HOSTNAME "remotebutton"   // -> http://remotebutton.local/
#define DEFAULT_WEB_USER "admin"
#define HTTP_PORT 80

// Hold the BOOT button this long to clear Wi-Fi settings and reboot.
#define FACTORY_RESET_HOLD_MS 5000

// ---------------------------------------------------------------------------
// Status LED
// ---------------------------------------------------------------------------
#define LED_DEFAULT_BRIGHTNESS 128  // 0-255, changeable on the setup page
#define LED_PWM_FREQ 5000
#define LED_PWM_BITS 8
