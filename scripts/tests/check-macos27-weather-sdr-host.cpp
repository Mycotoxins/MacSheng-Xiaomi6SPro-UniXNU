// SPDX-License-Identifier: MIT
#include "ShengWeatherCompatibility.h"
#include <cassert>
int main() {
    using sheng_weather::layerPixelFormat;
    constexpr auto versioned = "/System/Applications/Weather.app/Contents/Frameworks/WeatherUI.framework/Versions/A/WeatherUI";
    constexpr auto flat = "/System/Library/PrivateFrameworks/WeatherUI.framework/WeatherUI";
    for (unsigned long f = 0; f != 1024; ++f) {
        const auto expected = f >= 552 && f <= 555 ? ((f & 1) ? 81ul : 80ul) : f;
        assert(layerPixelFormat("Weather", versioned, f) == expected);
        assert(layerPixelFormat("Weather", flat, f) == expected);
        assert(layerPixelFormat("Photos", versioned, f) == f);
        assert(layerPixelFormat("Weather", "/System/Library/Frameworks/QuartzCore.framework/QuartzCore", f) == f);
        assert(layerPixelFormat("Weather", "/tmp/WeatherUI.framework/WeatherUI.bak", f) == f);
        assert(layerPixelFormat("Weather", nullptr, f) == f);
        assert(layerPixelFormat(nullptr, versioned, f) == f);
    }
}
