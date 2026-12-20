#!/usr/bin/env python3
"""
Mii Pro Mic DSP — Complete Native Android Project Generator (Kotlin + C++ Oboe/AAudio)

Features included:
  - Ultra-low-latency Native Android Audio via Google Oboe 1.9.3 (AAudio / OpenSL ES)
  - Instant-cut Emergency MUTE & Echo/Reverb tail flush
  - 3-Band Mic EQ (Bass/Mid/Treble), Low-Cut, Soft Limiter, Echo & Schroeder Reverb
  - Anti-Feedback DSP: +5 Hz Hilbert SSB Frequency Shifter, Noise Gate, High-Cut (3-16 kHz)
  - Stereo Music Player (MP3/WAV/M4A/OGG/FLAC) + 5-Band Stereo Music EQ (6 Presets + Manual)
  - Real-time Center Vocal Remover (Mid-Side L-R) with Bass Retention & Mono-Safe output
    (prevents instruments from canceling out on mono speakers like the Mii Pro)
  - Live Stereo/Mono track detector & Vocal-range Demo Mode (C4 -> E4)
  - Auto-restart on headset / AUX route disconnect & Android 15 edge-to-edge dark-gold UI
"""

from pathlib import Path
import struct
import zlib


def write_text_file(rel_path: str, content: str) -> None:
    """Create parent folders and write UTF-8 text with Unix line endings."""
    path = Path(rel_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    cleaned = content.lstrip("\n")
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(cleaned)


def write_launcher_icon_png(rel_path: str, size: int = 96) -> None:
    """Generate a valid studio dark-gold microphone PNG icon using pure stdlib."""
    rows = []
    cx = size / 2.0
    cy = size / 2.0
    radius = size * 0.44
    corner = size * 0.22

    for y in range(size):
        row = bytearray()
        row.append(0)  # PNG filter type 0 (None)
        for x in range(size):
            px = x + 0.5
            py = y + 0.5

            # Rounded square background SDF
            qx = max(abs(px - cx) - (radius - corner), 0.0)
            qy = max(abs(py - cy) - (radius - corner), 0.0)
            dist = (qx * qx + qy * qy) ** 0.5

            if dist > corner:
                row.extend((0, 0, 0, 0))
                continue

            # Dark studio background (#151820) with subtle gold ring border
            r, g, b, a = 21, 24, 32, 255
            if dist > corner - 2.6:
                r, g, b = 212, 175, 99

            # Microphone capsule (centered rounded rectangle)
            cap_w = size * 0.115
            cap_h = size * 0.165
            cap_cy = size * 0.39
            dx = abs(px - cx)
            dy = abs(py - cap_cy)
            in_cap = (
                (dx <= cap_w and dy <= cap_h - cap_w)
                or (dx * dx + (dy - (cap_h - cap_w)) ** 2 <= cap_w * cap_w and dy > cap_h - cap_w)
            )

            # Microphone U-cradle arc
            arc_r = size * 0.195
            arc_thick = size * 0.032
            arc_d = ((px - cx) ** 2 + (py - (size * 0.47)) ** 2) ** 0.5
            in_arc = py >= size * 0.45 and abs(arc_d - arc_r) <= arc_thick

            # Stand stem & base
            in_stem = abs(px - cx) <= size * 0.028 and (size * 0.65 <= py <= size * 0.78)
            in_base = abs(px - cx) <= size * 0.14 and (size * 0.76 <= py <= size * 0.81)

            if in_cap or in_arc or in_stem or in_base:
                r, g, b = 212, 175, 99

            row.extend((r, g, b, a))
        rows.append(bytes(row))

    def png_chunk(chunk_type: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
        return struct.pack("!I", len(data)) + chunk_type + data + struct.pack("!I", crc)

    raw_data = b"".join(rows)
    ihdr = struct.pack("!IIBBBBB", size, size, 8, 6, 0, 0, 0)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + png_chunk(b"IHDR", ihdr)
        + png_chunk(b"IDAT", zlib.compress(raw_data, level=9))
        + png_chunk(b"IEND", b"")
    )

    path = Path(rel_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png_bytes)


FILES = {
    "settings.gradle.kts": r"""
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}

rootProject.name = "MiiProMicDSP"
include(":app")
""",
    "build.gradle.kts": r"""
plugins {
    id("com.android.application") version "8.6.1" apply false
    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
}
""",
    "gradle.properties": r"""
org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
android.nonTransitiveRClass=true
kotlin.code.style=official
""",
    "app/proguard-rules.pro": r"""
-keep class com.miipro.micdsp.NativeAudioEngine { *; }
""",
    "app/build.gradle.kts": r"""
plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Auto-detect installed NDK 27.x from CI/local environment so patch bumps never break builds
val envNdkDir = System.getenv("ANDROID_NDK_HOME") ?: System.getenv("ANDROID_NDK_ROOT")
val detectedNdkVersion: String? = run {
    if (!envNdkDir.isNullOrBlank()) {
        val candidate = file(envNdkDir).name
        if (candidate.matches(Regex("\\d+\\.\\d+\\.\\d+"))) {
            return@run candidate
        }
    }
    val sdkRoot = System.getenv("ANDROID_HOME") ?: System.getenv("ANDROID_SDK_ROOT")
    if (!sdkRoot.isNullOrBlank()) {
        val ndkParent = file("$sdkRoot/ndk")
        val match27 = ndkParent.listFiles()
            ?.filter { it.isDirectory && it.name.startsWith("27.") }
            ?.maxByOrNull { it.name }
        if (match27 != null) {
            return@run match27.name
        }
    }
    null
}

android {
    namespace = "com.miipro.micdsp"
    compileSdk = 35

    if (detectedNdkVersion != null) {
        ndkVersion = detectedNdkVersion
    }

    defaultConfig {
        applicationId = "com.miipro.micdsp"
        minSdk = 24
        targetSdk = 35
        versionCode = 4
        versionName = "1.3.0"

        ndk {
            abiFilters += listOf("arm64-v8a", "armeabi-v7a")
        }

        externalNativeBuild {
            cmake {
                cppFlags += listOf("-std=c++17", "-O2")
                arguments += listOf("-DANDROID_STL=c++_static")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
        }
        debug {
            isDebuggable = true
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    externalNativeBuild {
        cmake {
            path = file("src/main/cpp/CMakeLists.txt")
            version = "3.22.1"
        }
    }

    packaging {
        jniLibs {
            useLegacyPackaging = false
        }
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.activity:activity-ktx:1.9.2")
}
""",
    "app/src/main/AndroidManifest.xml": r"""
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.RECORD_AUDIO" />
    <uses-permission android:name="android.permission.MODIFY_AUDIO_SETTINGS" />

    <uses-feature
        android:name="android.hardware.microphone"
        android:required="false" />

    <application
        android:allowBackup="true"
        android:icon="@drawable/ic_launcher"
        android:roundIcon="@drawable/ic_launcher"
        android:label="@string/app_name"
        android:supportsRtl="true"
        android:theme="@style/Theme.MiiProMicDSP">

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:configChanges="orientation|screenSize|keyboardHidden"
            android:windowSoftInputMode="adjustResize">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

    </application>
</manifest>
""",
    "app/src/main/res/values/strings.xml": r"""
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">Mii Pro Mic DSP</string>
</resources>
""",
    "app/src/main/res/values/colors.xml": r"""
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="studio_bg">#111216</color>
    <color name="studio_card">#181A20</color>
    <color name="studio_gold">#D4AF63</color>
</resources>
""",
    "app/src/main/res/values/themes.xml": r"""
<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.MiiProMicDSP" parent="Theme.AppCompat.NoActionBar">
        <item name="android:windowBackground">@color/studio_bg</item>
        <item name="android:statusBarColor">@color/studio_bg</item>
        <item name="android:navigationBarColor">@color/studio_bg</item>
    </style>
</resources>
""",
    "app/src/main/cpp/CMakeLists.txt": r"""
cmake_minimum_required(VERSION 3.22.1)
project(miipromicdsp LANGUAGES CXX)

include(FetchContent)
FetchContent_Declare(
    oboe
    GIT_REPOSITORY https://github.com/google/oboe.git
    GIT_TAG 1.9.3
    GIT_SHALLOW TRUE
)
FetchContent_MakeAvailable(oboe)

add_library(miipromicdsp SHARED
    OboeDspEngine.cpp
    native-lib.cpp
)

target_include_directories(miipromicdsp PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}
)

target_compile_features(miipromicdsp PRIVATE cxx_std_17)
target_link_options(miipromicdsp PRIVATE "-Wl,-z,max-page-size=16384")

find_library(log-lib log)

target_link_libraries(miipromicdsp
    oboe
    ${log-lib}
)
""",
    "app/src/main/cpp/OboeDspEngine.h": r"""
#ifndef MIIPRO_OBOE_DSP_ENGINE_H
#define MIIPRO_OBOE_DSP_ENGINE_H

#include <oboe/Oboe.h>

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <mutex>
#include <vector>

struct DspTelemetry {
    bool running = false;
    bool isAAudio = false;
    bool isExclusive = false;
    int32_t sampleRate = 48000;
    int32_t burstFrames = 0;
    double latencyMs = 0.0;
    float inputRms = 0.0f;
    float outputRms = 0.0f;
    bool clipped = false;
    bool needsRestart = false;
    float musicMidRms = 0.0f;
    float musicSideRms = 0.0f;
};

/**
 * Real-time Native Android DSP Engine powered by Google Oboe (AAudio / OpenSL ES).
 * Processes microphone input (or Demo C4->E4 tone) with:
 *   Low-Cut -> Noise Gate -> 3-Band EQ -> High-Cut -> Echo/Reverb -> Mute -> +5Hz FreqShift
 * Mixes decoded stereo backing-track PCM from a lock-free SPSC ring buffer through:
 *   Center Vocal Remover (Mid-Side L-R + Bass Retention + Mono-Safe) -> 5-Band Stereo Music EQ
 * and protects the output with a zero-latency soft limiter.
 */
class OboeDspEngine : public oboe::AudioStreamDataCallback,
                      public oboe::AudioStreamErrorCallback {
public:
    OboeDspEngine();
    ~OboeDspEngine() override;

    bool start(bool demoMode, bool hwAec, bool musicOnly = false);
    void stop();
    void clearRestartFlag();

    void setMute(bool muted);
    void setMonitorOut(bool enabled);
    void setDemoMode(bool enabled);
    void setEchoParams(bool enabled, float echoMix, float delayMs, float feedback, float reverbMix);
    void setEqParams(float micGain, float lowCutHz, float bassDb, float midDb, float trebleDb, bool limiterEnabled);
    void setAntiFeedbackParams(bool freqShiftEnabled, bool gateEnabled, float gateThresholdDb, float highCutHz);
    void setMusicParams(
        float musicGain, bool muteMusic, bool eqEnabled,
        float b60, float b230, float b910, float b3600, float b12000
    );
    void setVocalCutParams(bool enabled, float strength, float bassKeepHz, bool monoSafe);

    int32_t getMusicFreeFrames() const;
    int32_t pushMusicStereo(const float *left, const float *right, int32_t count);
    void clearMusicBuffer();

    DspTelemetry getTelemetry() const;

    oboe::DataCallbackResult onAudioReady(
        oboe::AudioStream *audioStream,
        void *audioData,
        int32_t numFrames
    ) override;

    void onErrorAfterClose(oboe::AudioStream *oboeStream, oboe::Result error) override;

private:
    // Direct Form II Transposed Biquad Filter
    struct Biquad {
        float b0 = 1.0f, b1 = 0.0f, b2 = 0.0f;
        float a1 = 0.0f, a2 = 0.0f;
        float z1 = 0.0f, z2 = 0.0f;

        inline float process(float x) {
            float y = b0 * x + z1;
            z1 = b1 * x - a1 * y + z2;
            z2 = b2 * x - a2 * y;
            if (std::fabs(z1) < 1e-18f) z1 = 0.0f;
            if (std::fabs(z2) < 1e-18f) z2 = 0.0f;
            return y;
        }
        inline void copyCoeffsFrom(const Biquad &src) {
            b0 = src.b0;
            b1 = src.b1;
            b2 = src.b2;
            a1 = src.a1;
            a2 = src.a2;
        }
        inline void reset() { z1 = 0.0f; z2 = 0.0f; }
    };

    // Schroeder Reverb damped comb filter
    struct CombFilter {
        std::vector<float> buf;
        size_t idx = 0;
        float filterStore = 0.0f;
        float feedback = 0.72f;
        float damp = 0.30f;

        void resize(size_t len) {
            buf.assign(std::max<size_t>(1, len), 0.0f);
            idx = 0;
            filterStore = 0.0f;
        }
        void clear() {
            std::fill(buf.begin(), buf.end(), 0.0f);
            idx = 0;
            filterStore = 0.0f;
        }
        inline float process(float x) {
            const float out = buf[idx];
            filterStore = out * (1.0f - damp) + filterStore * damp;
            if (std::fabs(filterStore) < 1e-18f) filterStore = 0.0f;
            buf[idx] = std::clamp(x + filterStore * feedback, -1.5f, 1.5f);
            if (++idx >= buf.size()) idx = 0;
            return out;
        }
    };

    // Schroeder Reverb all-pass diffuser
    struct AllPassFilter {
        std::vector<float> buf;
        size_t idx = 0;
        float gain = 0.5f;

        void resize(size_t len) {
            buf.assign(std::max<size_t>(1, len), 0.0f);
            idx = 0;
        }
        void clear() {
            std::fill(buf.begin(), buf.end(), 0.0f);
            idx = 0;
        }
        inline float process(float x) {
            const float bufOut = buf[idx];
            const float y = -x + bufOut;
            buf[idx] = std::clamp(x + bufOut * gain, -1.5f, 1.5f);
            if (++idx >= buf.size()) idx = 0;
            return y;
        }
    };

    // 2nd-order z^-2 all-pass section for Olli Niemitalo Hilbert transformer
    struct HilbertAllPass {
        double c = 0.0;
        double x1 = 0.0, x2 = 0.0;
        double y1 = 0.0, y2 = 0.0;

        inline double process(double x) {
            double y = c * (x + y2) - x2;
            if (y > -1e-18 && y < 1e-18) y = 0.0;
            x2 = x1;
            x1 = x;
            y2 = y1;
            y1 = y;
            return y;
        }
        inline void reset() { x1 = x2 = y1 = y2 = 0.0; }
    };

    void stopUnlocked();
    void prepareDsp(int32_t sampleRate, int32_t maxCallbackFrames);
    void clearFxBuffers();
    void updateBiquadsIfNeeded();
    void computeHighPass(Biquad &f, float freq, float q);
    void computeLowShelf(Biquad &f, float freq, float gainDb);
    void computePeaking(Biquad &f, float freq, float q, float gainDb);
    void computeHighShelf(Biquad &f, float freq, float gainDb);
    void computeLowPass(Biquad &f, float freq, float q);
    float nextDemoSample();

    std::mutex mStreamLock;
    std::shared_ptr<oboe::AudioStream> mOutStream;
    std::shared_ptr<oboe::AudioStream> mInStream;

    oboe::AudioFormat mOutFormat = oboe::AudioFormat::Float;
    oboe::AudioFormat mInFormat = oboe::AudioFormat::Float;
    int32_t mOutChannels = 2;
    int32_t mInChannels = 1;

    std::vector<float> mInputBuffer;
    std::vector<int16_t> mInputBufferI16;

    // Control state atomics
    std::atomic<bool> mRunning{false};
    std::atomic<bool> mMuted{false};
    std::atomic<bool> mMonitorOut{true};
    std::atomic<bool> mDemoMode{false};
    std::atomic<bool> mMusicOnly{false};
    std::atomic<bool> mNeedsRestart{false};

    // Echo & Reverb parameters
    std::atomic<bool> mEchoEnabled{false};
    std::atomic<float> mEchoMix{0.0f};
    std::atomic<float> mDelayMs{220.0f};
    std::atomic<float> mFeedback{0.28f};
    std::atomic<float> mReverbMix{0.0f};

    // Mic EQ & Gain parameters
    std::atomic<float> mMicGain{1.0f};
    std::atomic<float> mLowCutHz{100.0f};
    std::atomic<float> mBassDb{-2.0f};
    std::atomic<float> mMidDb{3.0f};
    std::atomic<float> mTrebleDb{2.0f};
    std::atomic<bool> mLimiterEnabled{true};

    // Anti-feedback parameters
    std::atomic<bool> mFreqShiftEnabled{false};
    std::atomic<bool> mGateEnabled{false};
    std::atomic<float> mGateThresholdDb{-40.0f};
    std::atomic<float> mHighCutHz{16000.0f};

    // Music player, Stereo 5-Band EQ & Center Vocal Remover parameters
    std::atomic<float> mMusicGain{0.80f};
    std::atomic<bool> mMuteMusic{false};
    std::atomic<bool> mMusicEqEnabled{true};
    std::atomic<float> mMusicBandDb[5];
    std::atomic<bool> mVocalCutEnabled{false};
    std::atomic<float> mVocalCutStrength{1.0f};
    std::atomic<float> mVocalBassKeepHz{160.0f};
    std::atomic<bool> mVocalMonoSafe{true};

    // Telemetry atomics (mClipFlag is mutable because getTelemetry() consumes it)
    std::atomic<bool> mIsAAudio{false};
    std::atomic<bool> mIsExclusive{false};
    std::atomic<int32_t> mSampleRate{48000};
    std::atomic<int32_t> mBurstFrames{0};
    std::atomic<double> mLatencyMs{0.0};
    std::atomic<float> mInputRms{0.0f};
    std::atomic<float> mOutputRms{0.0f};
    mutable std::atomic<bool> mClipFlag{false};
    std::atomic<float> mMusicMidRms{0.0f};
    std::atomic<float> mMusicSideRms{0.0f};

    // Smoothing & edge tracking (audio thread only)
    float mSmoothedGain = 1.0f;
    float mSmoothedMute = 1.0f;
    float mSmoothedMonitor = 1.0f;
    float mSmoothedMusicGain = 0.80f;
    float mSmoothedVocalCut = 0.0f;
    float mSmoothedMonoMix = 0.0f;
    bool mWasFxActive = false;
    bool mWasMuted = false;
    bool mWasFreqShiftActive = false;
    bool mDrainInputOnStart = false;
    int32_t mDrainCallbacks = 0;

    // Delay & Schroeder Reverb buffers
    std::vector<float> mDelayBuf;
    size_t mDelayWriteIdx = 0;
    CombFilter mCombs[4];
    AllPassFilter mAllPass[2];

    // Biquad EQ filters & parameter cache (Mic + Stereo 5-Band Music EQ + Vocal Bass Crossover)
    Biquad mHighPass, mLowShelf, mMidPeak, mHighShelf, mLowPass;
    Biquad mVocalLowLp;
    Biquad mMusicEqL[5];
    Biquad mMusicEqR[5];
    float mCachedLowCut = -1.0f;
    float mCachedBass = -999.0f;
    float mCachedMid = -999.0f;
    float mCachedTreble = -999.0f;
    float mCachedHighCut = -1.0f;
    float mCachedVocalBassHz = -1.0f;
    float mCachedMusicBandDb[5];

    // Lock-free SPSC stereo ring buffer for decoded backing-track PCM (65536 frames ~= 1.36s @ 48kHz)
    static constexpr uint32_t kMusicRingSize = 65536u;
    static constexpr uint32_t kMusicRingMask = kMusicRingSize - 1u;
    std::vector<float> mMusicRingL;
    std::vector<float> mMusicRingR;
    std::atomic<uint32_t> mMusicWritePos{0};
    std::atomic<uint32_t> mMusicReadPos{0};
    std::atomic<bool> mMusicClearReq{false};

    // Noise gate envelope state
    float mGateEnv = 0.0f;
    float mGateGain = 1.0f;
    bool mGateOpen = false;

    // Hilbert SSB frequency shifter (+5 Hz anti-howling)
    HilbertAllPass mHilbertI[4];
    HilbertAllPass mHilbertQ[4];
    double mHilbertIDelay = 0.0;
    double mShiftPhase = 0.0;

    // Demo vocal-range test signal state (C4 -> E4 pulse every 1.5 s)
    uint32_t mDemoCounter = 0;
    double mDemoPhase1 = 0.0;
    double mDemoPhase2 = 0.0;
};

#endif  // MIIPRO_OBOE_DSP_ENGINE_H
""",
    "app/src/main/cpp/OboeDspEngine.cpp": r"""
#include "OboeDspEngine.h"

#include <android/log.h>

#define LOG_TAG "MiiProDSP"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

static constexpr float kPi = 3.14159265358979323846f;

// Olli Niemitalo 90-degree phase-differencing IIR all-pass coefficients (a^2)
static constexpr double kHilbertCi[4] = {
    0.47940086558884, 0.87621849353931, 0.97659758950819, 0.99749925593555
};
static constexpr double kHilbertCq[4] = {
    0.16175849836770, 0.73302893234149, 0.94534970032911, 0.99059915668453
};

OboeDspEngine::OboeDspEngine()
    : mMusicRingL(kMusicRingSize, 0.0f),
      mMusicRingR(kMusicRingSize, 0.0f) {
    for (int b = 0; b < 5; ++b) {
        mMusicBandDb[b].store(0.0f, std::memory_order_relaxed);
        mCachedMusicBandDb[b] = -999.0f;
    }
}

OboeDspEngine::~OboeDspEngine() {
    stop();
}

bool OboeDspEngine::start(bool demoMode, bool hwAec, bool musicOnly) {
    std::lock_guard<std::mutex> lock(mStreamLock);
    stopUnlocked();

    mDemoMode.store(demoMode, std::memory_order_release);
    mMusicOnly.store(musicOnly && !demoMode, std::memory_order_release);
    mNeedsRestart.store(false, std::memory_order_release);

    // 1. Open low-latency output stream (Media usage keeps routing on AUX / wired headphones)
    oboe::AudioStreamBuilder outBuilder;
    outBuilder.setDirection(oboe::Direction::Output)
        ->setPerformanceMode(oboe::PerformanceMode::LowLatency)
        ->setSharingMode(oboe::SharingMode::Exclusive)
        ->setFormat(oboe::AudioFormat::Float)
        ->setChannelCount(oboe::ChannelCount::Stereo)
        ->setUsage(oboe::Usage::Media)
        ->setContentType(oboe::ContentType::Music)
        ->setDataCallback(this)
        ->setErrorCallback(this);

    oboe::Result res = outBuilder.openStream(mOutStream);
    if (res != oboe::Result::OK || !mOutStream) {
        LOGE("Output stream open failed: %s", oboe::convertToText(res));
        return false;
    }

    const int32_t sampleRate = std::max<int32_t>(8000, mOutStream->getSampleRate());
    const int32_t burstFrames = std::max<int32_t>(64, mOutStream->getFramesPerBurst());
    const int32_t outCap = std::max<int32_t>(burstFrames * 2, mOutStream->getBufferCapacityInFrames());
    mOutFormat = mOutStream->getFormat();
    mOutChannels = std::max<int32_t>(1, mOutStream->getChannelCount());

    mOutStream->setBufferSizeInFrames(std::min<int32_t>(burstFrames * 2, outCap));

    // 2. Open low-latency microphone input stream (skipped in Demo-only or Music-only mode)
    mInChannels = 1;
    mInFormat = oboe::AudioFormat::Float;
    if (!demoMode && !musicOnly) {
        oboe::AudioStreamBuilder inBuilder;
        inBuilder.setDirection(oboe::Direction::Input)
            ->setPerformanceMode(oboe::PerformanceMode::LowLatency)
            ->setSharingMode(oboe::SharingMode::Exclusive)
            ->setFormat(oboe::AudioFormat::Float)
            ->setSampleRate(sampleRate)
            ->setChannelCount(oboe::ChannelCount::Mono)
            ->setInputPreset(hwAec ? oboe::InputPreset::VoiceCommunication
                                   : oboe::InputPreset::VoiceRecognition);

        res = inBuilder.openStream(mInStream);
        if (res != oboe::Result::OK || !mInStream) {
            LOGE("Input stream open failed: %s — retrying shared mode", oboe::convertToText(res));
            inBuilder.setSharingMode(oboe::SharingMode::Shared);
            res = inBuilder.openStream(mInStream);
            if (res != oboe::Result::OK || !mInStream) {
                LOGE("Input stream fallback failed: %s", oboe::convertToText(res));
                stopUnlocked();
                return false;
            }
        }
        mInChannels = std::max<int32_t>(1, mInStream->getChannelCount());
        mInFormat = mInStream->getFormat();
    }

    // 3. Prepare DSP state & preallocated buffers before starting real-time callback
    prepareDsp(sampleRate, std::max<int32_t>(4096, outCap * 2));

    mSampleRate.store(sampleRate, std::memory_order_release);
    mBurstFrames.store(burstFrames, std::memory_order_release);
    mIsAAudio.store(mOutStream->getAudioApi() == oboe::AudioApi::AAudio, std::memory_order_release);
    mIsExclusive.store(mOutStream->getSharingMode() == oboe::SharingMode::Exclusive, std::memory_order_release);
    mClipFlag.store(false, std::memory_order_release);

    // 4. Start input first, then output
    mDrainInputOnStart = (mInStream != nullptr);
    mDrainCallbacks = 2;
    if (mInStream) {
        res = mInStream->requestStart();
        if (res != oboe::Result::OK) {
            LOGE("Input requestStart failed: %s", oboe::convertToText(res));
            stopUnlocked();
            return false;
        }
    }

    mRunning.store(true, std::memory_order_release);
    res = mOutStream->requestStart();
    if (res != oboe::Result::OK) {
        LOGE("Output requestStart failed: %s", oboe::convertToText(res));
        stopUnlocked();
        return false;
    }

    double latMs = 0.0;
    auto latRes = mOutStream->calculateLatencyMillis();
    if (latRes) {
        latMs = latRes.value();
    }
    if (latMs <= 0.0) {
        latMs = (static_cast<double>(burstFrames * 2) / static_cast<double>(sampleRate)) * 1000.0;
    }
    mLatencyMs.store(latMs, std::memory_order_release);

    LOGI("Started API=%s Exclusive=%d SR=%d Burst=%d OutCh=%d OutFmt=%d InCh=%d Lat=%.1fms",
         mIsAAudio.load() ? "AAudio" : "OpenSLES",
         mIsExclusive.load() ? 1 : 0,
         sampleRate, burstFrames, mOutChannels, static_cast<int>(mOutFormat), mInChannels, latMs);
    return true;
}

void OboeDspEngine::stop() {
    std::lock_guard<std::mutex> lock(mStreamLock);
    stopUnlocked();
}

void OboeDspEngine::stopUnlocked() {
    mRunning.store(false, std::memory_order_release);
    // Always close output stream first so onAudioReady stops before input stream closes
    if (mOutStream) {
        mOutStream->stop();
        mOutStream->close();
        mOutStream.reset();
    }
    if (mInStream) {
        mInStream->stop();
        mInStream->close();
        mInStream.reset();
    }
    mInputRms.store(0.0f, std::memory_order_release);
    mOutputRms.store(0.0f, std::memory_order_release);
    mMusicMidRms.store(0.0f, std::memory_order_release);
    mMusicSideRms.store(0.0f, std::memory_order_release);
    mLatencyMs.store(0.0, std::memory_order_release);
}

void OboeDspEngine::clearRestartFlag() {
    mNeedsRestart.store(false, std::memory_order_release);
}

void OboeDspEngine::prepareDsp(int32_t sampleRate, int32_t maxCallbackFrames) {
    const size_t inBufSamples = static_cast<size_t>(std::max<int32_t>(4096, maxCallbackFrames))
                                * static_cast<size_t>(std::max<int32_t>(1, mInChannels));
    mInputBuffer.assign(inBufSamples, 0.0f);
    mInputBufferI16.assign(inBufSamples, 0);

    // 1.0 second delay line supports 60-600 ms echo smoothly
    mDelayBuf.assign(static_cast<size_t>(std::max<int32_t>(48000, sampleRate)), 0.0f);
    mDelayWriteIdx = 0;

    // Schroeder reverb scaled to actual sample rate
    const float scale = static_cast<float>(sampleRate) / 44100.0f;
    static constexpr int kCombLens[4] = { 1116, 1188, 1277, 1356 };
    static constexpr int kAllPassLens[2] = { 556, 441 };
    for (int i = 0; i < 4; ++i) {
        mCombs[i].resize(static_cast<size_t>(kCombLens[i] * scale));
    }
    for (int i = 0; i < 2; ++i) {
        mAllPass[i].resize(static_cast<size_t>(kAllPassLens[i] * scale));
    }

    mHighPass.reset();
    mLowShelf.reset();
    mMidPeak.reset();
    mHighShelf.reset();
    mLowPass.reset();
    mVocalLowLp.reset();
    for (int b = 0; b < 5; ++b) {
        mMusicEqL[b].reset();
        mMusicEqR[b].reset();
        mCachedMusicBandDb[b] = -999.0f;
    }
    mCachedLowCut = -1.0f;
    mCachedBass = -999.0f;
    mCachedMid = -999.0f;
    mCachedTreble = -999.0f;
    mCachedHighCut = -1.0f;
    mCachedVocalBassHz = -1.0f;
    mSampleRate.store(sampleRate, std::memory_order_release);
    updateBiquadsIfNeeded();

    for (int k = 0; k < 4; ++k) {
        mHilbertI[k].c = kHilbertCi[k];
        mHilbertI[k].reset();
        mHilbertQ[k].c = kHilbertCq[k];
        mHilbertQ[k].reset();
    }
    mHilbertIDelay = 0.0;
    mShiftPhase = 0.0;
    mGateEnv = 0.0f;
    mGateGain = 1.0f;
    mGateOpen = false;

    mSmoothedGain = mMicGain.load(std::memory_order_relaxed);
    mSmoothedMute = mMuted.load(std::memory_order_relaxed) ? 0.0f : 1.0f;
    mSmoothedMonitor = mMonitorOut.load(std::memory_order_relaxed) ? 1.0f : 0.0f;
    mSmoothedMusicGain = mMusicGain.load(std::memory_order_relaxed);
    const bool vcInit = mVocalCutEnabled.load(std::memory_order_relaxed);
    mSmoothedVocalCut = vcInit ? mVocalCutStrength.load(std::memory_order_relaxed) : 0.0f;
    mSmoothedMonoMix = (vcInit && mVocalMonoSafe.load(std::memory_order_relaxed)) ? 1.0f : 0.0f;
    mWasFxActive = mEchoEnabled.load(std::memory_order_relaxed);
    mWasMuted = mMuted.load(std::memory_order_relaxed);
    mWasFreqShiftActive = mFreqShiftEnabled.load(std::memory_order_relaxed);
    mDemoCounter = 0;
    mDemoPhase1 = 0.0;
    mDemoPhase2 = 0.0;
}

void OboeDspEngine::clearFxBuffers() {
    std::fill(mDelayBuf.begin(), mDelayBuf.end(), 0.0f);
    mDelayWriteIdx = 0;
    for (int i = 0; i < 4; ++i) mCombs[i].clear();
    for (int i = 0; i < 2; ++i) mAllPass[i].clear();
    for (int k = 0; k < 4; ++k) {
        mHilbertI[k].reset();
        mHilbertQ[k].reset();
    }
    mHilbertIDelay = 0.0;
    mShiftPhase = 0.0;
    mGateEnv = 0.0f;
}

void OboeDspEngine::setMute(bool muted) {
    mMuted.store(muted, std::memory_order_release);
}

void OboeDspEngine::setMonitorOut(bool enabled) {
    mMonitorOut.store(enabled, std::memory_order_release);
}

void OboeDspEngine::setDemoMode(bool enabled) {
    mDemoMode.store(enabled, std::memory_order_release);
}

void OboeDspEngine::setEchoParams(bool enabled, float echoMix, float delayMs, float feedback, float reverbMix) {
    mEchoEnabled.store(enabled, std::memory_order_release);
    mEchoMix.store(std::clamp(echoMix, 0.0f, 1.0f), std::memory_order_release);
    mDelayMs.store(std::clamp(delayMs, 60.0f, 600.0f), std::memory_order_release);
    mFeedback.store(std::clamp(feedback, 0.0f, 0.70f), std::memory_order_release);
    mReverbMix.store(std::clamp(reverbMix, 0.0f, 0.60f), std::memory_order_release);
}

void OboeDspEngine::setEqParams(float micGain, float lowCutHz, float bassDb, float midDb, float trebleDb, bool limiterEnabled) {
    mMicGain.store(std::clamp(micGain, 0.0f, 2.5f), std::memory_order_release);
    mLowCutHz.store(std::clamp(lowCutHz, 20.0f, 250.0f), std::memory_order_release);
    mBassDb.store(std::clamp(bassDb, -12.0f, 12.0f), std::memory_order_release);
    mMidDb.store(std::clamp(midDb, -12.0f, 12.0f), std::memory_order_release);
    mTrebleDb.store(std::clamp(trebleDb, -12.0f, 12.0f), std::memory_order_release);
    mLimiterEnabled.store(limiterEnabled, std::memory_order_release);
}

void OboeDspEngine::setAntiFeedbackParams(bool freqShiftEnabled, bool gateEnabled, float gateThresholdDb, float highCutHz) {
    mFreqShiftEnabled.store(freqShiftEnabled, std::memory_order_release);
    mGateEnabled.store(gateEnabled, std::memory_order_release);
    mGateThresholdDb.store(std::clamp(gateThresholdDb, -60.0f, -15.0f), std::memory_order_release);
    mHighCutHz.store(std::clamp(highCutHz, 3000.0f, 16000.0f), std::memory_order_release);
}

void OboeDspEngine::setMusicParams(
    float musicGain, bool muteMusic, bool eqEnabled,
    float b60, float b230, float b910, float b3600, float b12000
) {
    mMusicGain.store(std::clamp(musicGain, 0.0f, 1.5f), std::memory_order_release);
    mMuteMusic.store(muteMusic, std::memory_order_release);
    mMusicEqEnabled.store(eqEnabled, std::memory_order_release);
    mMusicBandDb[0].store(std::clamp(b60, -12.0f, 12.0f), std::memory_order_release);
    mMusicBandDb[1].store(std::clamp(b230, -12.0f, 12.0f), std::memory_order_release);
    mMusicBandDb[2].store(std::clamp(b910, -12.0f, 12.0f), std::memory_order_release);
    mMusicBandDb[3].store(std::clamp(b3600, -12.0f, 12.0f), std::memory_order_release);
    mMusicBandDb[4].store(std::clamp(b12000, -12.0f, 12.0f), std::memory_order_release);
}

void OboeDspEngine::setVocalCutParams(bool enabled, float strength, float bassKeepHz, bool monoSafe) {
    mVocalCutEnabled.store(enabled, std::memory_order_release);
    mVocalCutStrength.store(std::clamp(strength, 0.0f, 1.0f), std::memory_order_release);
    mVocalBassKeepHz.store(std::clamp(bassKeepHz, 60.0f, 320.0f), std::memory_order_release);
    mVocalMonoSafe.store(monoSafe, std::memory_order_release);
}

int32_t OboeDspEngine::getMusicFreeFrames() const {
    if (mMusicClearReq.load(std::memory_order_acquire)) {
        return 0;
    }
    const uint32_t w = mMusicWritePos.load(std::memory_order_relaxed);
    const uint32_t r = mMusicReadPos.load(std::memory_order_acquire);
    const uint32_t used = w - r;
    if (used >= kMusicRingSize) return 0;
    return static_cast<int32_t>(kMusicRingSize - used);
}

int32_t OboeDspEngine::pushMusicStereo(const float *left, const float *right, int32_t count) {
    if (!left || !right || count <= 0 || mMusicClearReq.load(std::memory_order_acquire)) {
        return 0;
    }
    const uint32_t w = mMusicWritePos.load(std::memory_order_relaxed);
    const uint32_t r = mMusicReadPos.load(std::memory_order_acquire);
    const uint32_t used = w - r;
    if (used >= kMusicRingSize) return 0;
    const uint32_t freeSpace = kMusicRingSize - used;
    const uint32_t toWrite = std::min<uint32_t>(static_cast<uint32_t>(count), freeSpace);
    for (uint32_t i = 0; i < toWrite; ++i) {
        const uint32_t idx = (w + i) & kMusicRingMask;
        mMusicRingL[idx] = left[i];
        mMusicRingR[idx] = right[i];
    }
    mMusicWritePos.store(w + toWrite, std::memory_order_release);
    return static_cast<int32_t>(toWrite);
}

void OboeDspEngine::clearMusicBuffer() {
    mMusicMidRms.store(0.0f, std::memory_order_relaxed);
    mMusicSideRms.store(0.0f, std::memory_order_relaxed);
    if (!mRunning.load(std::memory_order_acquire)) {
        const uint32_t w = mMusicWritePos.load(std::memory_order_relaxed);
        mMusicReadPos.store(w, std::memory_order_release);
        mMusicClearReq.store(false, std::memory_order_release);
    } else {
        mMusicClearReq.store(true, std::memory_order_release);
    }
}

DspTelemetry OboeDspEngine::getTelemetry() const {
    DspTelemetry t;
    t.running = mRunning.load(std::memory_order_acquire);
    t.isAAudio = mIsAAudio.load(std::memory_order_relaxed);
    t.isExclusive = mIsExclusive.load(std::memory_order_relaxed);
    t.sampleRate = mSampleRate.load(std::memory_order_relaxed);
    t.burstFrames = mBurstFrames.load(std::memory_order_relaxed);
    t.latencyMs = mLatencyMs.load(std::memory_order_relaxed);
    t.inputRms = mInputRms.load(std::memory_order_relaxed);
    t.outputRms = mOutputRms.load(std::memory_order_relaxed);
    t.clipped = mClipFlag.exchange(false, std::memory_order_acq_rel);
    t.needsRestart = mNeedsRestart.load(std::memory_order_acquire);
    t.musicMidRms = mMusicMidRms.load(std::memory_order_relaxed);
    t.musicSideRms = mMusicSideRms.load(std::memory_order_relaxed);
    return t;
}

void OboeDspEngine::updateBiquadsIfNeeded() {
    const float lc = mLowCutHz.load(std::memory_order_relaxed);
    const float bs = mBassDb.load(std::memory_order_relaxed);
    const float md = mMidDb.load(std::memory_order_relaxed);
    const float tr = mTrebleDb.load(std::memory_order_relaxed);
    const float hc = mHighCutHz.load(std::memory_order_relaxed);
    const float vb = mVocalBassKeepHz.load(std::memory_order_relaxed);

    if (std::fabs(lc - mCachedLowCut) > 0.1f) {
        computeHighPass(mHighPass, lc, 0.7071f);
        mCachedLowCut = lc;
    }
    if (std::fabs(bs - mCachedBass) > 0.05f) {
        computeLowShelf(mLowShelf, 200.0f, bs);
        mCachedBass = bs;
    }
    if (std::fabs(md - mCachedMid) > 0.05f) {
        computePeaking(mMidPeak, 1200.0f, 1.0f, md);
        mCachedMid = md;
    }
    if (std::fabs(tr - mCachedTreble) > 0.05f) {
        computeHighShelf(mHighShelf, 4000.0f, tr);
        mCachedTreble = tr;
    }
    if (std::fabs(hc - mCachedHighCut) > 1.0f) {
        computeLowPass(mLowPass, hc, 0.7071f);
        mCachedHighCut = hc;
    }
    if (std::fabs(vb - mCachedVocalBassHz) > 0.5f) {
        computeLowPass(mVocalLowLp, vb, 0.7071f);
        mCachedVocalBassHz = vb;
    }

    static constexpr float kMusicFreqs[5] = { 60.0f, 230.0f, 910.0f, 3600.0f, 12000.0f };
    for (int b = 0; b < 5; ++b) {
        const float db = mMusicBandDb[b].load(std::memory_order_relaxed);
        if (std::fabs(db - mCachedMusicBandDb[b]) > 0.05f) {
            if (b == 0) {
                computeLowShelf(mMusicEqL[b], kMusicFreqs[b], db);
            } else if (b == 4) {
                computeHighShelf(mMusicEqL[b], kMusicFreqs[b], db);
            } else {
                computePeaking(mMusicEqL[b], kMusicFreqs[b], 1.0f, db);
            }
            mMusicEqR[b].copyCoeffsFrom(mMusicEqL[b]);
            mCachedMusicBandDb[b] = db;
        }
    }
}

void OboeDspEngine::computeHighPass(Biquad &f, float freq, float q) {
    const float sr = static_cast<float>(std::max<int32_t>(8000, mSampleRate.load(std::memory_order_relaxed)));
    const float fc = std::clamp(freq, 20.0f, sr * 0.45f);
    const float w = 2.0f * kPi * fc / sr;
    const float cosW = std::cos(w);
    const float sinW = std::sin(w);
    const float alpha = sinW / (2.0f * q);
    const float a0 = 1.0f + alpha;
    f.b0 = ((1.0f + cosW) * 0.5f) / a0;
    f.b1 = (-(1.0f + cosW)) / a0;
    f.b2 = f.b0;
    f.a1 = (-2.0f * cosW) / a0;
    f.a2 = (1.0f - alpha) / a0;
}

void OboeDspEngine::computeLowShelf(Biquad &f, float freq, float gainDb) {
    const float sr = static_cast<float>(std::max<int32_t>(8000, mSampleRate.load(std::memory_order_relaxed)));
    const float fc = std::clamp(freq, 20.0f, sr * 0.45f);
    const float A = std::pow(10.0f, gainDb / 40.0f);
    const float w = 2.0f * kPi * fc / sr;
    const float cosW = std::cos(w);
    const float sinW = std::sin(w);
    const float alpha = (sinW * 0.5f) * std::sqrt(2.0f);
    const float twoSqrtAAlpha = 2.0f * std::sqrt(A) * alpha;
    const float a0 = (A + 1.0f) + (A - 1.0f) * cosW + twoSqrtAAlpha;
    f.b0 = (A * ((A + 1.0f) - (A - 1.0f) * cosW + twoSqrtAAlpha)) / a0;
    f.b1 = (2.0f * A * ((A - 1.0f) - (A + 1.0f) * cosW)) / a0;
    f.b2 = (A * ((A + 1.0f) - (A - 1.0f) * cosW - twoSqrtAAlpha)) / a0;
    f.a1 = (-2.0f * ((A - 1.0f) + (A + 1.0f) * cosW)) / a0;
    f.a2 = ((A + 1.0f) + (A - 1.0f) * cosW - twoSqrtAAlpha) / a0;
}

void OboeDspEngine::computePeaking(Biquad &f, float freq, float q, float gainDb) {
    const float sr = static_cast<float>(std::max<int32_t>(8000, mSampleRate.load(std::memory_order_relaxed)));
    const float fc = std::clamp(freq, 20.0f, sr * 0.45f);
    const float A = std::pow(10.0f, gainDb / 40.0f);
    const float w = 2.0f * kPi * fc / sr;
    const float cosW = std::cos(w);
    const float sinW = std::sin(w);
    const float alpha = sinW / (2.0f * q);
    const float a0 = 1.0f + alpha / A;
    f.b0 = (1.0f + alpha * A) / a0;
    f.b1 = (-2.0f * cosW) / a0;
    f.b2 = (1.0f - alpha * A) / a0;
    f.a1 = (-2.0f * cosW) / a0;
    f.a2 = (1.0f - alpha / A) / a0;
}

void OboeDspEngine::computeHighShelf(Biquad &f, float freq, float gainDb) {
    const float sr = static_cast<float>(std::max<int32_t>(8000, mSampleRate.load(std::memory_order_relaxed)));
    const float fc = std::clamp(freq, 20.0f, sr * 0.45f);
    const float A = std::pow(10.0f, gainDb / 40.0f);
    const float w = 2.0f * kPi * fc / sr;
    const float cosW = std::cos(w);
    const float sinW = std::sin(w);
    const float alpha = (sinW * 0.5f) * std::sqrt(2.0f);
    const float twoSqrtAAlpha = 2.0f * std::sqrt(A) * alpha;
    const float a0 = (A + 1.0f) - (A - 1.0f) * cosW + twoSqrtAAlpha;
    f.b0 = (A * ((A + 1.0f) + (A - 1.0f) * cosW + twoSqrtAAlpha)) / a0;
    f.b1 = (-2.0f * A * ((A - 1.0f) + (A + 1.0f) * cosW)) / a0;
    f.b2 = (A * ((A + 1.0f) + (A - 1.0f) * cosW - twoSqrtAAlpha)) / a0;
    f.a1 = (2.0f * ((A - 1.0f) - (A + 1.0f) * cosW)) / a0;
    f.a2 = ((A + 1.0f) - (A - 1.0f) * cosW - twoSqrtAAlpha) / a0;
}

void OboeDspEngine::computeLowPass(Biquad &f, float freq, float q) {
    const float sr = static_cast<float>(std::max<int32_t>(8000, mSampleRate.load(std::memory_order_relaxed)));
    const float fc = std::clamp(freq, 20.0f, sr * 0.45f);
    const float w = 2.0f * kPi * fc / sr;
    const float cosW = std::cos(w);
    const float sinW = std::sin(w);
    const float alpha = sinW / (2.0f * q);
    const float a0 = 1.0f + alpha;
    f.b0 = ((1.0f - cosW) * 0.5f) / a0;
    f.b1 = (1.0f - cosW) / a0;
    f.b2 = f.b0;
    f.a1 = (-2.0f * cosW) / a0;
    f.a2 = (1.0f - alpha) / a0;
}

float OboeDspEngine::nextDemoSample() {
    const double sr = static_cast<double>(std::max<int32_t>(8000, mSampleRate.load(std::memory_order_relaxed)));
    const uint32_t period = static_cast<uint32_t>(sr * 1.5);
    const uint32_t pos = mDemoCounter % std::max<uint32_t>(1u, period);
    ++mDemoCounter;

    const double t = static_cast<double>(pos) / sr;
    if (t > 0.46) return 0.0f;

    // Two-note vocal-range phrase: C4 (261.63 Hz) -> E4 (329.63 Hz)
    const double freq = (t < 0.19) ? 261.63 : 329.63;
    const double inc = (2.0 * static_cast<double>(kPi) * freq) / sr;
    mDemoPhase1 += inc;
    mDemoPhase2 += inc * 2.0;
    if (mDemoPhase1 >= 2.0 * static_cast<double>(kPi)) mDemoPhase1 -= 2.0 * static_cast<double>(kPi);
    if (mDemoPhase2 >= 2.0 * static_cast<double>(kPi)) mDemoPhase2 -= 2.0 * static_cast<double>(kPi);

    float env = 0.0f;
    if (t < 0.02) env = static_cast<float>(t / 0.02) * 0.55f;
    else if (t < 0.16) env = 0.48f;
    else if (t < 0.19) env = 0.16f;
    else if (t < 0.22) env = 0.52f;
    else env = 0.45f * static_cast<float>(std::max(0.0, 1.0 - (t - 0.22) / 0.24));

    const double wave = 0.72 * std::sin(mDemoPhase1) + 0.28 * std::sin(mDemoPhase2);
    return static_cast<float>(wave) * env;
}

static inline float softLimitSample(float s, bool limiter) {
    if (limiter) {
        const float absY = std::fabs(s);
        if (absY > 0.75f) {
            const float sign = (s >= 0.0f) ? 1.0f : -1.0f;
            const float excess = (absY - 0.75f) / 0.25f;
            return sign * (0.75f + 0.23f * std::tanh(excess));
        }
        return s;
    }
    return std::clamp(s, -1.0f, 1.0f);
}

oboe::DataCallbackResult OboeDspEngine::onAudioReady(
    oboe::AudioStream *audioStream,
    void *audioData,
    int32_t numFrames
) {
    (void)audioStream;
    if (!audioData || numFrames <= 0) {
        return oboe::DataCallbackResult::Continue;
    }

    float *outFloat = (mOutFormat == oboe::AudioFormat::Float) ? static_cast<float *>(audioData) : nullptr;
    int16_t *outI16 = (mOutFormat == oboe::AudioFormat::I16) ? static_cast<int16_t *>(audioData) : nullptr;
    const int32_t outCh = std::max<int32_t>(1, mOutChannels);

    if (!mRunning.load(std::memory_order_acquire)) {
        const size_t total = static_cast<size_t>(numFrames) * static_cast<size_t>(outCh);
        if (outFloat) std::fill(outFloat, outFloat + total, 0.0f);
        else if (outI16) std::fill(outI16, outI16 + total, static_cast<int16_t>(0));
        return oboe::DataCallbackResult::Continue;
    }

    updateBiquadsIfNeeded();

    const bool demoMode = mDemoMode.load(std::memory_order_relaxed);
    const bool musicOnly = mMusicOnly.load(std::memory_order_relaxed);
    const bool muted = mMuted.load(std::memory_order_relaxed);
    const bool monitorOut = mMonitorOut.load(std::memory_order_relaxed);
    const bool muteMusic = mMuteMusic.load(std::memory_order_relaxed);
    const bool musicEqOn = mMusicEqEnabled.load(std::memory_order_relaxed);
    const bool vocalCutOn = mVocalCutEnabled.load(std::memory_order_relaxed);
    const float targetVocalCut = vocalCutOn ? mVocalCutStrength.load(std::memory_order_relaxed) : 0.0f;
    const float targetMonoMix = (vocalCutOn && mVocalMonoSafe.load(std::memory_order_relaxed)) ? 1.0f : 0.0f;

    const bool echoOn = mEchoEnabled.load(std::memory_order_relaxed);
    const float echoMix = mEchoMix.load(std::memory_order_relaxed);
    const float safeFb = std::min(0.70f, std::max(0.0f, mFeedback.load(std::memory_order_relaxed)));
    const float revMix = mReverbMix.load(std::memory_order_relaxed);
    const bool limiter = mLimiterEnabled.load(std::memory_order_relaxed);
    const bool freqShiftOn = mFreqShiftEnabled.load(std::memory_order_relaxed);
    const bool gateOn = mGateEnabled.load(std::memory_order_relaxed);
    const float gateThreshDb = mGateThresholdDb.load(std::memory_order_relaxed);
    const bool useLowPass = mHighCutHz.load(std::memory_order_relaxed) < 15900.0f;

    // Instant tail flush when toggling MUTE ON or Echo/Reverb OFF
    if ((muted && !mWasMuted) || (!echoOn && mWasFxActive)) {
        clearFxBuffers();
    }
    if (!freqShiftOn && mWasFreqShiftActive) {
        for (int k = 0; k < 4; ++k) {
            mHilbertI[k].reset();
            mHilbertQ[k].reset();
        }
        mHilbertIDelay = 0.0;
        mShiftPhase = 0.0;
    }
    mWasMuted = muted;
    mWasFxActive = echoOn;
    mWasFreqShiftActive = freqShiftOn;

    // Read non-blocking mic input frames
    int32_t framesRead = 0;
    const int32_t inCh = std::max<int32_t>(1, mInChannels);
    const int32_t maxReadFrames = static_cast<int32_t>(mInputBuffer.size()) / inCh;
    const int32_t framesToRead = std::min<int32_t>(numFrames, maxReadFrames);

    if (!demoMode && !musicOnly && mInStream && framesToRead > 0) {
        if (mInFormat == oboe::AudioFormat::Float) {
            auto r = mInStream->read(mInputBuffer.data(), framesToRead, 0);
            if (r) framesRead = r.value();
        } else if (mInFormat == oboe::AudioFormat::I16) {
            auto r = mInStream->read(mInputBufferI16.data(), framesToRead, 0);
            if (r) {
                framesRead = r.value();
                const int32_t n = framesRead * inCh;
                for (int32_t j = 0; j < n; ++j) {
                    mInputBuffer[static_cast<size_t>(j)] = static_cast<float>(mInputBufferI16[static_cast<size_t>(j)]) / 32768.0f;
                }
            }
        }
        if (mDrainInputOnStart && mDrainCallbacks > 0) {
            framesRead = 0;
            if (--mDrainCallbacks <= 0) mDrainInputOnStart = false;
        }
    }

    const float sr = static_cast<float>(std::max<int32_t>(8000, mSampleRate.load(std::memory_order_relaxed)));
    const float targetGain = mMicGain.load(std::memory_order_relaxed);
    const float targetMute = muted ? 0.0f : 1.0f;
    const float targetMon = (monitorOut && !muted) ? 1.0f : 0.0f;
    const float targetMusicGain = (muted && muteMusic) ? 0.0f : mMusicGain.load(std::memory_order_relaxed);

    if (mMusicClearReq.exchange(false, std::memory_order_acquire)) {
        mMusicReadPos.store(mMusicWritePos.load(std::memory_order_acquire), std::memory_order_release);
        mVocalLowLp.reset();
        for (int b = 0; b < 5; ++b) {
            mMusicEqL[b].reset();
            mMusicEqR[b].reset();
        }
    }
    uint32_t musicRead = mMusicReadPos.load(std::memory_order_relaxed);
    const uint32_t musicWrite = mMusicWritePos.load(std::memory_order_acquire);

    const float gateOpenLin = std::pow(10.0f, gateThreshDb / 20.0f);
    const float gateCloseLin = std::pow(10.0f, (gateThreshDb - 4.0f) / 20.0f);
    const float gateEnvCoeff = std::exp(-1.0f / (0.005f * sr));
    const float gateAtkCoeff = 1.0f - std::exp(-1.0f / (0.002f * sr));
    const float gateRelCoeff = 1.0f - std::exp(-1.0f / (0.130f * sr));
    const double phaseInc = (2.0 * static_cast<double>(kPi) * 5.0) / static_cast<double>(sr);
    const size_t delayLen = std::max<size_t>(1, mDelayBuf.size());
    const float targetDelaySamples = std::clamp(
        (mDelayMs.load(std::memory_order_relaxed) / 1000.0f) * sr,
        1.0f,
        static_cast<float>(delayLen - 2)
    );

    float inSqSum = 0.0f;
    float outSqSum = 0.0f;
    float musicMidSqSum = 0.0f;
    float musicSideSqSum = 0.0f;
    int32_t musicFramesRead = 0;
    bool clipped = false;

    for (int32_t i = 0; i < numFrames; ++i) {
        // 1. Acquire mono mic input sample
        float raw = 0.0f;
        if (demoMode) {
            raw = nextDemoSample();
        } else if (!musicOnly && i < framesRead) {
            if (inCh == 1) {
                raw = mInputBuffer[static_cast<size_t>(i)];
            } else {
                const size_t base = static_cast<size_t>(i * inCh);
                raw = 0.5f * (mInputBuffer[base] + mInputBuffer[base + 1]);
            }
        }
        inSqSum += raw * raw;

        // Smooth control ramps to avoid zipper/pop artifacts
        mSmoothedGain += 0.01f * (targetGain - mSmoothedGain);
        mSmoothedMute += 0.05f * (targetMute - mSmoothedMute);
        mSmoothedMonitor += 0.02f * (targetMon - mSmoothedMonitor);
        mSmoothedMusicGain += 0.01f * (targetMusicGain - mSmoothedMusicGain);
        mSmoothedVocalCut += 0.005f * (targetVocalCut - mSmoothedVocalCut);
        mSmoothedMonoMix += 0.005f * (targetMonoMix - mSmoothedMonoMix);

        // 2. Low-Cut -> Noise Gate -> 3-Band EQ -> High-Cut
        float x = raw * mSmoothedGain;
        x = mHighPass.process(x);

        if (gateOn) {
            const float absX = std::fabs(x);
            if (absX > mGateEnv) mGateEnv = absX;
            else mGateEnv = mGateEnv * gateEnvCoeff + absX * (1.0f - gateEnvCoeff);
            if (mGateEnv < 1e-12f) mGateEnv = 0.0f;
            if (mGateEnv >= gateOpenLin) mGateOpen = true;
            else if (mGateEnv <= gateCloseLin) mGateOpen = false;
            const float targetG = mGateOpen ? 1.0f : 0.0f;
            const float coeff = (targetG > mGateGain) ? gateAtkCoeff : gateRelCoeff;
            mGateGain += coeff * (targetG - mGateGain);
            if (mGateGain < 1e-12f) mGateGain = 0.0f;
            x *= mGateGain;
        } else {
            mGateGain = 1.0f;
            mGateOpen = true;
        }

        x = mLowShelf.process(x);
        x = mMidPeak.process(x);
        x = mHighShelf.process(x);
        if (useLowPass) {
            x = mLowPass.process(x);
        }

        // 3. Echo (linear-interpolated delay)
        float wetEcho = 0.0f;
        float readPos = static_cast<float>(mDelayWriteIdx) - targetDelaySamples;
        if (readPos < 0.0f) readPos += static_cast<float>(delayLen);
        const size_t i0 = static_cast<size_t>(readPos) % delayLen;
        const size_t i1 = (i0 + 1) % delayLen;
        const float frac = readPos - std::floor(readPos);
        const float delayed = mDelayBuf[i0] + frac * (mDelayBuf[i1] - mDelayBuf[i0]);

        if (echoOn && !muted) {
            float fbSample = x + delayed * safeFb;
            if (std::fabs(fbSample) < 1e-18f) fbSample = 0.0f;
            mDelayBuf[mDelayWriteIdx] = std::clamp(fbSample, -1.5f, 1.5f);
            wetEcho = delayed * echoMix;
        } else {
            mDelayBuf[mDelayWriteIdx] = 0.0f;
            wetEcho = 0.0f;
        }
        if (++mDelayWriteIdx >= delayLen) mDelayWriteIdx = 0;

        // 4. Schroeder Reverb
        float wetRev = 0.0f;
        if (echoOn && !muted && revMix > 0.001f) {
            float combSum = 0.0f;
            const float revIn = x * 0.25f;
            for (int c = 0; c < 4; ++c) combSum += mCombs[c].process(revIn);
            float ap = combSum;
            for (int a = 0; a < 2; ++a) ap = mAllPass[a].process(ap);
            wetRev = ap * revMix;
        }

        float y = (x + wetEcho + wetRev) * mSmoothedMute;

        // 5. +5 Hz SSB frequency shifter breaks acoustic feedback phase coherence
        if (freqShiftOn && !muted) {
            double iVal = static_cast<double>(y);
            double qVal = static_cast<double>(y);
            for (int k = 0; k < 4; ++k) {
                iVal = mHilbertI[k].process(iVal);
                qVal = mHilbertQ[k].process(qVal);
            }
            const double iDelayed = mHilbertIDelay;
            mHilbertIDelay = iVal;
            const double shifted = iDelayed * std::cos(mShiftPhase) + qVal * std::sin(mShiftPhase);
            mShiftPhase += phaseInc;
            if (mShiftPhase >= 2.0 * static_cast<double>(kPi)) {
                mShiftPhase -= 2.0 * static_cast<double>(kPi);
            }
            y = static_cast<float>(shifted);
        }

        // 6. Stereo Backing Track -> Center Vocal Remover (Mid-Side L-R) -> 5-Band Stereo Music EQ
        float inL = 0.0f;
        float inR = 0.0f;
        if (musicRead != musicWrite) {
            const uint32_t idx = musicRead & kMusicRingMask;
            inL = mMusicRingL[idx];
            inR = mMusicRingR[idx];
            ++musicRead;

            const float rawMid = 0.5f * (inL + inR);
            const float rawSide = 0.5f * (inL - inR);
            musicMidSqSum += rawMid * rawMid;
            musicSideSqSum += rawSide * rawSide;
            ++musicFramesRead;
        }

        float musL = inL;
        float musR = inR;
        const float cut = mSmoothedVocalCut;
        if (cut > 0.0005f) {
            const float mid = 0.5f * (inL + inR);
            const float side = 0.5f * (inL - inR);
            // 2nd-order Butterworth LP keeps bass/kick centered while stripping vocal band (-21 to -33 dB)
            const float midBass = mVocalLowLp.process(mid);
            const float midHigh = mid - midBass;
            const float outMid = midBass + midHigh * (1.0f - cut);
            // Gentle makeup boost prevents backing track from sounding quiet after center removal
            const float outSide = side * (1.0f + 0.65f * cut);

            const float wideL = outMid + outSide;
            const float wideR = outMid - outSide;
            // Mono-Safe mode outputs same polarity to L & R so mono speakers (Mii Pro) do not cancel out side instruments
            const float monoMix = mSmoothedMonoMix;
            musL = wideL;
            musR = wideR * (1.0f - monoMix) + wideL * monoMix;
        } else {
            // Keep LP state warm at zero when vocal cut is bypassed
            mVocalLowLp.reset();
        }

        musL *= mSmoothedMusicGain;
        musR *= mSmoothedMusicGain;
        if (musicEqOn) {
            for (int b = 0; b < 5; ++b) {
                musL = mMusicEqL[b].process(musL);
                musR = mMusicEqR[b].process(musR);
            }
        }

        const float micOut = y * mSmoothedMonitor;
        float mixedL = softLimitSample(micOut + musL, limiter);
        float mixedR = softLimitSample(micOut + musR, limiter);

        if (std::fabs(mixedL) >= 0.96f || std::fabs(mixedR) >= 0.96f) {
            clipped = true;
        }
        if (!std::isfinite(mixedL)) mixedL = 0.0f;
        if (!std::isfinite(mixedR)) mixedR = 0.0f;
        outSqSum += 0.5f * (mixedL * mixedL + mixedR * mixedR);

        const size_t baseOut = static_cast<size_t>(i * outCh);
        if (outFloat) {
            if (outCh == 1) {
                outFloat[baseOut] = 0.5f * (mixedL + mixedR);
            } else {
                outFloat[baseOut] = mixedL;
                outFloat[baseOut + 1] = mixedR;
                for (int32_t c = 2; c < outCh; ++c) {
                    outFloat[baseOut + static_cast<size_t>(c)] = 0.0f;
                }
            }
        } else if (outI16) {
            if (outCh == 1) {
                const float monoM = 0.5f * (mixedL + mixedR);
                outI16[baseOut] = static_cast<int16_t>(std::clamp(monoM, -1.0f, 1.0f) * 32767.0f);
            } else {
                outI16[baseOut] = static_cast<int16_t>(std::clamp(mixedL, -1.0f, 1.0f) * 32767.0f);
                outI16[baseOut + 1] = static_cast<int16_t>(std::clamp(mixedR, -1.0f, 1.0f) * 32767.0f);
                for (int32_t c = 2; c < outCh; ++c) {
                    outI16[baseOut + static_cast<size_t>(c)] = static_cast<int16_t>(0);
                }
            }
        }
    }

    mMusicReadPos.store(musicRead, std::memory_order_release);

    const float denom = static_cast<float>(std::max<int32_t>(1, numFrames));
    mInputRms.store(std::sqrt(inSqSum / denom), std::memory_order_relaxed);
    mOutputRms.store(std::sqrt(outSqSum / denom), std::memory_order_relaxed);
    if (musicFramesRead > 0) {
        const float mDenom = static_cast<float>(musicFramesRead);
        mMusicMidRms.store(std::sqrt(musicMidSqSum / mDenom), std::memory_order_relaxed);
        mMusicSideRms.store(std::sqrt(musicSideSqSum / mDenom), std::memory_order_relaxed);
    } else {
        mMusicMidRms.store(0.0f, std::memory_order_relaxed);
        mMusicSideRms.store(0.0f, std::memory_order_relaxed);
    }
    if (clipped) {
        mClipFlag.store(true, std::memory_order_relaxed);
    }

    return oboe::DataCallbackResult::Continue;
}

void OboeDspEngine::onErrorAfterClose(oboe::AudioStream *oboeStream, oboe::Result error) {
    (void)oboeStream;
    LOGE("Oboe stream error after close: %s", oboe::convertToText(error));
    if (error == oboe::Result::ErrorDisconnected) {
        mNeedsRestart.store(true, std::memory_order_release);
    }
}
""",
    "app/src/main/cpp/native-lib.cpp": r"""
#include <jni.h>
#include <algorithm>

#include "OboeDspEngine.h"

static OboeDspEngine gEngine;

extern "C" {

JNIEXPORT jboolean JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeStart(
        JNIEnv *, jobject, jboolean demoMode, jboolean hwAec, jboolean musicOnly) {
    return gEngine.start(demoMode == JNI_TRUE, hwAec == JNI_TRUE, musicOnly == JNI_TRUE)
        ? JNI_TRUE : JNI_FALSE;
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeStop(JNIEnv *, jobject) {
    gEngine.stop();
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeClearRestartFlag(JNIEnv *, jobject) {
    gEngine.clearRestartFlag();
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeSetMute(JNIEnv *, jobject, jboolean muted) {
    gEngine.setMute(muted == JNI_TRUE);
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeSetMonitorOut(JNIEnv *, jobject, jboolean enabled) {
    gEngine.setMonitorOut(enabled == JNI_TRUE);
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeSetDemoMode(JNIEnv *, jobject, jboolean enabled) {
    gEngine.setDemoMode(enabled == JNI_TRUE);
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeSetEchoParams(
        JNIEnv *, jobject,
        jboolean enabled, jfloat echoMix, jfloat delayMs, jfloat feedback, jfloat reverbMix) {
    gEngine.setEchoParams(enabled == JNI_TRUE, echoMix, delayMs, feedback, reverbMix);
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeSetEqParams(
        JNIEnv *, jobject,
        jfloat micGain, jfloat lowCutHz, jfloat bassDb, jfloat midDb, jfloat trebleDb, jboolean limiterEnabled) {
    gEngine.setEqParams(micGain, lowCutHz, bassDb, midDb, trebleDb, limiterEnabled == JNI_TRUE);
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeSetAntiFeedbackParams(
        JNIEnv *, jobject,
        jboolean freqShiftEnabled, jboolean gateEnabled, jfloat gateThresholdDb, jfloat highCutHz) {
    gEngine.setAntiFeedbackParams(
        freqShiftEnabled == JNI_TRUE,
        gateEnabled == JNI_TRUE,
        gateThresholdDb,
        highCutHz
    );
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeSetMusicParams(
        JNIEnv *, jobject,
        jfloat musicGain, jboolean muteMusic, jboolean eqEnabled,
        jfloat b60, jfloat b230, jfloat b910, jfloat b3600, jfloat b12000) {
    gEngine.setMusicParams(
        musicGain,
        muteMusic == JNI_TRUE,
        eqEnabled == JNI_TRUE,
        b60, b230, b910, b3600, b12000
    );
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeSetVocalCutParams(
        JNIEnv *, jobject,
        jboolean enabled, jfloat strength, jfloat bassKeepHz, jboolean monoSafe) {
    gEngine.setVocalCutParams(
        enabled == JNI_TRUE,
        strength,
        bassKeepHz,
        monoSafe == JNI_TRUE
    );
}

JNIEXPORT jint JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeGetMusicFreeFrames(JNIEnv *, jobject) {
    return gEngine.getMusicFreeFrames();
}

JNIEXPORT jint JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativePushMusicStereo(
        JNIEnv *env, jobject, jfloatArray leftArr, jfloatArray rightArr, jint offset, jint count) {
    if (leftArr == nullptr || rightArr == nullptr || offset < 0 || count <= 0) return 0;
    const jsize leftLen = env->GetArrayLength(leftArr);
    const jsize rightLen = env->GetArrayLength(rightArr);
    const jsize minLen = std::min(leftLen, rightLen);
    if (offset >= minLen) return 0;
    const int32_t safeCount = std::min<int32_t>(count, static_cast<int32_t>(minLen - offset));
    if (safeCount <= 0) return 0;

    jfloat *lPtr = env->GetFloatArrayElements(leftArr, nullptr);
    jfloat *rPtr = env->GetFloatArrayElements(rightArr, nullptr);
    int32_t written = 0;
    if (lPtr != nullptr && rPtr != nullptr) {
        written = gEngine.pushMusicStereo(lPtr + offset, rPtr + offset, safeCount);
    }
    if (lPtr != nullptr) env->ReleaseFloatArrayElements(leftArr, lPtr, JNI_ABORT);
    if (rPtr != nullptr) env->ReleaseFloatArrayElements(rightArr, rPtr, JNI_ABORT);
    return written;
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeClearMusicBuffer(JNIEnv *, jobject) {
    gEngine.clearMusicBuffer();
}

JNIEXPORT jdoubleArray JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeGetTelemetry(JNIEnv *env, jobject) {
    const DspTelemetry t = gEngine.getTelemetry();
    jdouble values[12] = {
        t.running ? 1.0 : 0.0,
        t.isAAudio ? 1.0 : 0.0,
        t.isExclusive ? 1.0 : 0.0,
        static_cast<jdouble>(t.sampleRate),
        static_cast<jdouble>(t.burstFrames),
        t.latencyMs,
        static_cast<jdouble>(t.inputRms),
        static_cast<jdouble>(t.outputRms),
        t.clipped ? 1.0 : 0.0,
        t.needsRestart ? 1.0 : 0.0,
        static_cast<jdouble>(t.musicMidRms),
        static_cast<jdouble>(t.musicSideRms)
    };
    jdoubleArray arr = env->NewDoubleArray(12);
    if (arr != nullptr) {
        env->SetDoubleArrayRegion(arr, 0, 12, values);
    }
    return arr;
}

}  // extern "C"
""",
    "app/src/main/java/com/miipro/micdsp/NativeAudioEngine.kt": r"""
package com.miipro.micdsp

class NativeAudioEngine {
    val isLoaded: Boolean = try {
        System.loadLibrary("miipromicdsp")
        true
    } catch (t: Throwable) {
        false
    }

    external fun nativeStart(demoMode: Boolean, hwAec: Boolean, musicOnly: Boolean): Boolean
    external fun nativeStop()
    external fun nativeClearRestartFlag()

    external fun nativeSetMute(muted: Boolean)
    external fun nativeSetMonitorOut(enabled: Boolean)
    external fun nativeSetDemoMode(enabled: Boolean)

    external fun nativeSetEchoParams(
        enabled: Boolean,
        echoMix: Float,
        delayMs: Float,
        feedback: Float,
        reverbMix: Float
    )

    external fun nativeSetEqParams(
        micGain: Float,
        lowCutHz: Float,
        bassDb: Float,
        midDb: Float,
        trebleDb: Float,
        limiterEnabled: Boolean
    )

    external fun nativeSetAntiFeedbackParams(
        freqShiftEnabled: Boolean,
        gateEnabled: Boolean,
        gateThresholdDb: Float,
        highCutHz: Float
    )

    external fun nativeSetMusicParams(
        musicGain: Float,
        muteMusic: Boolean,
        eqEnabled: Boolean,
        b60: Float,
        b230: Float,
        b910: Float,
        b3600: Float,
        b12000: Float
    )

    external fun nativeSetVocalCutParams(
        enabled: Boolean,
        strength: Float,
        bassKeepHz: Float,
        monoSafe: Boolean
    )

    external fun nativeGetMusicFreeFrames(): Int
    external fun nativePushMusicStereo(
        leftArr: FloatArray,
        rightArr: FloatArray,
        offset: Int,
        count: Int
    ): Int
    external fun nativeClearMusicBuffer()
    external fun nativeGetTelemetry(): DoubleArray
}
""",
    "app/src/main/java/com/miipro/micdsp/LevelMeterView.kt": r"""
package com.miipro.micdsp

import android.content.Context
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.LinearGradient
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.Shader
import android.view.View
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.min

/**
 * Dual RMS level bar (INPUT & OUTPUT) mapped from -60 dB to 0 dB with peak hold marker.
 */
class LevelMeterView(context: Context) : View(context) {

    private var inLevel = 0f
    private var outLevel = 0f
    private var outPeak = 0f

    private val bgPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#0C0D11")
    }
    private val borderPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#2A2E39")
        style = Paint.Style.STROKE
        strokeWidth = 2f
    }
    private val inPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#2ECC71")
    }
    private val outPaint = Paint(Paint.ANTI_ALIAS_FLAG)
    private val peakPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
        color = Color.parseColor("#F1F3F5")
    }
    private val rect = RectF()
    private var lastGradientWidth = 0f

    private fun rmsToNorm(rms: Float): Float {
        if (rms <= 0.0001f) return 0f
        val db = 20.0 * log10(rms.toDouble())
        return min(1.0, max(0.0, (db + 60.0) / 60.0)).toFloat()
    }

    fun updateLevels(inputRms: Float, outputRms: Float) {
        val targetIn = rmsToNorm(inputRms)
        val targetOut = rmsToNorm(outputRms)
        inLevel = if (targetIn > inLevel) targetIn else inLevel * 0.78f + targetIn * 0.22f
        outLevel = if (targetOut > outLevel) targetOut else outLevel * 0.78f + targetOut * 0.22f
        outPeak = if (outLevel >= outPeak) outLevel else max(outLevel, outPeak - 0.015f)
        invalidate()
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val w = width.toFloat()
        val h = height.toFloat()
        if (w <= 0f || h <= 0f) return

        val pad = 6f
        val gap = 6f
        val barH = (h - pad * 2f - gap) / 2f
        val usableW = max(1f, w - pad * 2f)

        if (lastGradientWidth != w) {
            outPaint.shader = LinearGradient(
                pad, 0f, pad + usableW, 0f,
                intArrayOf(
                    Color.parseColor("#2ECC71"),
                    Color.parseColor("#D4AF63"),
                    Color.parseColor("#F39C12"),
                    Color.parseColor("#E74C3C")
                ),
                floatArrayOf(0f, 0.58f, 0.80f, 1f),
                Shader.TileMode.CLAMP
            )
            lastGradientWidth = w
        }

        // Background track
        rect.set(1f, 1f, w - 1f, h - 1f)
        canvas.drawRoundRect(rect, 12f, 12f, bgPaint)
        canvas.drawRoundRect(rect, 12f, 12f, borderPaint)

        // Input RMS bar (top)
        val inW = usableW * inLevel
        if (inW > 2f) {
            rect.set(pad, pad, pad + inW, pad + barH)
            canvas.drawRoundRect(rect, barH / 2f, barH / 2f, inPaint)
        }

        // Output RMS bar (bottom)
        val outTop = pad + barH + gap
        val outW = usableW * outLevel
        if (outW > 2f) {
            rect.set(pad, outTop, pad + outW, outTop + barH)
            canvas.drawRoundRect(rect, barH / 2f, barH / 2f, outPaint)
        }

        // Output peak hold marker
        if (outPeak > 0.02f) {
            val px = pad + usableW * outPeak
            canvas.drawRect(px - 2f, outTop, px + 2f, outTop + barH, peakPaint)
        }
    }
}
""",
    "app/src/main/java/com/miipro/micdsp/MainActivity.kt": r"""
package com.miipro.micdsp

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.content.res.ColorStateList
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.media.AudioFormat
import android.media.MediaCodec
import android.media.MediaExtractor
import android.media.MediaFormat
import android.net.Uri
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.provider.OpenableColumns
import android.util.TypedValue
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.SeekBar
import android.widget.TextView
import android.widget.Toast
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.appcompat.widget.SwitchCompat
import androidx.core.content.ContextCompat
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import java.nio.ByteOrder
import java.util.Locale
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicInteger
import java.util.concurrent.atomic.AtomicLong
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.min

/**
 * Mii Pro Mic DSP — Native Low-Latency Console (Kotlin + C++ Oboe/AAudio).
 * Includes Anti-Feedback DSP (+5 Hz Freq Shift, Noise Gate, High-Cut),
 * Mic Echo/Reverb/EQ, Stereo Backing Track Player with 5-Band Music EQ,
 * and true Mid-Side Center Vocal Removal (L-R) with Bass Retention & Mono-Safe output.
 */
class MainActivity : AppCompatActivity() {

    private val engine = NativeAudioEngine()
    private val uiHandler = Handler(Looper.getMainLooper())

    // Studio Dark-Gold Palette
    private val colBg = Color.parseColor("#111216")
    private val colCard = Color.parseColor("#181A20")
    private val colInner = Color.parseColor("#111216")
    private val colBorder = Color.parseColor("#2A2E39")
    private val colGold = Color.parseColor("#D4AF63")
    private val colGoldLight = Color.parseColor("#E7C986")
    private val colGreen = Color.parseColor("#2ECC71")
    private val colPurple = Color.parseColor("#9B59B6")
    private val colPurpleLight = Color.parseColor("#D7A9EB")
    private val colRed = Color.parseColor("#E74C3C")
    private val colAmber = Color.parseColor("#F39C12")
    private val colText = Color.parseColor("#F1F3F5")
    private val colMuted = Color.parseColor("#9AA1AE")

    // Engine & Mic DSP State
    private var isRunning = false
    private var isDemo = false
    private var isMusicOnlyEngine = false
    private var isMuted = false
    private var monitorOut = true
    private var hwAecEnabled = false
    private var echoEnabled = false
    private var echoMix = 0
    private var delayMs = 220
    private var feedback = 28
    private var reverbMix = 0
    private var micGain = 100
    private var lowCutHz = 100
    private var bassDb = -2
    private var midDb = 3
    private var trebleDb = 2
    private var limiterEnabled = true

    // Anti-Feedback State
    private var freqShiftEnabled = false
    private var gateEnabled = false
    private var gateThresholdDb = -40
    private var highCutHz = 16000

    // Music Player, Stereo 5-Band EQ & Center Vocal Remover State
    private var musicVolume = 80
    private var muteMusic = false
    private var musicEqEnabled = true
    private var musicPreset = "flat"
    private val musicBandDb = intArrayOf(0, 0, 0, 0, 0)
    private var vocalCutEnabled = false
    private var vocalCutStrength = 100
    private var vocalBassKeepHz = 160
    private var vocalMonoSafe = true
    private var currentSampleRate = 48000

    // Background Stereo PCM Music Decoder State
    private var selectedMusicUri: Uri? = null
    private var selectedMusicName = "ยังไม่ได้เลือกไฟล์เพลง"
    private val sourceChannelCount = AtomicInteger(0)
    private val isMusicPlaying = AtomicBoolean(false)
    private val musicStopReq = AtomicBoolean(false)
    private val musicSeekReqUs = AtomicLong(-1L)
    private val musicPosUs = AtomicLong(0L)
    private val musicDurationUs = AtomicLong(0L)
    private var musicDecoderThread: Thread? = null
    private var isUserSeekingMusic = false
    private var smoothedMidRms = 0f
    private var smoothedSideRms = 0f

    private var isSyncingUi = false
    private var pendingStartAfterPerm = false
    private var lastAutoRestartMs = 0L
    private var lastClipShownMs = 0L

    // UI References
    private lateinit var statusPill: TextView
    private lateinit var telemetryText: TextView
    private lateinit var inputDbText: TextView
    private lateinit var outputDbText: TextView
    private lateinit var clipBadge: TextView
    private lateinit var levelMeterView: LevelMeterView

    private lateinit var startBtn: Button
    private lateinit var muteBtn: Button
    private lateinit var demoBtn: Button
    private lateinit var monitorSwitch: SwitchCompat
    private lateinit var hwAecSwitch: SwitchCompat

    private lateinit var freqShiftSwitch: SwitchCompat
    private lateinit var gateSwitch: SwitchCompat
    private lateinit var gateSeek: SeekBar
    private lateinit var gateVal: TextView
    private lateinit var highCutSeek: SeekBar
    private lateinit var highCutVal: TextView

    private lateinit var echoSwitch: SwitchCompat
    private lateinit var echoMixSeek: SeekBar
    private lateinit var echoMixVal: TextView
    private lateinit var delaySeek: SeekBar
    private lateinit var delayVal: TextView
    private lateinit var fbSeek: SeekBar
    private lateinit var fbVal: TextView
    private lateinit var revSeek: SeekBar
    private lateinit var revVal: TextView

    private lateinit var gainSeek: SeekBar
    private lateinit var gainVal: TextView
    private lateinit var lowCutSeek: SeekBar
    private lateinit var lowCutVal: TextView
    private lateinit var bassSeek: SeekBar
    private lateinit var bassVal: TextView
    private lateinit var midSeek: SeekBar
    private lateinit var midVal: TextView
    private lateinit var trebleSeek: SeekBar
    private lateinit var trebleVal: TextView
    private lateinit var limiterSwitch: SwitchCompat

    private lateinit var musicPickBtn: Button
    private lateinit var musicPlayBtn: Button
    private lateinit var musicTrackTitle: TextView
    private lateinit var musicTimeText: TextView
    private lateinit var musicStereoBadge: TextView
    private lateinit var musicSeekBar: SeekBar
    private lateinit var musicVolSeek: SeekBar
    private lateinit var musicVolVal: TextView
    private lateinit var muteMusicSwitch: SwitchCompat
    private lateinit var vocalCutSwitch: SwitchCompat
    private lateinit var vocalStrengthSeek: SeekBar
    private lateinit var vocalStrengthVal: TextView
    private lateinit var vocalBassSeek: SeekBar
    private lateinit var vocalBassVal: TextView
    private lateinit var vocalMonoSafeSwitch: SwitchCompat
    private lateinit var musicEqSwitch: SwitchCompat
    private lateinit var musicPresetModeBadge: TextView
    private val musicPresetBtns = mutableMapOf<String, Button>()
    private val musicBandSeeks = arrayOfNulls<SeekBar>(5)
    private val musicBandVals = arrayOfNulls<TextView>(5)

    private val permLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            if (pendingStartAfterPerm) {
                pendingStartAfterPerm = false
                startAudioEngine(demo = false, musicOnly = false)
            }
        } else {
            pendingStartAfterPerm = false
            toast("ไม่ได้รับอนุญาตไมโครโฟน — ลองกดโหมดทดสอบ (Demo) หรือเปิดเพลงได้ครับ")
        }
    }

    private val pickMusicLauncher = registerForActivityResult(
        ActivityResultContracts.OpenDocument()
    ) { uri ->
        if (uri != null) {
            onMusicFileSelected(uri)
        }
    }

    private val pollRunnable = object : Runnable {
        override fun run() {
            pollTelemetry()
            uiHandler.postDelayed(this, 60L)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        loadPrefs()
        buildUi()
        syncUi()

        if (!engine.isLoaded) {
            toast("โหลด native audio library ไม่สำเร็จ")
        }
        uiHandler.post(pollRunnable)
    }

    override fun onDestroy() {
        uiHandler.removeCallbacks(pollRunnable)
        stopMusicDecoder()
        if (engine.isLoaded) {
            try {
                engine.nativeStop()
            } catch (_: Throwable) {
            }
        }
        super.onDestroy()
    }

    // -------------------------------------------------------------------------
    // UI Construction (Studio Dark-Gold Theme)
    // -------------------------------------------------------------------------
    private fun buildUi() {
        val scroll = ScrollView(this).apply {
            setBackgroundColor(colBg)
            isFillViewport = true
        }
        ViewCompat.setOnApplyWindowInsetsListener(scroll) { v, insets ->
            val bars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            v.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            insets
        }

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(14), dp(14), dp(14), dp(28))
        }
        scroll.addView(root)

        // 1. Header Card
        val header = makeCard(colCard, colBorder)
        val headerTop = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val titleCol = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        titleCol.addView(TextView(this).apply {
            text = "Mii Pro Mic DSP"
            textSize = 21f
            setTypeface(null, Typeface.BOLD)
            setTextColor(colGold)
        })
        titleCol.addView(TextView(this).apply {
            text = "Native Low-Latency • Oboe / AAudio"
            textSize = 11.5f
            setTextColor(colMuted)
        })
        statusPill = TextView(this).apply {
            text = "พร้อมใช้งาน"
            textSize = 11f
            setTypeface(null, Typeface.BOLD)
            setTextColor(colMuted)
            setPadding(dp(10), dp(5), dp(10), dp(5))
            background = roundBg(colInner, colBorder, 999)
        }
        headerTop.addView(titleCol)
        headerTop.addView(statusPill)
        header.addView(headerTop, lpMatch(bottomMarginDp = 8))

        telemetryText = TextView(this).apply {
            text = "API: -- | Mode: -- | SR: -- | Burst: -- | Est. Lat: -- ms"
            textSize = 10.5f
            typeface = Typeface.MONOSPACE
            setTextColor(colGoldLight)
            setPadding(dp(10), dp(6), dp(10), dp(6))
            background = roundBg(colInner, colBorder, 8)
        }
        header.addView(telemetryText)
        root.addView(header, lpCard())

        // 2. Main Controls Card
        val ctrlCard = makeCard(colCard, colBorder)
        val btnRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        startBtn = Button(this).apply {
            text = "เปิดไมค์สด (Start)"
            isAllCaps = false
            textSize = 14.5f
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.parseColor("#0B1A11"))
            background = roundBg(colGreen, colGreen, 12)
            setPadding(dp(8), dp(14), dp(8), dp(14))
            setOnClickListener {
                if (isRunning && !isMusicOnlyEngine) {
                    stopMicOrDemoKeepMusicIfPlaying()
                } else {
                    requestMicAndStart()
                }
            }
        }
        muteBtn = Button(this).apply {
            text = "MUTE ไมค์"
            isAllCaps = false
            textSize = 14.5f
            setTypeface(null, Typeface.BOLD)
            setTextColor(colRed)
            background = roundBg(Color.parseColor("#2A1D1F"), colRed, 12)
            setPadding(dp(8), dp(14), dp(8), dp(14))
            setOnClickListener { toggleMute() }
        }
        btnRow.addView(startBtn, lpHalf(rightDp = 5))
        btnRow.addView(muteBtn, lpHalf(leftDp = 5))
        ctrlCard.addView(btnRow, lpMatch(bottomMarginDp = 10))

        demoBtn = Button(this).apply {
            text = "ทดสอบเสียงจำลอง (Demo C4 → E4)"
            isAllCaps = false
            textSize = 12.5f
            setTypeface(null, Typeface.BOLD)
            setTextColor(colPurpleLight)
            background = roundBg(Color.parseColor("#241B2D"), colPurple, 10)
            setPadding(dp(8), dp(10), dp(8), dp(10))
            setOnClickListener {
                if (isRunning && isDemo) {
                    stopMicOrDemoKeepMusicIfPlaying()
                } else {
                    startAudioEngine(demo = true, musicOnly = false)
                }
            }
        }
        ctrlCard.addView(demoBtn, lpMatch(bottomMarginDp = 10))

        monitorSwitch = addSwitchRow(ctrlCard, "ส่งเสียงออกลำโพง (Monitor Out)", colGreen) { checked ->
            monitorOut = checked
            pushAllParams()
            savePrefs()
            syncUi()
        }
        hwAecSwitch = addSwitchRow(ctrlCard, "ตัดก้องฮาร์ดแวร์ (AEC - อาจหน่วงเพิ่มนิดนึง)", colAmber) { checked ->
            hwAecEnabled = checked
            savePrefs()
            if (isRunning && !isDemo && !isMusicOnlyEngine) {
                toast("กำลังรีสตาร์ทไมค์เพื่อสลับ AEC...")
                startAudioEngine(demo = false, musicOnly = false)
            }
        }
        root.addView(ctrlCard, lpCard())

        // 3. Signal Meter Card
        val meterCard = makeCard(colCard, colBorder)
        val meterHeader = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        meterHeader.addView(TextView(this).apply {
            text = "มาตรวัดสัญญาณ (IN / OUT)"
            textSize = 13.5f
            setTypeface(null, Typeface.BOLD)
            setTextColor(colText)
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        clipBadge = TextView(this).apply {
            text = "CLIP!"
            textSize = 10.5f
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.WHITE)
            background = roundBg(colRed, colRed, 6)
            setPadding(dp(8), dp(2), dp(8), dp(2))
            visibility = View.GONE
        }
        meterHeader.addView(clipBadge)
        meterCard.addView(meterHeader, lpMatch(bottomMarginDp = 8))

        levelMeterView = LevelMeterView(this)
        meterCard.addView(levelMeterView, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(34)).apply {
            bottomMargin = dp(6)
        })

        val dbRow = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        inputDbText = TextView(this).apply {
            text = "IN: -∞ dB"
            textSize = 11.5f
            typeface = Typeface.MONOSPACE
            setTextColor(colGreen)
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        outputDbText = TextView(this).apply {
            text = "OUT: -∞ dB"
            textSize = 11.5f
            typeface = Typeface.MONOSPACE
            setTextColor(colGold)
            gravity = Gravity.END
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        dbRow.addView(inputDbText)
        dbRow.addView(outputDbText)
        meterCard.addView(dbRow)
        root.addView(meterCard, lpCard())

        // 4. Mic One-Tap Presets Card
        val presetCard = makeCard(colCard, colBorder)
        presetCard.addView(sectionTitle("พรีเซ็ตไมค์กดทีเดียวจบ (Mic Presets)", colGold), lpMatch(bottomMarginDp = 8))
        val pRow1 = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        pRow1.addView(makePresetBtn("พูดชัด ไร้ Echo") {
            applyPreset(false, 0, 220, 25, 0, 100, -2, 3, 2, true, "พูดชัด ไร้ Echo")
        }, lpHalf(rightDp = 4))
        pRow1.addView(makePresetBtn("คาราโอเกะ นุ่มๆ") {
            applyPreset(true, 22, 220, 28, 15, 80, 1, 1, 2, true, "คาราโอเกะ นุ่มๆ")
        }, lpHalf(leftDp = 4))

        val pRow2 = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        pRow2.addView(makePresetBtn("ลดบวม / ลดหอน") {
            applyPreset(false, 0, 180, 20, 0, 160, -6, 1, -3, true, "ลดบวม / ลดหอน")
        }, lpHalf(rightDp = 4))
        pRow2.addView(makePresetBtn("เสียงทุ้ม พอดแคสต์") {
            applyPreset(false, 0, 180, 20, 0, 70, 4, -1, 1, true, "เสียงทุ้ม พอดแคสต์")
        }, lpHalf(leftDp = 4))

        val pRow3 = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        pRow3.addView(makePresetBtn("กันหอนระยะใกล้ 1 ม. (แนะนำสายสั้น)") {
            applyPreset(false, 0, 180, 20, 0, 180, -8, 2, -4, true, "กันหอนระยะใกล้ 1 ม.", true, true, -38, 6000)
        }.apply {
            background = roundBg(Color.parseColor("#2A2216"), colGold, 10)
            setTextColor(colGoldLight)
        }, LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT))

        presetCard.addView(pRow1, lpMatch(bottomMarginDp = 8))
        presetCard.addView(pRow2, lpMatch(bottomMarginDp = 8))
        presetCard.addView(pRow3)
        root.addView(presetCard, lpCard())

        // 5. Anti-Feedback DSP Card
        val afCard = makeCard(colCard, Color.parseColor("#8A6E33"))
        afCard.addView(sectionTitle("โหมดกันหอน (Anti-Feedback DSP)", colGoldLight), lpMatch(bottomMarginDp = 4))
        afCard.addView(TextView(this).apply {
            text = "ช่วยลดหอนเวลาสาย AUX สั้น (ควรลดเสียงลำโพงและหันหน้าลำโพงออกด้วยครับ)"
            textSize = 11.5f
            setTextColor(colMuted)
        }, lpMatch(bottomMarginDp = 8))

        freqShiftSwitch = addSwitchRow(afCard, "กันหอน Freq Shift (+5 Hz)", colGold) { checked ->
            freqShiftEnabled = checked
            pushAntiFeedbackParams(); savePrefs(); syncUi()
            toast(if (checked) "เปิด Freq Shift (+5 Hz) กันหอนแล้ว" else "ปิด Freq Shift แล้ว")
        }
        gateSwitch = addSwitchRow(afCard, "Noise Gate (ตัดเสียงวนตอนเงียบ)", colGreen) { checked ->
            gateEnabled = checked
            pushAntiFeedbackParams(); savePrefs(); syncUi()
            toast(if (checked) "เปิด Noise Gate แล้ว" else "ปิด Noise Gate แล้ว")
        }
        val gt = addSliderRow(afCard, "ระดับตัดเสียง Gate (-60 ถึง -15 dB)", 45, colGreen) { p ->
            gateThresholdDb = -60 + p
            if (!gateEnabled) gateEnabled = true
            pushAntiFeedbackParams(); savePrefs(); syncUi()
        }
        gateVal = gt.first; gateSeek = gt.second

        val hc = addSliderRow(afCard, "High-Cut (ตัดเสียงหวีดแหลม)", 52, colGold) { p ->
            highCutHz = 3000 + p * 250
            pushAntiFeedbackParams(); savePrefs(); syncUi()
        }
        highCutVal = hc.first; highCutSeek = hc.second
        root.addView(afCard, lpCard())

        // 6. Echo & Reverb Card
        val fxCard = makeCard(colCard, Color.parseColor("#5B3A6E"))
        fxCard.addView(sectionTitle("เสียงก้อง (Echo & Reverb)", colPurpleLight), lpMatch(bottomMarginDp = 6))
        echoSwitch = addSwitchRow(fxCard, "เปิด Echo & Reverb (ปิด=ตัดขาดทันที)", colPurple) { checked ->
            echoEnabled = checked
            if (checked && echoMix == 0 && reverbMix == 0) echoMix = 22
            pushEchoParams(); savePrefs(); syncUi()
            toast(if (checked) "เปิด Echo & Reverb แล้ว" else "ตัด Echo & Reverb ทิ้งทันที")
        }
        val em = addSliderRow(fxCard, "Echo Mix (ปริมาณเสียงก้อง)", 100, colPurple) { p ->
            echoMix = p
            if (p > 0 && !echoEnabled) echoEnabled = true
            pushEchoParams(); savePrefs(); syncUi()
        }
        echoMixVal = em.first; echoMixSeek = em.second

        val dt = addSliderRow(fxCard, "Delay Time (60-600 ms)", 108, colPurple) { p ->
            delayMs = 60 + p * 5
            pushEchoParams(); savePrefs(); syncUi()
        }
        delayVal = dt.first; delaySeek = dt.second

        val fb = addSliderRow(fxCard, "Feedback (จำกัดสูงสุด 70%)", 70, colPurple) { p ->
            feedback = p
            pushEchoParams(); savePrefs(); syncUi()
        }
        fbVal = fb.first; fbSeek = fb.second

        val rv = addSliderRow(fxCard, "Reverb (ความก้องห้อง)", 60, colPurple) { p ->
            reverbMix = p
            if (p > 0 && !echoEnabled) echoEnabled = true
            pushEchoParams(); savePrefs(); syncUi()
        }
        revVal = rv.first; revSeek = rv.second
        root.addView(fxCard, lpCard())

        // 7. Mic EQ, Gain & Limiter Card
        val eqCard = makeCard(colCard, colBorder)
        val eqHead = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        eqHead.addView(sectionTitle("โทนเสียงไมค์ (Mic EQ & Gain)", colGold).apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        eqHead.addView(Button(this).apply {
            text = "รีเซ็ต EQ ไมค์"
            isAllCaps = false
            textSize = 11f
            setTextColor(colMuted)
            background = roundBg(Color.parseColor("#222630"), colBorder, 8)
            setPadding(dp(10), dp(4), dp(10), dp(4))
            setOnClickListener {
                micGain = 100; lowCutHz = 20; bassDb = 0; midDb = 0; trebleDb = 0
                pushEqParams(); savePrefs(); syncUi()
                toast("รีเซ็ต EQ ไมค์แล้ว")
            }
        })
        eqCard.addView(eqHead, lpMatch(bottomMarginDp = 8))

        val gn = addSliderRow(eqCard, "ความดังไมค์ (Mic Gain)", 250, colGold) { p ->
            micGain = p; pushEqParams(); savePrefs(); syncUi()
        }
        gainVal = gn.first; gainSeek = gn.second

        val lc = addSliderRow(eqCard, "Low-Cut (ตัดเสียงลม/ฮัม 20-250 Hz)", 46, colGold) { p ->
            lowCutHz = 20 + p * 5; pushEqParams(); savePrefs(); syncUi()
        }
        lowCutVal = lc.first; lowCutSeek = lc.second

        val bs = addSliderRow(eqCard, "Bass (ทุ้ม 200 Hz)", 24, colGold) { p ->
            bassDb = -12 + p; pushEqParams(); savePrefs(); syncUi()
        }
        bassVal = bs.first; bassSeek = bs.second

        val md = addSliderRow(eqCard, "Mid (กลาง 1.2 kHz)", 24, colGold) { p ->
            midDb = -12 + p; pushEqParams(); savePrefs(); syncUi()
        }
        midVal = md.first; midSeek = md.second

        val tr = addSliderRow(eqCard, "Treble (แหลม 4 kHz)", 24, colGold) { p ->
            trebleDb = -12 + p; pushEqParams(); savePrefs(); syncUi()
        }
        trebleVal = tr.first; trebleSeek = tr.second

        limiterSwitch = addSwitchRow(eqCard, "กันเสียงแตก (Soft Limiter)", colGreen) { checked ->
            limiterEnabled = checked
            pushEqParams(); savePrefs(); syncUi()
        }
        root.addView(eqCard, lpCard())

        // 8. Stereo Backing Track Player, True Vocal Remover & 5-Band Music EQ
        val musicCard = makeCard(colCard, Color.parseColor("#2A6B4A"))
        val musicHead = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val musicTitleCol = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        musicTitleCol.addView(sectionTitle("ตัวเล่นเพลง, ตัดเสียงร้อง & EQ เพลง", colGreen))
        musicTitleCol.addView(TextView(this).apply {
            text = "เล่นแบบ Stereo แท้ พร้อมตัดเสียงร้อง L-R และ EQ 5 แบนด์"
            textSize = 11f
            setTextColor(colMuted)
        })
        musicPickBtn = Button(this).apply {
            text = "เลือกไฟล์เพลง"
            isAllCaps = false
            textSize = 12f
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.parseColor("#0B1A11"))
            background = roundBg(colGreen, colGreen, 10)
            setPadding(dp(12), dp(8), dp(12), dp(8))
            setOnClickListener {
                pickMusicLauncher.launch(arrayOf("audio/*"))
            }
        }
        musicHead.addView(musicTitleCol)
        musicHead.addView(musicPickBtn)
        musicCard.addView(musicHead, lpMatch(bottomMarginDp = 8))

        val transportBox = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(10), dp(10), dp(10), dp(10))
            background = roundBg(colInner, colBorder, 10)
        }
        val transportTop = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        musicPlayBtn = Button(this).apply {
            text = "▶ เล่นเพลง"
            isAllCaps = false
            textSize = 12f
            setTypeface(null, Typeface.BOLD)
            setTextColor(colText)
            background = roundBg(Color.parseColor("#222630"), colGreen, 8)
            setPadding(dp(12), dp(6), dp(12), dp(6))
            isEnabled = false
            setOnClickListener { toggleMusicPlayPause() }
        }
        val trackInfoCol = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                leftMargin = dp(10)
            }
        }
        musicTrackTitle = TextView(this).apply {
            text = selectedMusicName
            textSize = 12.5f
            setTypeface(null, Typeface.BOLD)
            setTextColor(colText)
            maxLines = 1
        }
        musicTimeText = TextView(this).apply {
            text = "00:00 / 00:00"
            textSize = 11f
            typeface = Typeface.MONOSPACE
            setTextColor(colMuted)
        }
        trackInfoCol.addView(musicTrackTitle)
        trackInfoCol.addView(musicTimeText)
        transportTop.addView(musicPlayBtn)
        transportTop.addView(trackInfoCol)
        transportBox.addView(transportTop, lpMatch(bottomMarginDp = 6))

        musicSeekBar = SeekBar(this).apply {
            max = 1000
            progress = 0
            isEnabled = false
            progressTintList = ColorStateList.valueOf(colGreen)
            thumbTintList = ColorStateList.valueOf(colGreen)
            setPadding(dp(6), dp(4), dp(6), dp(4))
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(sb: SeekBar?, progress: Int, fromUser: Boolean) {
                    if (fromUser) {
                        val dur = musicDurationUs.get()
                        if (dur > 0L) {
                            val target = (dur * progress) / 1000L
                            musicTimeText.text = "${formatUs(target)} / ${formatUs(dur)}"
                        }
                    }
                }
                override fun onStartTrackingTouch(sb: SeekBar?) {
                    isUserSeekingMusic = true
                }
                override fun onStopTrackingTouch(sb: SeekBar?) {
                    val dur = musicDurationUs.get()
                    if (dur > 0L && sb != null) {
                        val target = (dur * sb.progress) / 1000L
                        musicPosUs.set(target)
                        musicSeekReqUs.set(target)
                    }
                    isUserSeekingMusic = false
                }
            })
        }
        transportBox.addView(musicSeekBar)

        musicStereoBadge = TextView(this).apply {
            text = "สถานะไฟล์เพลง: รอเลือกไฟล์ Stereo"
            textSize = 10.5f
            setTextColor(colMuted)
            setPadding(dp(8), dp(4), dp(8), dp(4))
            background = roundBg(Color.parseColor("#181B22"), colBorder, 6)
        }
        transportBox.addView(musicStereoBadge, lpMatch(topMarginDp = 4))
        musicCard.addView(transportBox, lpMatch(bottomMarginDp = 8))

        val mv = addSliderRow(musicCard, "ความดังเพลง (Music Volume)", 150, colGreen) { p ->
            musicVolume = p
            pushMusicParams(); savePrefs(); syncUi()
        }
        musicVolVal = mv.first
        musicVolSeek = mv.second

        muteMusicSwitch = addSwitchRow(musicCard, "ให้ปุ่ม MUTE ปิดเสียงเพลงคลอด้วย", colRed) { checked ->
            muteMusic = checked
            pushMusicParams(); savePrefs(); syncUi()
        }

        // Dedicated Real Center Vocal Remover Box (Mid-Side L-R + Bass Keep + Mono-Safe)
        val vcBox = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(10), dp(10), dp(10), dp(10))
            background = roundBg(Color.parseColor("#1D1726"), Color.parseColor("#734A91"), 10)
        }
        vcBox.addView(TextView(this).apply {
            text = "โหมดตัดเสียงร้องคาราโอเกะ (L-R Center Cut)"
            textSize = 13.5f
            setTypeface(null, Typeface.BOLD)
            setTextColor(colPurpleLight)
        }, lpMatch(bottomMarginDp = 2))
        vcBox.addView(TextView(this).apply {
            text = "หักล้างเสียงร้องที่อยู่ตรงกลางเพลง Stereo และเก็บเบสด้านล่างไว้ (ถ้าเพลงเป็น Mono หรือร้องมี Reverb กว้างอาจยังเหลือเสียงร้องจางๆ ครับ)"
            textSize = 10.5f
            setTextColor(colMuted)
        }, lpMatch(bottomMarginDp = 6))

        vocalCutSwitch = addSwitchRow(vcBox, "เปิดตัดเสียงร้อง (Vocal Cut ON/OFF)", colPurple) { checked ->
            vocalCutEnabled = checked
            if (checked && vocalCutStrength == 0) vocalCutStrength = 100
            pushVocalCutParams(); savePrefs(); syncUi()
            toast(if (checked) "เปิดตัดเสียงร้อง L-R แล้ว" else "ปิดตัดเสียงร้องแล้ว (คืนเสียงร้องปกติ)")
        }

        val vs = addSliderRow(vcBox, "ความแรงตัดเสียงร้อง (Vocal Cut Strength)", 100, colPurple) { p ->
            vocalCutStrength = p
            if (p > 0 && !vocalCutEnabled) vocalCutEnabled = true
            pushVocalCutParams(); savePrefs(); syncUi()
        }
        vocalStrengthVal = vs.first
        vocalStrengthSeek = vs.second

        val vb = addSliderRow(vcBox, "เก็บเสียงเบสต่ำกว่า (Bass Keep Hz)", 26, colGold) { p ->
            vocalBassKeepHz = 60 + p * 10
            pushVocalCutParams(); savePrefs(); syncUi()
        }
        vocalBassVal = vb.first
        vocalBassSeek = vb.second

        vocalMonoSafeSwitch = addSwitchRow(vcBox, "โหมดลำโพงเดี่ยว (Mono-Safe — แนะนำสำหรับ Mii Pro)", colAmber) { checked ->
            vocalMonoSafe = checked
            pushVocalCutParams(); savePrefs(); syncUi()
            toast(
                if (checked) "เปิด Mono-Safe แล้ว (กันดนตรีหายบนลำโพงเดี่ยว)"
                else "โหมด Stereo Wide (เหมาะกับหูฟัง/ลำโพงคู่)"
            )
        }
        musicCard.addView(vcBox, lpMatch(topMarginDp = 4, bottomMarginDp = 8))

        val mEqHeader = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        mEqHeader.addView(TextView(this).apply {
            text = "EQ ปรับเสียงเพลง (พรีเซ็ต & แมนนวล)"
            textSize = 13.5f
            setTypeface(null, Typeface.BOLD)
            setTextColor(colGreen)
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        musicPresetModeBadge = TextView(this).apply {
            text = "พรีเซ็ต: ปกติ"
            textSize = 10.5f
            setTextColor(colGoldLight)
            setPadding(dp(8), dp(3), dp(8), dp(3))
            background = roundBg(colInner, colBorder, 6)
        }
        mEqHeader.addView(musicPresetModeBadge)
        musicCard.addView(mEqHeader, lpMatch(topMarginDp = 2, bottomMarginDp = 6))

        musicEqSwitch = addSwitchRow(musicCard, "เปิดใช้งาน EQ เพลง (Music EQ ON/OFF)", colGreen) { checked ->
            musicEqEnabled = checked
            pushMusicParams(); savePrefs(); syncUi()
        }

        val mPresets = listOf(
            Triple("flat", "ปกติ (คืนเสียงร้อง)", intArrayOf(0, 0, 0, 0, 0)),
            Triple("bass", "เบสแน่น (Bass)", intArrayOf(6, 3, 0, 1, 2)),
            Triple("karaoke", "คาราโอเกะ (ตัดร้อง L-R)", intArrayOf(2, 1, -2, -2, 2)),
            Triple("clear", "โปร่งใส (Clear)", intArrayOf(-2, 0, 1, 3, 4)),
            Triple("pop", "ป๊อป / แสดงสด", intArrayOf(3, 1, -1, 2, 4)),
            Triple("antiboom", "กันลำโพงบวม", intArrayOf(-5, -2, 1, 2, 1))
        )
        musicPresetBtns.clear()
        for (rowIdx in 0 until 3) {
            val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
            for (colIdx in 0 until 2) {
                val (key, label, bands) = mPresets[rowIdx * 2 + colIdx]
                val btn = makePresetBtn(label) {
                    applyMusicPreset(key, label, bands)
                }
                musicPresetBtns[key] = btn
                row.addView(btn, if (colIdx == 0) lpHalf(rightDp = 4) else lpHalf(leftDp = 4))
            }
            musicCard.addView(row, lpMatch(bottomMarginDp = 6))
        }

        val bandLabels = arrayOf(
            "60 Hz (Sub / เบสลึก)",
            "230 Hz (Bass / ทุ้มอุ่น)",
            "910 Hz (Mid / กลาง-เสียงร้อง)",
            "3.6 kHz (Presence / คมชัด)",
            "12 kHz (Treble / แหลมใส)"
        )
        for (b in 0 until 5) {
            val bandIdx = b
            val pair = addSliderRow(musicCard, bandLabels[b], 24, colGreen) { p ->
                musicBandDb[bandIdx] = -12 + p
                musicPreset = "manual"
                if (!musicEqEnabled) musicEqEnabled = true
                pushMusicParams(); savePrefs(); syncUi()
            }
            musicBandVals[b] = pair.first
            musicBandSeeks[b] = pair.second
        }

        musicCard.addView(Button(this).apply {
            text = "รีเซ็ต EQ เพลง & ปิดตัดเสียงร้อง"
            isAllCaps = false
            textSize = 11.5f
            setTextColor(colMuted)
            background = roundBg(Color.parseColor("#222630"), colBorder, 8)
            setPadding(dp(12), dp(8), dp(12), dp(8))
            setOnClickListener {
                applyMusicPreset("flat", "ปกติ (คืนเสียงร้อง)", intArrayOf(0, 0, 0, 0, 0))
            }
        }, lpMatch(topMarginDp = 4))
        root.addView(musicCard, lpCard())

        // 9. Reset All Footer
        val resetAllBtn = Button(this).apply {
            text = "รีเซ็ตการตั้งค่าทั้งหมด"
            isAllCaps = false
            textSize = 13f
            setTextColor(colMuted)
            background = roundBg(colCard, colBorder, 12)
            setPadding(dp(12), dp(12), dp(12), dp(12))
            setOnClickListener {
                isMuted = false; monitorOut = true; echoEnabled = false; echoMix = 0
                delayMs = 220; feedback = 28; reverbMix = 0; micGain = 100
                lowCutHz = 100; bassDb = -2; midDb = 3; trebleDb = 2; limiterEnabled = true
                freqShiftEnabled = false; gateEnabled = false; gateThresholdDb = -40; highCutHz = 16000
                musicVolume = 80; muteMusic = false; musicEqEnabled = true; musicPreset = "flat"
                vocalCutEnabled = false; vocalCutStrength = 100; vocalBassKeepHz = 160; vocalMonoSafe = true
                for (b in 0 until 5) musicBandDb[b] = 0
                pushAllParams(); savePrefs(); syncUi()
                toast("รีเซ็ตค่าทั้งหมดเรียบร้อยแล้ว")
            }
        }
        root.addView(resetAllBtn, lpMatch())

        setContentView(scroll)
    }

    // -------------------------------------------------------------------------
    // UI Helpers
    // -------------------------------------------------------------------------
    private fun dp(value: Int): Int = TypedValue.applyDimension(
        TypedValue.COMPLEX_UNIT_DIP, value.toFloat(), resources.displayMetrics
    ).toInt()

    private fun roundBg(fillColor: Int, strokeColor: Int, radiusDp: Int): GradientDrawable {
        return GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            setColor(fillColor)
            setStroke(dp(1), strokeColor)
            cornerRadius = dp(radiusDp).toFloat()
        }
    }

    private fun makeCard(fill: Int, border: Int): LinearLayout {
        return LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            background = roundBg(fill, border, 14)
            setPadding(dp(14), dp(14), dp(14), dp(14))
        }
    }

    private fun sectionTitle(text: String, color: Int): TextView {
        return TextView(this).apply {
            this.text = text
            textSize = 15f
            setTypeface(null, Typeface.BOLD)
            setTextColor(color)
        }
    }

    private fun lpCard(): LinearLayout.LayoutParams {
        return LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        ).apply {
            bottomMargin = dp(12)
        }
    }

    private fun lpMatch(topMarginDp: Int = 0, bottomMarginDp: Int = 0): LinearLayout.LayoutParams {
        return LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT
        ).apply {
            topMargin = dp(topMarginDp)
            bottomMargin = dp(bottomMarginDp)
        }
    }

    private fun lpHalf(leftDp: Int = 0, rightDp: Int = 0): LinearLayout.LayoutParams {
        return LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
            leftMargin = dp(leftDp)
            rightMargin = dp(rightDp)
        }
    }

    private fun makePresetBtn(label: String, onClick: () -> Unit): Button {
        return Button(this).apply {
            text = label
            isAllCaps = false
            textSize = 12f
            setTypeface(null, Typeface.BOLD)
            setTextColor(colText)
            background = roundBg(colInner, colBorder, 10)
            setPadding(dp(8), dp(10), dp(8), dp(10))
            setOnClickListener { onClick() }
        }
    }

    private fun addSwitchRow(
        parent: LinearLayout,
        label: String,
        activeColor: Int,
        onToggle: (Boolean) -> Unit
    ): SwitchCompat {
        val row = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
            background = roundBg(colInner, colBorder, 10)
            setPadding(dp(12), dp(8), dp(10), dp(8))
        }
        row.addView(TextView(this).apply {
            text = label
            textSize = 12.5f
            setTextColor(colText)
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f).apply {
                rightMargin = dp(8)
            }
        })
        val sw = SwitchCompat(this).apply {
            val states = arrayOf(
                intArrayOf(android.R.attr.state_checked),
                intArrayOf(-android.R.attr.state_checked)
            )
            thumbTintList = ColorStateList(states, intArrayOf(Color.WHITE, Color.parseColor("#B0B7C3")))
            trackTintList = ColorStateList(states, intArrayOf(activeColor, Color.parseColor("#2A2E39")))
            setOnCheckedChangeListener { _, isChecked ->
                if (!isSyncingUi) onToggle(isChecked)
            }
        }
        row.addView(sw)
        parent.addView(row, lpMatch(bottomMarginDp = 8))
        return sw
    }

    private fun addSliderRow(
        parent: LinearLayout,
        label: String,
        maxProgress: Int,
        accentColor: Int,
        onProgress: (Int) -> Unit
    ): Pair<TextView, SeekBar> {
        val header = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        header.addView(TextView(this).apply {
            text = label
            textSize = 12f
            setTextColor(colText)
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        val valueTv = TextView(this).apply {
            text = "--"
            textSize = 12f
            typeface = Typeface.MONOSPACE
            setTypeface(typeface, Typeface.BOLD)
            setTextColor(accentColor)
        }
        header.addView(valueTv)
        parent.addView(header, lpMatch(topMarginDp = 4))

        val seek = SeekBar(this).apply {
            max = maxProgress
            progressTintList = ColorStateList.valueOf(accentColor)
            thumbTintList = ColorStateList.valueOf(accentColor)
            setPadding(dp(6), dp(4), dp(6), dp(6))
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(sb: SeekBar?, progress: Int, fromUser: Boolean) {
                    if (fromUser && !isSyncingUi) onProgress(progress)
                }
                override fun onStartTrackingTouch(sb: SeekBar?) {}
                override fun onStopTrackingTouch(sb: SeekBar?) {}
            })
        }
        parent.addView(seek, lpMatch(bottomMarginDp = 4))
        return Pair(valueTv, seek)
    }

    private fun toast(msg: String) {
        Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
    }

    private fun fmtDb(v: Int): String = if (v > 0) "+$v dB" else "$v dB"

    private fun formatRmsDb(rms: Float): String {
        if (rms <= 0.0001f) return "-∞ dB"
        val db = 20.0 * log10(rms.toDouble())
        return if (db <= -60.0) "-∞ dB" else String.format(Locale.US, "%.1f dB", db)
    }

    private fun formatUs(us: Long): String {
        val totalSec = max(0L, us / 1_000_000L)
        val m = totalSec / 60L
        val s = totalSec % 60L
        return String.format(Locale.US, "%02d:%02d", m, s)
    }

    // -------------------------------------------------------------------------
    // Audio Engine & Stereo Music Playback Controls
    // -------------------------------------------------------------------------
    private fun requestMicAndStart() {
        val hasPerm = ContextCompat.checkSelfPermission(
            this, Manifest.permission.RECORD_AUDIO
        ) == PackageManager.PERMISSION_GRANTED
        if (hasPerm) {
            startAudioEngine(demo = false, musicOnly = false)
        } else {
            pendingStartAfterPerm = true
            permLauncher.launch(Manifest.permission.RECORD_AUDIO)
        }
    }

    private fun startAudioEngine(demo: Boolean, musicOnly: Boolean) {
        if (!engine.isLoaded) {
            toast("ไม่สามารถเริ่มได้: ไม่พบ native library")
            return
        }
        if (demo && isMuted) {
            isMuted = false
        }
        pushAllParams()
        val ok = engine.nativeStart(demo, hwAecEnabled, musicOnly)
        if (ok) {
            isRunning = true
            isDemo = demo
            isMusicOnlyEngine = musicOnly && !demo
            val tel = engine.nativeGetTelemetry()
            if (tel.size >= 4 && tel[3].toInt() > 0) {
                currentSampleRate = tel[3].toInt()
            }
            pushAllParams()
            if (!musicOnly) {
                toast(if (demo) "เริ่มโหมดทดสอบ (Demo) แล้ว" else "เปิดไมค์สด Low-Latency แล้ว")
            }
        } else {
            isRunning = false
            isDemo = false
            isMusicOnlyEngine = false
            toast("เปิดระบบเสียงไม่สำเร็จ กรุณาเช็กสิทธิ์ไมค์หรือสายหูฟัง/AUX")
        }
        syncUi()
    }

    private fun stopMicOrDemoKeepMusicIfPlaying() {
        if (isMusicPlaying.get()) {
            startAudioEngine(demo = false, musicOnly = true)
            toast("ปิดไมค์แล้ว (คงเสียงเพลงเล่นต่อ)")
        } else {
            stopAudioEngine()
        }
    }

    private fun stopAudioEngine() {
        if (engine.isLoaded) {
            engine.nativeStop()
        }
        isRunning = false
        isDemo = false
        isMusicOnlyEngine = false
        smoothedMidRms = 0f
        smoothedSideRms = 0f
        levelMeterView.updateLevels(0f, 0f)
        inputDbText.text = "IN: -∞ dB"
        outputDbText.text = "OUT: -∞ dB"
        clipBadge.visibility = View.GONE
        syncUi()
    }

    private fun onMusicFileSelected(uri: Uri) {
        try {
            contentResolver.takePersistableUriPermission(
                uri, Intent.FLAG_GRANT_READ_URI_PERMISSION
            )
        } catch (_: Throwable) {
        }
        selectedMusicUri = uri
        selectedMusicName = queryDisplayName(uri)
        sourceChannelCount.set(0)
        smoothedMidRms = 0f
        smoothedSideRms = 0f
        musicPosUs.set(0L)
        musicDurationUs.set(0L)
        startMusicDecoder(uri, autoPlay = true)
        syncUi()
    }

    private fun queryDisplayName(uri: Uri): String {
        try {
            contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { c ->
                if (c.moveToFirst()) {
                    val idx = c.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                    if (idx >= 0) {
                        val name = c.getString(idx)
                        if (!name.isNullOrBlank()) return name
                    }
                }
            }
        } catch (_: Throwable) {
        }
        return uri.lastPathSegment ?: "ไฟล์เพลงที่เลือก"
    }

    private fun toggleMusicPlayPause() {
        val uri = selectedMusicUri
        if (uri == null) {
            pickMusicLauncher.launch(arrayOf("audio/*"))
            return
        }
        val t = musicDecoderThread
        if (t == null || !t.isAlive) {
            startMusicDecoder(uri, autoPlay = true)
            return
        }
        if (isMusicPlaying.get()) {
            isMusicPlaying.set(false)
            if (isRunning && isMusicOnlyEngine) {
                stopAudioEngine()
            }
        } else {
            val dur = musicDurationUs.get()
            if (dur > 0L && musicPosUs.get() >= dur - 50_000L) {
                musicPosUs.set(0L)
                musicSeekReqUs.set(0L)
            }
            if (!isRunning) {
                startAudioEngine(demo = false, musicOnly = true)
            }
            isMusicPlaying.set(true)
        }
        syncUi()
    }

    private fun stopMusicDecoder() {
        isMusicPlaying.set(false)
        musicStopReq.set(true)
        try {
            musicDecoderThread?.join(350L)
        } catch (_: Throwable) {
        }
        musicDecoderThread = null
        if (engine.isLoaded) {
            engine.nativeClearMusicBuffer()
        }
    }

    private fun startMusicDecoder(uri: Uri, autoPlay: Boolean) {
        stopMusicDecoder()
        if (!isRunning && autoPlay) {
            startAudioEngine(demo = false, musicOnly = true)
        }
        musicStopReq.set(false)
        musicSeekReqUs.set(-1L)
        isMusicPlaying.set(autoPlay)

        val thread = Thread({
            var extractor: MediaExtractor? = null
            var codec: MediaCodec? = null
            try {
                extractor = MediaExtractor()
                extractor.setDataSource(this, uri, null)

                var audioTrackIndex = -1
                var trackFormat: MediaFormat? = null
                for (idx in 0 until extractor.trackCount) {
                    val fmt = extractor.getTrackFormat(idx)
                    val mime = fmt.getString(MediaFormat.KEY_MIME) ?: ""
                    if (mime.startsWith("audio/")) {
                        audioTrackIndex = idx
                        trackFormat = fmt
                        break
                    }
                }
                if (audioTrackIndex < 0 || trackFormat == null) {
                    uiHandler.post { toast("ไม่พบแทร็กเสียงในไฟล์นี้") }
                    return@Thread
                }

                extractor.selectTrack(audioTrackIndex)
                val mime = trackFormat.getString(MediaFormat.KEY_MIME) ?: return@Thread
                val durUs = if (trackFormat.containsKey(MediaFormat.KEY_DURATION)) {
                    trackFormat.getLong(MediaFormat.KEY_DURATION)
                } else {
                    0L
                }
                musicDurationUs.set(durUs)

                var srcRate = if (trackFormat.containsKey(MediaFormat.KEY_SAMPLE_RATE)) {
                    max(8000, trackFormat.getInteger(MediaFormat.KEY_SAMPLE_RATE))
                } else {
                    44100
                }
                var srcChannels = if (trackFormat.containsKey(MediaFormat.KEY_CHANNEL_COUNT)) {
                    max(1, trackFormat.getInteger(MediaFormat.KEY_CHANNEL_COUNT))
                } else {
                    2
                }
                sourceChannelCount.set(srcChannels)
                var pcmEncoding = AudioFormat.ENCODING_PCM_16BIT

                codec = MediaCodec.createDecoderByType(mime)
                codec.configure(trackFormat, null, null, 0)
                codec.start()

                val info = MediaCodec.BufferInfo()
                var sawInputEos = false
                var leftScratch = FloatArray(8192)
                var rightScratch = FloatArray(8192)
                var outLScratch = FloatArray(16384)
                var outRScratch = FloatArray(16384)
                var resamplePhase = 0.0
                var prevSampleL = 0.0f
                var prevSampleR = 0.0f

                while (!musicStopReq.get()) {
                    val seekTarget = musicSeekReqUs.getAndSet(-1L)
                    if (seekTarget >= 0L) {
                        engine.nativeClearMusicBuffer()
                        extractor.seekTo(seekTarget, MediaExtractor.SEEK_TO_CLOSEST_SYNC)
                        codec.flush()
                        sawInputEos = false
                        resamplePhase = 0.0
                        prevSampleL = 0.0f
                        prevSampleR = 0.0f
                    }

                    if (!isMusicPlaying.get()) {
                        Thread.sleep(15L)
                        continue
                    }

                    if (engine.nativeGetMusicFreeFrames() < 4096) {
                        Thread.sleep(5L)
                        continue
                    }

                    if (!sawInputEos) {
                        val inIdx = codec.dequeueInputBuffer(5000L)
                        if (inIdx >= 0) {
                            val inBuf = codec.getInputBuffer(inIdx)
                            if (inBuf != null) {
                                val sampleSize = extractor.readSampleData(inBuf, 0)
                                if (sampleSize < 0) {
                                    codec.queueInputBuffer(inIdx, 0, 0, 0L, MediaCodec.BUFFER_FLAG_END_OF_STREAM)
                                    sawInputEos = true
                                } else {
                                    val pts = extractor.sampleTime
                                    codec.queueInputBuffer(inIdx, 0, sampleSize, pts, 0)
                                    extractor.advance()
                                }
                            }
                        }
                    }

                    val outIdx = codec.dequeueOutputBuffer(info, 5000L)
                    if (outIdx == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                        val outFmt = codec.outputFormat
                        if (outFmt.containsKey(MediaFormat.KEY_SAMPLE_RATE)) {
                            srcRate = max(8000, outFmt.getInteger(MediaFormat.KEY_SAMPLE_RATE))
                        }
                        if (outFmt.containsKey(MediaFormat.KEY_CHANNEL_COUNT)) {
                            srcChannels = max(1, outFmt.getInteger(MediaFormat.KEY_CHANNEL_COUNT))
                            sourceChannelCount.set(srcChannels)
                        }
                        if (outFmt.containsKey(MediaFormat.KEY_PCM_ENCODING)) {
                            pcmEncoding = outFmt.getInteger(MediaFormat.KEY_PCM_ENCODING)
                        }
                    } else if (outIdx >= 0) {
                        if (info.size > 0) {
                            musicPosUs.set(info.presentationTimeUs)
                            val outBuf = codec.getOutputBuffer(outIdx)
                            if (outBuf != null) {
                                outBuf.position(info.offset)
                                outBuf.limit(info.offset + info.size)
                                outBuf.order(ByteOrder.LITTLE_ENDIAN)

                                val ch = max(1, srcChannels)
                                val bytesPerSample = if (pcmEncoding == AudioFormat.ENCODING_PCM_FLOAT) 4 else 2
                                val frameCount = min(info.size, outBuf.remaining()) / (bytesPerSample * ch)
                                if (frameCount > 0) {
                                    if (leftScratch.size < frameCount) {
                                        leftScratch = FloatArray(frameCount * 2)
                                        rightScratch = FloatArray(frameCount * 2)
                                    }
                                    // Preserve true stereo L/R channels so center-channel vocal cut works
                                    if (pcmEncoding == AudioFormat.ENCODING_PCM_FLOAT) {
                                        val fb = outBuf.asFloatBuffer()
                                        for (f in 0 until frameCount) {
                                            val l = fb.get()
                                            val r = if (ch >= 2) fb.get() else l
                                            for (c in 2 until ch) fb.get()
                                            leftScratch[f] = l
                                            rightScratch[f] = r
                                        }
                                    } else {
                                        val sb = outBuf.asShortBuffer()
                                        for (f in 0 until frameCount) {
                                            val l = sb.get() / 32768.0f
                                            val r = if (ch >= 2) sb.get() / 32768.0f else l
                                            for (c in 2 until ch) sb.get()
                                            leftScratch[f] = l
                                            rightScratch[f] = r
                                        }
                                    }

                                    val dstRate = max(8000, currentSampleRate)
                                    if (srcRate == dstRate) {
                                        pushAllStereoToRing(leftScratch, rightScratch, frameCount)
                                    } else {
                                        val step = srcRate.toDouble() / dstRate.toDouble()
                                        val estOut = ((frameCount / step) + 8).toInt()
                                        if (outLScratch.size < estOut) {
                                            outLScratch = FloatArray(estOut * 2)
                                            outRScratch = FloatArray(estOut * 2)
                                        }
                                        var outCount = 0
                                        while (resamplePhase < frameCount.toDouble() && outCount < outLScratch.size) {
                                            val idx0 = resamplePhase.toInt().coerceIn(0, frameCount - 1)
                                            val frac = (resamplePhase - idx0).toFloat()
                                            val s0L = if (idx0 == 0) prevSampleL else leftScratch[idx0 - 1]
                                            val s1L = leftScratch[idx0]
                                            val s0R = if (idx0 == 0) prevSampleR else rightScratch[idx0 - 1]
                                            val s1R = rightScratch[idx0]
                                            outLScratch[outCount] = s0L + (s1L - s0L) * frac
                                            outRScratch[outCount] = s0R + (s1R - s0R) * frac
                                            ++outCount
                                            resamplePhase += step
                                        }
                                        resamplePhase -= frameCount.toDouble()
                                        if (resamplePhase < 0.0) resamplePhase = 0.0
                                        prevSampleL = leftScratch[frameCount - 1]
                                        prevSampleR = rightScratch[frameCount - 1]
                                        if (outCount > 0) {
                                            pushAllStereoToRing(outLScratch, outRScratch, outCount)
                                        }
                                    }
                                }
                            }
                        }
                        codec.releaseOutputBuffer(outIdx, false)

                        if ((info.flags and MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) {
                            isMusicPlaying.set(false)
                            if (durUs > 0L) musicPosUs.set(durUs)
                            extractor.seekTo(0L, MediaExtractor.SEEK_TO_CLOSEST_SYNC)
                            codec.flush()
                            sawInputEos = false
                            resamplePhase = 0.0
                            prevSampleL = 0.0f
                            prevSampleR = 0.0f
                            uiHandler.post {
                                if (isRunning && isMusicOnlyEngine) {
                                    stopAudioEngine()
                                } else {
                                    syncUi()
                                }
                                toast("เล่นเพลงจบแล้ว")
                            }
                        }
                    }
                }
            } catch (t: Throwable) {
                uiHandler.post { toast("เล่นไฟล์เพลงไม่สำเร็จ: ${t.message ?: "error"}") }
            } finally {
                try { codec?.stop() } catch (_: Throwable) {}
                try { codec?.release() } catch (_: Throwable) {}
                try { extractor?.release() } catch (_: Throwable) {}
            }
        }, "MiiProMusicDecoder").apply {
            isDaemon = true
            start()
        }
        musicDecoderThread = thread
    }

    private fun pushAllStereoToRing(left: FloatArray, right: FloatArray, count: Int) {
        var offset = 0
        while (offset < count && !musicStopReq.get() && isMusicPlaying.get()) {
            val remaining = count - offset
            val pushed = engine.nativePushMusicStereo(left, right, offset, remaining)
            if (pushed > 0) {
                offset += pushed
            } else {
                Thread.sleep(3L)
            }
        }
    }

    private fun toggleMute() {
        isMuted = !isMuted
        if (engine.isLoaded) {
            engine.nativeSetMute(isMuted)
        }
        syncUi()
        toast(
            if (isMuted) {
                if (muteMusic) "MUTE ตัดเสียงไมค์และเพลงแล้ว" else "MUTE ตัดเสียงไมค์แล้ว"
            } else {
                "ยกเลิก MUTE แล้ว"
            }
        )
    }

    private fun applyPreset(
        echoOn: Boolean, em: Int, dt: Int, fb: Int, rv: Int,
        lc: Int, bass: Int, mid: Int, treble: Int, lim: Boolean, label: String,
        fShift: Boolean = false, gate: Boolean = false, gateDb: Int = -40, hc: Int = 16000
    ) {
        echoEnabled = echoOn; echoMix = em; delayMs = dt; feedback = fb; reverbMix = rv
        lowCutHz = lc; bassDb = bass; midDb = mid; trebleDb = treble; limiterEnabled = lim
        freqShiftEnabled = fShift; gateEnabled = gate; gateThresholdDb = gateDb; highCutHz = hc
        pushAllParams(); savePrefs(); syncUi()
        toast("ใช้พรีเซ็ต: $label")
    }

    private fun applyMusicPreset(key: String, label: String, bands: IntArray) {
        musicPreset = key
        musicEqEnabled = true
        for (b in 0 until min(5, bands.size)) {
            musicBandDb[b] = bands[b].coerceIn(-12, 12)
        }
        if (key == "karaoke") {
            vocalCutEnabled = true
            vocalCutStrength = 100
            vocalBassKeepHz = 160
        } else if (key == "flat") {
            vocalCutEnabled = false
        }
        pushMusicParams()
        pushVocalCutParams()
        savePrefs()
        syncUi()
        toast(
            if (key == "karaoke") "เปิดตัดเสียงร้อง L-R + คาราโอเกะแล้ว"
            else "ใช้ EQ เพลง: $label"
        )
    }

    private fun pushEchoParams() {
        if (!engine.isLoaded) return
        engine.nativeSetEchoParams(echoEnabled, echoMix / 100f, delayMs.toFloat(), feedback / 100f, reverbMix / 100f)
    }

    private fun pushEqParams() {
        if (!engine.isLoaded) return
        engine.nativeSetEqParams(micGain / 100f, lowCutHz.toFloat(), bassDb.toFloat(), midDb.toFloat(), trebleDb.toFloat(), limiterEnabled)
    }

    private fun pushAntiFeedbackParams() {
        if (!engine.isLoaded) return
        engine.nativeSetAntiFeedbackParams(freqShiftEnabled, gateEnabled, gateThresholdDb.toFloat(), highCutHz.toFloat())
    }

    private fun pushMusicParams() {
        if (!engine.isLoaded) return
        engine.nativeSetMusicParams(
            musicVolume / 100f,
            muteMusic,
            musicEqEnabled,
            musicBandDb[0].toFloat(),
            musicBandDb[1].toFloat(),
            musicBandDb[2].toFloat(),
            musicBandDb[3].toFloat(),
            musicBandDb[4].toFloat()
        )
    }

    private fun pushVocalCutParams() {
        if (!engine.isLoaded) return
        engine.nativeSetVocalCutParams(
            vocalCutEnabled,
            vocalCutStrength / 100f,
            vocalBassKeepHz.toFloat(),
            vocalMonoSafe
        )
    }

    private fun pushAllParams() {
        if (!engine.isLoaded) return
        engine.nativeSetMute(isMuted)
        engine.nativeSetMonitorOut(monitorOut)
        engine.nativeSetDemoMode(isDemo)
        pushEchoParams()
        pushEqParams()
        pushAntiFeedbackParams()
        pushMusicParams()
        pushVocalCutParams()
    }

    private fun pollTelemetry() {
        if (!engine.isLoaded) return
        val t = try {
            engine.nativeGetTelemetry()
        } catch (_: Throwable) {
            return
        }
        if (t.size < 12) return

        val running = t[0] > 0.5
        val isAAudio = t[1] > 0.5
        val isExcl = t[2] > 0.5
        val sr = t[3].toInt()
        if (sr > 0) currentSampleRate = sr
        val burst = t[4].toInt()
        val latMs = t[5]
        val inRms = t[6].toFloat()
        val outRms = t[7].toFloat()
        val clipped = t[8] > 0.5
        val needsRestart = t[9] > 0.5
        val musicMid = t[10].toFloat()
        val musicSide = t[11].toFloat()

        if (needsRestart && isRunning) {
            val now = System.currentTimeMillis()
            if (now - lastAutoRestartMs > 1000L) {
                lastAutoRestartMs = now
                engine.nativeClearRestartFlag()
                toast("พบการเปลี่ยนสายหูฟัง/AUX — กำลังเชื่อมต่อเสียงใหม่...")
                startAudioEngine(demo = isDemo, musicOnly = isMusicOnlyEngine)
                return
            }
        }

        if (running) {
            val api = if (isAAudio) "AAudio" else "OpenSL ES"
            val mode = if (isExcl) "Exclusive" else "Shared"
            telemetryText.text = String.format(
                Locale.US,
                "API: %s | Mode: %s | SR: %d Hz | Burst: %d | Est. Lat: %.1f ms",
                api, mode, sr, burst, latMs
            )
            levelMeterView.updateLevels(inRms, if (isMuted && muteMusic) 0f else outRms)
            inputDbText.text = "IN: ${formatRmsDb(inRms)}"
            outputDbText.text = "OUT: ${if (isMuted && muteMusic) "-∞ dB" else formatRmsDb(outRms)}"
            if (clipped && !(isMuted && muteMusic)) {
                lastClipShownMs = System.currentTimeMillis()
                clipBadge.visibility = View.VISIBLE
            } else if (System.currentTimeMillis() - lastClipShownMs > 600L) {
                clipBadge.visibility = View.GONE
            }
        } else {
            telemetryText.text = "API: -- | Mode: -- | SR: -- | Burst: -- | Est. Lat: -- ms"
        }

        if (selectedMusicUri != null && !isUserSeekingMusic) {
            val dur = musicDurationUs.get()
            val pos = musicPosUs.get()
            musicTimeText.text = "${formatUs(pos)} / ${formatUs(dur)}"
            if (dur > 0L) {
                musicSeekBar.progress = ((pos * 1000L) / dur).toInt().coerceIn(0, 1000)
            }
        }

        // Update live Stereo / Mono compatibility badge for Center Vocal Removal
        val srcCh = sourceChannelCount.get()
        if (isMusicPlaying.get() && running && musicMid > 0.005f) {
            smoothedMidRms = smoothedMidRms * 0.85f + musicMid * 0.15f
            smoothedSideRms = smoothedSideRms * 0.85f + musicSide * 0.15f
            val ratio = if (smoothedMidRms > 0.005f) smoothedSideRms / smoothedMidRms else 0f
            when {
                srcCh == 1 || ratio < 0.08f -> {
                    musicStereoBadge.text = "⚠️ ไฟล์เพลงเป็น Mono / เสียงซ้าย-ขวาเท่ากัน — ตัดเสียงร้อง L-R ไม่ได้ผลครับ"
                    musicStereoBadge.setTextColor(colAmber)
                }
                ratio < 0.22f -> {
                    musicStereoBadge.text = "Stereo แคบ (ตัดเสียงร้องได้บางส่วน) • CH: $srcCh"
                    musicStereoBadge.setTextColor(colGoldLight)
                }
                else -> {
                    musicStereoBadge.text = "Stereo แท้ ✓ พร้อมตัดเสียงร้อง L-R • CH: $srcCh"
                    musicStereoBadge.setTextColor(colGreen)
                }
            }
        } else if (srcCh == 1) {
            musicStereoBadge.text = "⚠️ ไฟล์นี้มี 1 แชนแนล (Mono) — ไม่รองรับตัดเสียงร้อง L-R"
            musicStereoBadge.setTextColor(colAmber)
        } else if (selectedMusicUri != null) {
            musicStereoBadge.text = "โหลดไฟล์แล้ว (กดเล่นเพลงเพื่อเช็กสัญญาณ Stereo/Mono)"
            musicStereoBadge.setTextColor(colMuted)
        } else {
            musicStereoBadge.text = "สถานะไฟล์เพลง: รอเลือกไฟล์ Stereo"
            musicStereoBadge.setTextColor(colMuted)
        }
    }

    private fun syncUi() {
        isSyncingUi = true

        if (isRunning && !isMusicOnlyEngine) {
            startBtn.text = if (isDemo) "หยุดทดสอบ (Stop)" else "ปิดไมค์ (Stop)"
            startBtn.background = roundBg(colGold, colGold, 12)
            startBtn.setTextColor(colBg)
            statusPill.text = when {
                isMuted -> "MUTE อยู่"
                isDemo -> "DEMO"
                else -> "LIVE"
            }
            statusPill.setTextColor(when {
                isMuted -> colRed
                isDemo -> colPurpleLight
                else -> colGreen
            })
        } else {
            startBtn.text = "เปิดไมค์สด (Start)"
            startBtn.background = roundBg(colGreen, colGreen, 12)
            startBtn.setTextColor(Color.parseColor("#0B1A11"))
            statusPill.text = when {
                isMuted -> "MUTE (ปิดไมค์)"
                isMusicOnlyEngine -> "MUSIC ONLY"
                else -> "พร้อมใช้งาน"
            }
            statusPill.setTextColor(when {
                isMuted -> colRed
                isMusicOnlyEngine -> colGreen
                else -> colMuted
            })
        }

        if (isMuted) {
            muteBtn.text = "ยกเลิก MUTE"
            muteBtn.background = roundBg(colRed, colRed, 12)
            muteBtn.setTextColor(Color.WHITE)
        } else {
            muteBtn.text = if (muteMusic) "MUTE ไมค์+เพลง" else "MUTE ไมค์"
            muteBtn.background = roundBg(Color.parseColor("#2A1D1F"), colRed, 12)
            muteBtn.setTextColor(colRed)
        }

        demoBtn.text = if (isRunning && isDemo) "หยุดเสียงจำลอง (Stop Demo)" else "ทดสอบเสียงจำลอง (Demo C4 → E4)"
        monitorSwitch.isChecked = monitorOut
        hwAecSwitch.isChecked = hwAecEnabled

        freqShiftSwitch.isChecked = freqShiftEnabled
        gateSwitch.isChecked = gateEnabled
        gateSeek.progress = (gateThresholdDb + 60).coerceIn(0, 45)
        gateVal.text = "$gateThresholdDb dB"
        highCutSeek.progress = ((highCutHz - 3000) / 250).coerceIn(0, 52)
        highCutVal.text = if (highCutHz >= 15900) "ปิด (16 kHz)" else String.format(Locale.US, "%.2f kHz", highCutHz / 1000f)

        echoSwitch.isChecked = echoEnabled
        echoMixSeek.progress = echoMix.coerceIn(0, 100)
        echoMixVal.text = "$echoMix%"
        delaySeek.progress = ((delayMs - 60) / 5).coerceIn(0, 108)
        delayVal.text = "$delayMs ms"
        fbSeek.progress = feedback.coerceIn(0, 70)
        fbVal.text = "$feedback%"
        revSeek.progress = reverbMix.coerceIn(0, 60)
        revVal.text = "$reverbMix%"

        gainSeek.progress = micGain.coerceIn(0, 250)
        gainVal.text = "$micGain%"
        lowCutSeek.progress = ((lowCutHz - 20) / 5).coerceIn(0, 46)
        lowCutVal.text = if (lowCutHz <= 20) "ปิด (20 Hz)" else "$lowCutHz Hz"
        bassSeek.progress = (bassDb + 12).coerceIn(0, 24)
        bassVal.text = fmtDb(bassDb)
        midSeek.progress = (midDb + 12).coerceIn(0, 24)
        midVal.text = fmtDb(midDb)
        trebleSeek.progress = (trebleDb + 12).coerceIn(0, 24)
        trebleVal.text = fmtDb(trebleDb)
        limiterSwitch.isChecked = limiterEnabled

        val hasSong = selectedMusicUri != null
        musicTrackTitle.text = selectedMusicName
        musicPlayBtn.isEnabled = hasSong
        musicSeekBar.isEnabled = hasSong
        if (isMusicPlaying.get()) {
            musicPlayBtn.text = "⏸ หยุดชั่วคราว"
            musicPlayBtn.background = roundBg(colGold, colGold, 8)
            musicPlayBtn.setTextColor(colBg)
        } else {
            musicPlayBtn.text = "▶ เล่นเพลง"
            musicPlayBtn.background = roundBg(Color.parseColor("#222630"), colGreen, 8)
            musicPlayBtn.setTextColor(colText)
        }
        musicVolSeek.progress = musicVolume.coerceIn(0, 150)
        musicVolVal.text = "$musicVolume%"
        muteMusicSwitch.isChecked = muteMusic

        vocalCutSwitch.isChecked = vocalCutEnabled
        vocalStrengthSeek.progress = vocalCutStrength.coerceIn(0, 100)
        vocalStrengthVal.text = "$vocalCutStrength%"
        vocalBassSeek.progress = ((vocalBassKeepHz - 60) / 10).coerceIn(0, 26)
        vocalBassVal.text = "$vocalBassKeepHz Hz"
        vocalMonoSafeSwitch.isChecked = vocalMonoSafe

        musicEqSwitch.isChecked = musicEqEnabled

        val presetNames = mapOf(
            "flat" to "พรีเซ็ต: ปกติ (Flat)",
            "bass" to "พรีเซ็ต: เบสแน่น",
            "karaoke" to "พรีเซ็ต: คาราโอเกะ L-R",
            "clear" to "พรีเซ็ต: โปร่งใส",
            "pop" to "พรีเซ็ต: ป๊อป / สด",
            "antiboom" to "พรีเซ็ต: กันลำโพงบวม",
            "manual" to "โหมด: แมนนวล (Manual)"
        )
        musicPresetModeBadge.text = if (!musicEqEnabled) "EQ เพลง: ปิดอยู่" else (presetNames[musicPreset] ?: "โหมด: แมนนวล")
        musicPresetBtns.forEach { (key, btn) ->
            val active = musicEqEnabled && (key == musicPreset)
            btn.background = roundBg(
                if (active) Color.parseColor("#162B22") else colInner,
                if (active) colGreen else colBorder,
                10
            )
            btn.setTextColor(if (active) colGreen else colText)
        }
        for (b in 0 until 5) {
            musicBandSeeks[b]?.progress = (musicBandDb[b] + 12).coerceIn(0, 24)
            musicBandVals[b]?.text = fmtDb(musicBandDb[b])
        }

        isSyncingUi = false
    }

    // -------------------------------------------------------------------------
    // Preferences Persistence
    // -------------------------------------------------------------------------
    private fun savePrefs() {
        getSharedPreferences("mii_pro_dsp_prefs", Context.MODE_PRIVATE).edit().apply {
            putBoolean("monitorOut", monitorOut)
            putBoolean("hwAecEnabled", hwAecEnabled)
            putBoolean("echoEnabled", echoEnabled)
            putInt("echoMix", echoMix)
            putInt("delayMs", delayMs)
            putInt("feedback", feedback)
            putInt("reverbMix", reverbMix)
            putInt("micGain", micGain)
            putInt("lowCutHz", lowCutHz)
            putInt("bassDb", bassDb)
            putInt("midDb", midDb)
            putInt("trebleDb", trebleDb)
            putBoolean("limiterEnabled", limiterEnabled)
            putBoolean("freqShiftEnabled", freqShiftEnabled)
            putBoolean("gateEnabled", gateEnabled)
            putInt("gateThresholdDb", gateThresholdDb)
            putInt("highCutHz", highCutHz)
            putInt("musicVolume", musicVolume)
            putBoolean("muteMusic", muteMusic)
            putBoolean("musicEqEnabled", musicEqEnabled)
            putString("musicPreset", musicPreset)
            putBoolean("vocalCutEnabled", vocalCutEnabled)
            putInt("vocalCutStrength", vocalCutStrength)
            putInt("vocalBassKeepHz", vocalBassKeepHz)
            putBoolean("vocalMonoSafe", vocalMonoSafe)
            for (b in 0 until 5) {
                putInt("musicBand_$b", musicBandDb[b])
            }
            apply()
        }
    }

    private fun loadPrefs() {
        val p = getSharedPreferences("mii_pro_dsp_prefs", Context.MODE_PRIVATE)
        monitorOut = p.getBoolean("monitorOut", true)
        hwAecEnabled = p.getBoolean("hwAecEnabled", false)
        echoEnabled = p.getBoolean("echoEnabled", false)
        echoMix = p.getInt("echoMix", 0).coerceIn(0, 100)
        delayMs = p.getInt("delayMs", 220).coerceIn(60, 600)
        feedback = p.getInt("feedback", 28).coerceIn(0, 70)
        reverbMix = p.getInt("reverbMix", 0).coerceIn(0, 60)
        micGain = p.getInt("micGain", 100).coerceIn(0, 250)
        lowCutHz = p.getInt("lowCutHz", 100).coerceIn(20, 250)
        bassDb = p.getInt("bassDb", -2).coerceIn(-12, 12)
        midDb = p.getInt("midDb", 3).coerceIn(-12, 12)
        trebleDb = p.getInt("trebleDb", 2).coerceIn(-12, 12)
        limiterEnabled = p.getBoolean("limiterEnabled", true)
        freqShiftEnabled = p.getBoolean("freqShiftEnabled", false)
        gateEnabled = p.getBoolean("gateEnabled", false)
        gateThresholdDb = p.getInt("gateThresholdDb", -40).coerceIn(-60, -15)
        highCutHz = p.getInt("highCutHz", 16000).coerceIn(3000, 16000)
        musicVolume = p.getInt("musicVolume", 80).coerceIn(0, 150)
        muteMusic = p.getBoolean("muteMusic", false)
        musicEqEnabled = p.getBoolean("musicEqEnabled", true)
        musicPreset = p.getString("musicPreset", "flat") ?: "flat"
        vocalCutEnabled = p.getBoolean("vocalCutEnabled", false)
        vocalCutStrength = p.getInt("vocalCutStrength", 100).coerceIn(0, 100)
        vocalBassKeepHz = p.getInt("vocalBassKeepHz", 160).coerceIn(60, 320)
        vocalMonoSafe = p.getBoolean("vocalMonoSafe", true)
        for (b in 0 until 5) {
            musicBandDb[b] = p.getInt("musicBand_$b", 0).coerceIn(-12, 12)
        }
    }
}
""",
}


def main() -> None:
    count = 0
    for rel_path, content in FILES.items():
        write_text_file(rel_path, content)
        count += 1
    write_launcher_icon_png("app/src/main/res/drawable/ic_launcher.png", size=96)
    count += 1
    print(f"Generated {count} project files for MiiProMicDSP successfully.")


if __name__ == "__main__":
    main()
