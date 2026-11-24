// Shared types. Kept in a header so the Arduino IDE's automatic function
// prototypes (inserted after the #includes of the .ino) can see them.
#pragma once
#include <stdint.h>

enum class Btn : uint8_t { None, Power, Reset };
enum class PcState : uint8_t { Unknown, Off, On, Sleep };
