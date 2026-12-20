#!/usr/bin/env python3
"""
Mii Pro Mic DSP — Native Android Project Generator (Kotlin + C++ Oboe / AAudio)

Generates a complete, self-contained Android Gradle project directly in the
current working directory, including:
  - Low-latency full-duplex Oboe (AAudio) engine in C++17
  - Anti-Feedback DSP:
      * Hilbert IIR SSB Frequency Shifter (+5 Hz, 4-stage double precision)
      * Hysteresis Noise Gate (-60 to -15 dB, cuts buildup during pauses)
      * High-Cut Low-Pass Filter (3 to 16 kHz, tames shrill feedback rings)
      * Preset: "กันหอนระยะใกล้ 1 ม. (แนะนำสายสั้น)"
  - Instant-cut Emergency MUTE & Echo/Reverb tail flush
  - 3-Band EQ (Bass/Mid/Treble), Low-Cut, Soft Limiter, Echo, Schroeder Reverb
  - Vocal-range Demo Mode (C4 -> E4) & Real-time Hardware Telemetry
  - Clean Studio Dark-Gold UI built programmatically in Kotlin (AppCompat)
"""

from pathlib import Path
import sys


# Dictionary mapping relative output file paths to complete file contents
PROJECT_FILES = {
    # -------------------------------------------------------------------------
    # 1. Gradle Root Configuration
    # -------------------------------------------------------------------------
    "settings.gradle.kts": r"""pluginManagement {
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

    "build.gradle.kts": r"""plugins {
    id("com.android.application") version "8.7.3" apply false
    id("org.jetbrains.kotlin.android") version "2.0.21" apply false
}
""",

    "gradle.properties": r"""org.gradle.jvmargs=-Xmx2048m -Dfile.encoding=UTF-8
android.useAndroidX=true
kotlin.code.style=official
android.nonTransitiveRClass=true
""",

    # -------------------------------------------------------------------------
    # 2. App Module Gradle Build Script (Prefab Oboe 1.9.3 + CMake C++17)
    # -------------------------------------------------------------------------
    "app/build.gradle.kts": r"""plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.miipro.micdsp"
    compileSdk = 35

    defaultConfig {
        applicationId = "com.miipro.micdsp"
        minSdk = 26
        targetSdk = 34
        versionCode = 2
        versionName = "2.0.0"

        ndk {
            // Focus on real Android phone ABIs to keep APK fast and compact
            abiFilters += listOf("arm64-v8a", "armeabi-v7a")
        }

        externalNativeBuild {
            cmake {
                // Oboe Prefab AAR requires shared C++ standard library
                arguments("-DANDROID_STL=c++_shared")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
        debug {
            isDebuggable = true
        }
    }

    buildFeatures {
        prefab = true
    }

    externalNativeBuild {
        cmake {
            path = file("src/main/cpp/CMakeLists.txt")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    packaging {
        jniLibs {
            pickFirsts += setOf("**/libc++_shared.so")
        }
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("com.google.oboe:oboe:1.9.3")
}
""",

    # -------------------------------------------------------------------------
    # 3. Android Manifest & Resources
    # -------------------------------------------------------------------------
    "app/src/main/AndroidManifest.xml": r"""<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.RECORD_AUDIO" />
    <uses-permission android:name="android.permission.MODIFY_AUDIO_SETTINGS" />

    <uses-feature
        android:name="android.hardware.microphone"
        android:required="false" />

    <application
        android:allowBackup="true"
        android:icon="@drawable/ic_mic_app"
        android:label="@string/app_name"
        android:supportsRtl="true"
        android:theme="@style/Theme.MiiProMicDSP">

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:screenOrientation="portrait"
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

    "app/src/main/res/values/strings.xml": r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">Mii Pro Mic DSP</string>
</resources>
""",

    "app/src/main/res/values/colors.xml": r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="studio_bg">#111216</color>
    <color name="studio_card">#181A20</color>
    <color name="studio_gold">#D4AF63</color>
</resources>
""",

    "app/src/main/res/values/themes.xml": r"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <style name="Theme.MiiProMicDSP" parent="Theme.AppCompat.NoActionBar">
        <item name="android:windowBackground">@color/studio_bg</item>
        <item name="android:statusBarColor">@color/studio_bg</item>
        <item name="android:navigationBarColor">@color/studio_bg</item>
        <item name="colorAccent">@color/studio_gold</item>
    </style>
</resources>
""",

    "app/src/main/res/drawable/ic_mic_app.xml": r"""<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <!-- Dark studio circular badge background -->
    <path
        android:fillColor="#181A20"
        android:pathData="M54,4a50,50 0 1,0 0,100a50,50 0 1,0 0,-100z" />
    <!-- Gold rim ring -->
    <path
        android:fillColor="#00000000"
        android:strokeColor="#D4AF63"
        android:strokeWidth="4"
        android:pathData="M54,10a44,44 0 1,0 0,88a44,44 0 1,0 0,-88z" />
    <!-- Microphone capsule -->
    <path
        android:fillColor="#D4AF63"
        android:pathData="M54,24c-6.08,0 -11,4.92 -11,11v19c0,6.08 4.92,11 11,11s11,-4.92 11,-11V35c0,-6.08 -4.92,-11 -11,-11z" />
    <!-- Microphone cradle & stand -->
    <path
        android:fillColor="#00000000"
        android:strokeColor="#E7C986"
        android:strokeWidth="5"
        android:strokeLineCap="round"
        android:pathData="M34,53c0,11.05 8.95,20 20,20s20,-8.95 20,-20M54,73v11M42,84h24" />
</vector>
""",

    # -------------------------------------------------------------------------
    # 4. C++ Native Build & Oboe Real-Time DSP Engine
    # -------------------------------------------------------------------------
    "app/src/main/cpp/CMakeLists.txt": r"""cmake_minimum_required(VERSION 3.22.1)
project("miipromicdsp" LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(oboe REQUIRED CONFIG)

add_library(miipromicdsp SHARED
    OboeDspEngine.cpp
    native-lib.cpp
)

target_compile_options(miipromicdsp PRIVATE
    -O3
    -Wall
    -Wextra
    -Wno-unused-parameter
)

target_link_libraries(miipromicdsp
    oboe::oboe
    log
)
""",

    "app/src/main/cpp/OboeDspEngine.h": r"""#pragma once

#include <oboe/Oboe.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <memory>
#include <mutex>
#include <vector>

/**
 * Snapshot of audio hardware and DSP diagnostics polled from Kotlin UI.
 */
struct DspTelemetry {
    bool running = false;
    bool isAAudio = false;
    bool isExclusive = false;
    int32_t sampleRate = 48000;
    int32_t framesPerBurst = 0;
    double estLatencyMs = 0.0;
    int32_t xRunCount = 0;
    float inputRms = 0.0f;
    float outputRms = 0.0f;
    bool clipped = false;
    bool gateOpen = true;
    bool needsRestart = false;
};

/**
 * Lock-free real-time full-duplex audio DSP engine built on Google Oboe.
 * Processing chain:
 *   Input/Demo -> Mic Gain -> Low-Cut -> Noise Gate -> 3-Band EQ -> High-Cut
 *              -> Parallel (Dry + Feedback Echo + Schroeder Reverb)
 *              -> Mute Gate -> +5 Hz Hilbert Frequency Shifter -> Soft Limiter
 */
class OboeDspEngine final : public oboe::AudioStreamDataCallback,
                            public oboe::AudioStreamErrorCallback {
public:
    OboeDspEngine() = default;
    ~OboeDspEngine() override;

    // Non-copyable hardware engine
    OboeDspEngine(const OboeDspEngine &) = delete;
    OboeDspEngine &operator=(const OboeDspEngine &) = delete;

    bool start(bool demoMode, bool hwAec);
    void stop();
    void clearRestartFlag();

    void setMute(bool muted);
    void setMonitorOut(bool enabled);
    void setDemoMode(bool enabled);
    void setEchoParams(bool enabled, float echoMix, float delayMs, float feedback, float reverbMix);
    void setEqParams(float micGain, float lowCutHz, float bassDb, float midDb, float trebleDb, bool limiterEnabled);
    void setAntiFeedbackParams(bool freqShiftEnabled, bool gateEnabled, float gateThresholdDb, float highCutHz);

    DspTelemetry getTelemetry() const;

    // oboe::AudioStreamDataCallback
    oboe::DataCallbackResult onAudioReady(
        oboe::AudioStream *stream,
        void *audioData,
        int32_t numFrames
    ) override;

    // oboe::AudioStreamErrorCallback
    void onErrorAfterClose(oboe::AudioStream *stream, oboe::Result error) override;

private:
    // Standard Direct Form II Transposed biquad filter with denormal clamping
    struct Biquad {
        float b0 = 1.0f, b1 = 0.0f, b2 = 0.0f;
        float a1 = 0.0f, a2 = 0.0f;
        float z1 = 0.0f, z2 = 0.0f;

        inline float process(float x) {
            float y = b0 * x + z1;
            z1 = b1 * x - a1 * y + z2;
            z2 = b2 * x - a2 * y;
            if (z1 > -1e-12f && z1 < 1e-12f) z1 = 0.0f;
            if (z2 > -1e-12f && z2 < 1e-12f) z2 = 0.0f;
            return y;
        }

        inline void reset() {
            z1 = 0.0f;
            z2 = 0.0f;
        }
    };

    // Low-pass damped Schroeder comb filter
    struct CombFilter {
        std::vector<float> buf;
        size_t idx = 0;
        float lpState = 0.0f;
        float feedback = 0.78f;
        float damp = 0.25f;

        void init(size_t size, float fb, float d) {
            buf.assign(std::max<size_t>(1, size), 0.0f);
            idx = 0;
            lpState = 0.0f;
            feedback = fb;
            damp = d;
        }

        void clear() {
            std::fill(buf.begin(), buf.end(), 0.0f);
            idx = 0;
            lpState = 0.0f;
        }

        inline float process(float x) {
            if (buf.empty()) return 0.0f;
            float delayed = buf[idx];
            lpState = delayed * (1.0f - damp) + lpState * damp;
            if (lpState > -1e-12f && lpState < 1e-12f) lpState = 0.0f;
            buf[idx] = x + lpState * feedback;
            idx = (idx + 1) % buf.size();
            return delayed;
        }
    };

    // Schroeder all-pass diffuser
    struct AllPassFilter {
        std::vector<float> buf;
        size_t idx = 0;
        float feedback = 0.5f;

        void init(size_t size, float fb = 0.5f) {
            buf.assign(std::max<size_t>(1, size), 0.0f);
            idx = 0;
            feedback = fb;
        }

        void clear() {
            std::fill(buf.begin(), buf.end(), 0.0f);
            idx = 0;
        }

        inline float process(float x) {
            if (buf.empty()) return x;
            float delayed = buf[idx];
            float y = -x + delayed;
            buf[idx] = x + delayed * feedback;
            if (buf[idx] > -1e-12f && buf[idx] < 1e-12f) buf[idx] = 0.0f;
            idx = (idx + 1) % buf.size();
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

        inline void reset() {
            x1 = x2 = y1 = y2 = 0.0;
        }
    };

    void stopUnlocked();
    void prepareDsp(int32_t sampleRate, int32_t maxInputSamples);
    void clearFxBuffers();
    void resetHilbert();
    void updateBiquadsIfNeeded();
    void computeHighPass(Biquad &f, float freq, float q);
    void computeLowShelf(Biquad &f, float freq, float gainDb);
    void computePeaking(Biquad &f, float freq, float q, float gainDb);
    void computeHighShelf(Biquad &f, float freq, float gainDb);
    void computeLowPass(Biquad &f, float freq, float q);
    float nextDemoSample();

    mutable std::mutex mStreamLock;
    std::shared_ptr<oboe::AudioStream> mOutStream;
    std::shared_ptr<oboe::AudioStream> mInStream;
    int32_t mOutChannels = 1;
    int32_t mInChannels = 1;
    bool mDrainInputOnStart = false;

    // Pre-allocated audio input scratch buffer (no allocations in callback)
    std::vector<float> mInputBuffer;

    // Control state atomics
    std::atomic<bool> mRunning{false};
    std::atomic<bool> mMuted{false};
    std::atomic<bool> mMonitorOut{true};
    std::atomic<bool> mDemoMode{false};
    std::atomic<bool> mNeedsRestart{false};

    // Echo & Reverb parameters
    std::atomic<bool> mEchoEnabled{false};
    std::atomic<float> mEchoMix{0.0f};
    std::atomic<float> mDelayMs{220.0f};
    std::atomic<float> mFeedback{0.28f};
    std::atomic<float> mReverbMix{0.0f};

    // EQ & Gain parameters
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

    // Telemetry atomics (safe lock-free updates from audio thread)
    std::atomic<bool> mIsAAudio{false};
    std::atomic<bool> mIsExclusive{false};
    std::atomic<int32_t> mSampleRate{48000};
    std::atomic<int32_t> mFramesPerBurst{0};
    std::atomic<double> mEstLatencyMs{0.0};
    std::atomic<int32_t> mXRunCount{0};
    std::atomic<float> mInputRms{0.0f};
    std::atomic<float> mOutputRms{0.0f};
    mutable std::atomic<bool> mClipFlag{false};
    std::atomic<bool> mGateOpenTelemetry{true};

    // Smoothing & state tracking (audio thread only)
    float mSmoothedGain = 1.0f;
    float mSmoothedMute = 1.0f;
    float mSmoothedMonitor = 1.0f;
    bool mWasFxActive = false;
    bool mWasMuted = false;
    bool mWasFreqShiftActive = false;
    int32_t mDrainCallbacks = 0;

    // Delay & Schroeder Reverb buffers
    std::vector<float> mDelayBuf;
    size_t mDelayWriteIdx = 0;
    CombFilter mCombs[4];
    AllPassFilter mAllPass[2];

    // Biquad EQ filters & parameter cache
    Biquad mHighPass, mLowShelf, mMidPeak, mHighShelf, mLowPass;
    float mCachedLowCut = -1.0f;
    float mCachedBass = -999.0f;
    float mCachedMid = -999.0f;
    float mCachedTreble = -999.0f;
    float mCachedHighCut = -1.0f;

    // Noise gate envelope state
    float mGateEnv = 0.0f;
    float mGateGain = 1.0f;
    bool mGateOpen = true;

    // Hilbert SSB frequency shifter (+5 Hz anti-howling)
    HilbertAllPass mHilbertI[4];
    HilbertAllPass mHilbertQ[4];
    double mHilbertIDelay = 0.0;
    double mShiftPhase = 0.0;

    // Demo vocal-range test signal state (C4 -> E4 every 1.5s)
    int32_t mDemoCounter = 0;
    double mDemoPhase = 0.0;
};
""",

    "app/src/main/cpp/OboeDspEngine.cpp": r"""#include "OboeDspEngine.h"

#include <android/log.h>

#define LOG_TAG "MiiProOboe"
#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, LOG_TAG, __VA_ARGS__)
#define LOGW(...) __android_log_print(ANDROID_LOG_WARN, LOG_TAG, __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, LOG_TAG, __VA_ARGS__)

static constexpr float kPi = 3.14159265358979323846f;
// Olli Niemitalo 90-degree phase-differencing IIR all-pass coefficients (a^2)
static constexpr double kHilbertCi[4] = {
    0.47940086558884, 0.87621849353931, 0.97659758950819, 0.99749925593555
};
static constexpr double kHilbertCq[4] = {
    0.16175849836770, 0.73302893234149, 0.94534970032911, 0.99059915668453
};

OboeDspEngine::~OboeDspEngine() {
    stop();
}

bool OboeDspEngine::start(bool demoMode, bool hwAec) {
    std::lock_guard<std::mutex> lock(mStreamLock);
    stopUnlocked();

    mDemoMode.store(demoMode, std::memory_order_release);
    mNeedsRestart.store(false, std::memory_order_release);

    // 1. Open low-latency output stream first (Media usage prevents earpiece routing)
    oboe::AudioStreamBuilder outBuilder;
    outBuilder.setDirection(oboe::Direction::Output)
              ->setPerformanceMode(oboe::PerformanceMode::LowLatency)
              ->setSharingMode(oboe::SharingMode::Exclusive)
              ->setFormat(oboe::AudioFormat::Float)
              ->setChannelCount(oboe::ChannelCount::Mono)
              ->setUsage(oboe::Usage::Media)
              ->setContentType(oboe::ContentType::Speech)
              ->setDataCallback(this)
              ->setErrorCallback(this);

    oboe::Result res = outBuilder.openStream(mOutStream);
    if (res != oboe::Result::OK || !mOutStream) {
        LOGE("Failed to open output stream: %s", oboe::convertToText(res));
        mOutStream.reset();
        return false;
    }

    const int32_t sampleRate = mOutStream->getSampleRate();
    const int32_t burstFrames = std::max<int32_t>(1, mOutStream->getFramesPerBurst());
    const int32_t outCap = std::max<int32_t>(burstFrames * 2, mOutStream->getBufferCapacityInFrames());
    mOutChannels = std::max<int32_t>(1, mOutStream->getChannelCount());

    // Keep output buffer tight (2 bursts) for minimal latency without harsh glitches
    mOutStream->setBufferSizeInFrames(std::min<int32_t>(burstFrames * 2, outCap));

    // 2. Open low-latency microphone input stream (unless Demo-only)
    mInChannels = 1;
    if (!demoMode) {
        oboe::AudioStreamBuilder inBuilder;
        inBuilder.setDirection(oboe::Direction::Input)
                 ->setPerformanceMode(oboe::PerformanceMode::LowLatency)
                 ->setSharingMode(oboe::SharingMode::Exclusive)
                 ->setFormat(oboe::AudioFormat::Float)
                 ->setChannelCount(oboe::ChannelCount::Mono)
                 ->setSampleRate(sampleRate)
                 ->setInputPreset(hwAec ? oboe::InputPreset::VoiceCommunication
                                        : oboe::InputPreset::VoiceRecognition);

        oboe::Result inRes = inBuilder.openStream(mInStream);
        if (inRes != oboe::Result::OK || !mInStream) {
            // Fallback with default sharing mode & generic preset for older chipsets
            oboe::AudioStreamBuilder fallbackIn;
            fallbackIn.setDirection(oboe::Direction::Input)
                      ->setPerformanceMode(oboe::PerformanceMode::LowLatency)
                      ->setSharingMode(oboe::SharingMode::Shared)
                      ->setFormat(oboe::AudioFormat::Float)
                      ->setChannelCount(oboe::ChannelCount::Mono)
                      ->setSampleRate(sampleRate)
                      ->setInputPreset(oboe::InputPreset::Generic);
            inRes = fallbackIn.openStream(mInStream);
        }

        if (inRes != oboe::Result::OK || !mInStream) {
            LOGE("Failed to open input stream: %s", oboe::convertToText(inRes));
            mOutStream->close();
            mOutStream.reset();
            mInStream.reset();
            return false;
        }

        mInChannels = std::max<int32_t>(1, mInStream->getChannelCount());
    }

    // Pre-allocate DSP buffers before starting real-time threads
    const int32_t maxInputSamples = std::max<int32_t>(4096, outCap) * std::max<int32_t>(mInChannels, 2);
    prepareDsp(sampleRate, maxInputSamples);

    // Record hardware telemetry metadata
    mSampleRate.store(sampleRate, std::memory_order_release);
    mFramesPerBurst.store(burstFrames, std::memory_order_release);
    mIsAAudio.store(mOutStream->getAudioApi() == oboe::AudioApi::AAudio, std::memory_order_release);
    mIsExclusive.store(mOutStream->getSharingMode() == oboe::SharingMode::Exclusive, std::memory_order_release);
    mXRunCount.store(0, std::memory_order_release);
    mInputRms.store(0.0f, std::memory_order_release);
    mOutputRms.store(0.0f, std::memory_order_release);
    mClipFlag.store(false, std::memory_order_release);

    double estMs = (static_cast<double>(burstFrames * 2) / static_cast<double>(sampleRate)) * 1000.0;
    auto latRes = mOutStream->calculateLatencyMillis();
    if (latRes && latRes.value() > 0.0) {
        estMs = latRes.value();
    }
    mEstLatencyMs.store(estMs, std::memory_order_release);

    mDrainInputOnStart = (mInStream != nullptr);
    mDrainCallbacks = 4;
    mRunning.store(true, std::memory_order_release);

    if (mInStream) {
        res = mInStream->requestStart();
        if (res != oboe::Result::OK) {
            LOGW("Input requestStart warning: %s", oboe::convertToText(res));
        }
    }

    res = mOutStream->requestStart();
    if (res != oboe::Result::OK) {
        LOGE("Output requestStart failed: %s", oboe::convertToText(res));
        stopUnlocked();
        return false;
    }

    LOGI("Engine started: %s, %s, sr=%d, burst=%d, inCh=%d, outCh=%d, demo=%d, aec=%d",
         mIsAAudio.load() ? "AAudio" : "OpenSLES",
         mIsExclusive.load() ? "Exclusive" : "Shared",
         sampleRate, burstFrames, mInChannels, mOutChannels, demoMode ? 1 : 0, hwAec ? 1 : 0);
    return true;
}

void OboeDspEngine::stop() {
    std::lock_guard<std::mutex> lock(mStreamLock);
    stopUnlocked();
}

void OboeDspEngine::stopUnlocked() {
    mRunning.store(false, std::memory_order_release);

    // Always stop and close output FIRST so onAudioReady cannot touch mInStream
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
    mClipFlag.store(false, std::memory_order_release);
    mGateOpenTelemetry.store(true, std::memory_order_release);
}

void OboeDspEngine::clearRestartFlag() {
    mNeedsRestart.store(false, std::memory_order_release);
}

void OboeDspEngine::prepareDsp(int32_t sampleRate, int32_t maxInputSamples) {
    mSampleRate.store(sampleRate, std::memory_order_release);
    mInputBuffer.assign(static_cast<size_t>(std::max<int32_t>(512, maxInputSamples)), 0.0f);

    // Max echo delay buffer: 0.70 seconds (supports slider up to 600 ms with headroom)
    const size_t delayLen = static_cast<size_t>(std::max<int32_t>(1, static_cast<int32_t>(sampleRate * 0.70f)));
    mDelayBuf.assign(delayLen, 0.0f);
    mDelayWriteIdx = 0;

    // Classic Freeverb/Schroeder comb & all-pass prime ratios scaled to sampleRate
    const float srScale = static_cast<float>(sampleRate) / 44100.0f;
    mCombs[0].init(static_cast<size_t>(1116 * srScale), 0.78f, 0.25f);
    mCombs[1].init(static_cast<size_t>(1188 * srScale), 0.80f, 0.28f);
    mCombs[2].init(static_cast<size_t>(1277 * srScale), 0.82f, 0.30f);
    mCombs[3].init(static_cast<size_t>(1356 * srScale), 0.84f, 0.32f);
    mAllPass[0].init(static_cast<size_t>(556 * srScale), 0.5f);
    mAllPass[1].init(static_cast<size_t>(441 * srScale), 0.5f);

    mHighPass.reset();
    mLowShelf.reset();
    mMidPeak.reset();
    mHighShelf.reset();
    mLowPass.reset();
    mCachedLowCut = -1.0f;
    mCachedBass = -999.0f;
    mCachedMid = -999.0f;
    mCachedTreble = -999.0f;
    mCachedHighCut = -1.0f;
    updateBiquadsIfNeeded();

    for (int k = 0; k < 4; ++k) {
        mHilbertI[k].c = kHilbertCi[k];
        mHilbertQ[k].c = kHilbertCq[k];
    }
    resetHilbert();

    mGateEnv = 0.0f;
    mGateGain = 1.0f;
    mGateOpen = true;

    mSmoothedGain = mMicGain.load(std::memory_order_relaxed);
    mSmoothedMute = mMuted.load(std::memory_order_relaxed) ? 0.0f : 1.0f;
    mSmoothedMonitor = mMonitorOut.load(std::memory_order_relaxed) ? 1.0f : 0.0f;
    mWasFxActive = mEchoEnabled.load(std::memory_order_relaxed);
    mWasMuted = mMuted.load(std::memory_order_relaxed);
    mWasFreqShiftActive = mFreqShiftEnabled.load(std::memory_order_relaxed);
    mDemoCounter = 0;
    mDemoPhase = 0.0;
}

void OboeDspEngine::resetHilbert() {
    for (int k = 0; k < 4; ++k) {
        mHilbertI[k].reset();
        mHilbertQ[k].reset();
    }
    mHilbertIDelay = 0.0;
    mShiftPhase = 0.0;
}

void OboeDspEngine::clearFxBuffers() {
    std::fill(mDelayBuf.begin(), mDelayBuf.end(), 0.0f);
    mDelayWriteIdx = 0;
    for (int i = 0; i < 4; ++i) mCombs[i].clear();
    for (int i = 0; i < 2; ++i) mAllPass[i].clear();
    resetHilbert();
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
    // Hard ceiling at 0.70 prevents runaway echo oscillation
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

DspTelemetry OboeDspEngine::getTelemetry() const {
    DspTelemetry t;
    t.running = mRunning.load(std::memory_order_acquire);
    t.isAAudio = mIsAAudio.load(std::memory_order_acquire);
    t.isExclusive = mIsExclusive.load(std::memory_order_acquire);
    t.sampleRate = mSampleRate.load(std::memory_order_acquire);
    t.framesPerBurst = mFramesPerBurst.load(std::memory_order_acquire);
    t.estLatencyMs = mEstLatencyMs.load(std::memory_order_acquire);
    t.xRunCount = mXRunCount.load(std::memory_order_acquire);
    t.inputRms = mInputRms.load(std::memory_order_acquire);
    t.outputRms = mOutputRms.load(std::memory_order_acquire);
    t.clipped = mClipFlag.exchange(false, std::memory_order_relaxed);
    t.gateOpen = mGateOpenTelemetry.load(std::memory_order_acquire);
    t.needsRestart = mNeedsRestart.load(std::memory_order_acquire);
    return t;
}

void OboeDspEngine::updateBiquadsIfNeeded() {
    const float lc = mLowCutHz.load(std::memory_order_relaxed);
    const float ba = mBassDb.load(std::memory_order_relaxed);
    const float mi = mMidDb.load(std::memory_order_relaxed);
    const float tr = mTrebleDb.load(std::memory_order_relaxed);
    const float hc = mHighCutHz.load(std::memory_order_relaxed);

    if (std::fabs(lc - mCachedLowCut) > 0.1f) {
        computeHighPass(mHighPass, lc, 0.7071f);
        mCachedLowCut = lc;
    }
    if (std::fabs(ba - mCachedBass) > 0.05f) {
        computeLowShelf(mLowShelf, 200.0f, ba);
        mCachedBass = ba;
    }
    if (std::fabs(mi - mCachedMid) > 0.05f) {
        computePeaking(mMidPeak, 1200.0f, 1.0f, mi);
        mCachedMid = mi;
    }
    if (std::fabs(tr - mCachedTreble) > 0.05f) {
        computeHighShelf(mHighShelf, 4000.0f, tr);
        mCachedTreble = tr;
    }
    if (std::fabs(hc - mCachedHighCut) > 1.0f) {
        computeLowPass(mLowPass, hc, 0.7071f);
        mCachedHighCut = hc;
    }
}

void OboeDspEngine::computeHighPass(Biquad &f, float freq, float q) {
    const float sr = static_cast<float>(mSampleRate.load(std::memory_order_relaxed));
    const float fc = std::clamp(freq, 15.0f, sr * 0.45f);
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
    const float sr = static_cast<float>(mSampleRate.load(std::memory_order_relaxed));
    const float A = std::pow(10.0f, gainDb / 40.0f);
    const float w = 2.0f * kPi * std::clamp(freq, 30.0f, sr * 0.45f) / sr;
    const float cosW = std::cos(w);
    const float sinW = std::sin(w);
    const float alpha = sinW * 0.5f * std::sqrt(2.0f);
    const float twoSqrtAAlpha = 2.0f * std::sqrt(A) * alpha;
    const float a0 = (A + 1.0f) + (A - 1.0f) * cosW + twoSqrtAAlpha;
    f.b0 = (A * ((A + 1.0f) - (A - 1.0f) * cosW + twoSqrtAAlpha)) / a0;
    f.b1 = (2.0f * A * ((A - 1.0f) - (A + 1.0f) * cosW)) / a0;
    f.b2 = (A * ((A + 1.0f) - (A - 1.0f) * cosW - twoSqrtAAlpha)) / a0;
    f.a1 = (-2.0f * ((A - 1.0f) + (A + 1.0f) * cosW)) / a0;
    f.a2 = ((A + 1.0f) + (A - 1.0f) * cosW - twoSqrtAAlpha) / a0;
}

void OboeDspEngine::computePeaking(Biquad &f, float freq, float q, float gainDb) {
    const float sr = static_cast<float>(mSampleRate.load(std::memory_order_relaxed));
    const float A = std::pow(10.0f, gainDb / 40.0f);
    const float w = 2.0f * kPi * std::clamp(freq, 80.0f, sr * 0.45f) / sr;
    const float cosW = std::cos(w);
    const float sinW = std::sin(w);
    const float alpha = sinW / (2.0f * q);
    const float a0 = 1.0f + alpha / A;
    f.b0 = (1.0f + alpha * A) / a0;
    f.b1 = (-2.0f * cosW) / a0;
    f.b2 = (1.0f - alpha * A) / a0;
    f.a1 = f.b1;
    f.a2 = (1.0f - alpha / A) / a0;
}

void OboeDspEngine::computeHighShelf(Biquad &f, float freq, float gainDb) {
    const float sr = static_cast<float>(mSampleRate.load(std::memory_order_relaxed));
    const float A = std::pow(10.0f, gainDb / 40.0f);
    const float w = 2.0f * kPi * std::clamp(freq, 500.0f, sr * 0.45f) / sr;
    const float cosW = std::cos(w);
    const float sinW = std::sin(w);
    const float alpha = sinW * 0.5f * std::sqrt(2.0f);
    const float twoSqrtAAlpha = 2.0f * std::sqrt(A) * alpha;
    const float a0 = (A + 1.0f) - (A - 1.0f) * cosW + twoSqrtAAlpha;
    f.b0 = (A * ((A + 1.0f) + (A - 1.0f) * cosW + twoSqrtAAlpha)) / a0;
    f.b1 = (-2.0f * A * ((A - 1.0f) + (A + 1.0f) * cosW)) / a0;
    f.b2 = (A * ((A + 1.0f) + (A - 1.0f) * cosW - twoSqrtAAlpha)) / a0;
    f.a1 = (2.0f * ((A - 1.0f) - (A + 1.0f) * cosW)) / a0;
    f.a2 = ((A + 1.0f) - (A - 1.0f) * cosW - twoSqrtAAlpha) / a0;
}

void OboeDspEngine::computeLowPass(Biquad &f, float freq, float q) {
    const float sr = static_cast<float>(mSampleRate.load(std::memory_order_relaxed));
    const float fc = std::clamp(freq, 200.0f, sr * 0.45f);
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
    const int32_t sr = std::max<int32_t>(1, mSampleRate.load(std::memory_order_relaxed));
    const int32_t period = static_cast<int32_t>(sr * 1.5f);
    const int32_t note1End = static_cast<int32_t>(sr * 0.19f);
    const int32_t note2End = static_cast<int32_t>(sr * 0.42f);

    float env = 0.0f;
    float freq = 261.63f; // C4
    if (mDemoCounter < note1End) {
        const float pos = static_cast<float>(mDemoCounter) / static_cast<float>(std::max<int32_t>(1, note1End));
        env = (pos < 0.1f) ? (pos / 0.1f) : (pos > 0.8f ? (1.0f - pos) / 0.2f : 1.0f);
        freq = 261.63f;
    } else if (mDemoCounter < note2End) {
        const int32_t local = mDemoCounter - note1End;
        const int32_t len = std::max<int32_t>(1, note2End - note1End);
        const float pos = static_cast<float>(local) / static_cast<float>(len);
        env = (pos < 0.1f) ? (pos / 0.1f) : (pos > 0.72f ? (1.0f - pos) / 0.28f : 1.0f);
        freq = 329.63f; // E4
    }

    mDemoCounter = (mDemoCounter + 1) % period;
    if (env <= 0.0f) return 0.0f;

    mDemoPhase += static_cast<double>(freq) / static_cast<double>(sr);
    if (mDemoPhase >= 1.0) mDemoPhase -= 1.0;

    // Warm blend of fundamental sine + soft 2nd/3rd harmonics for clear EQ testing
    const double ang = 2.0 * static_cast<double>(kPi) * mDemoPhase;
    const float wave = static_cast<float>(
        0.65 * std::sin(ang) +
        0.22 * std::sin(ang * 2.0) +
        0.13 * std::sin(ang * 3.0)
    );
    return wave * env * 0.50f;
}

oboe::DataCallbackResult OboeDspEngine::onAudioReady(
    oboe::AudioStream *stream,
    void *audioData,
    int32_t numFrames
) {
    float *out = static_cast<float *>(audioData);
    const int32_t totalOutSamples = numFrames * mOutChannels;

    if (!mRunning.load(std::memory_order_relaxed)) {
        std::fill(out, out + totalOutSamples, 0.0f);
        return oboe::DataCallbackResult::Stop;
    }

    // Track output XRuns safely without locking
    auto xr = stream->getXRunCount();
    if (xr) {
        mXRunCount.store(xr.value(), std::memory_order_relaxed);
    }

    const bool demoMode = mDemoMode.load(std::memory_order_relaxed);
    const bool muted = mMuted.load(std::memory_order_relaxed);
    const bool monitorOut = mMonitorOut.load(std::memory_order_relaxed);
    const bool echoOn = mEchoEnabled.load(std::memory_order_relaxed);
    const float echoMix = mEchoMix.load(std::memory_order_relaxed);
    const float feedback = mFeedback.load(std::memory_order_relaxed);
    const float revMix = mReverbMix.load(std::memory_order_relaxed);
    const bool limiter = mLimiterEnabled.load(std::memory_order_relaxed);
    const bool freqShiftOn = mFreqShiftEnabled.load(std::memory_order_relaxed);
    const bool gateOn = mGateEnabled.load(std::memory_order_relaxed);
    const float gateThreshDb = mGateThresholdDb.load(std::memory_order_relaxed);
    const bool useLowPass = mHighCutHz.load(std::memory_order_relaxed) < 15900.0f;

    updateBiquadsIfNeeded();

    // Instant tail flush when turning Mute ON or Echo OFF
    if ((muted && !mWasMuted) || (!echoOn && mWasFxActive)) {
        clearFxBuffers();
    }
    if (!freqShiftOn && mWasFreqShiftActive) {
        resetHilbert();
    }
    mWasMuted = muted;
    mWasFxActive = echoOn;
    mWasFreqShiftActive = freqShiftOn;

    // Drain any stale queued input frames on the first few callbacks to lock low latency
    int32_t framesRead = 0;
    const int32_t maxReadFrames = static_cast<int32_t>(mInputBuffer.size()) / std::max<int32_t>(1, mInChannels);
    const int32_t framesToRead = std::min<int32_t>(numFrames, maxReadFrames);

    if (!demoMode && mInStream) {
        if (mDrainInputOnStart && mDrainCallbacks > 0) {
            auto avail = mInStream->getAvailableFrames();
            if (avail && avail.value() > framesToRead * 2) {
                int32_t toSkip = std::min<int32_t>(avail.value() - framesToRead, framesToRead);
                mInStream->read(mInputBuffer.data(), toSkip, 0);
            }
            if (--mDrainCallbacks <= 0) {
                mDrainInputOnStart = false;
            }
        }
        auto readRes = mInStream->read(mInputBuffer.data(), framesToRead, 0);
        if (readRes) {
            framesRead = std::max<int32_t>(0, readRes.value());
        }
    }

    const float sr = static_cast<float>(std::max<int32_t>(1, mSampleRate.load(std::memory_order_relaxed)));
    const float targetGain = mMicGain.load(std::memory_order_relaxed);
    const float targetMute = muted ? 0.0f : 1.0f;
    const float targetMon = (monitorOut && !muted) ? 1.0f : 0.0f;

    const float gateOpenLin = std::pow(10.0f, gateThreshDb / 20.0f);
    const float gateCloseLin = std::pow(10.0f, (gateThreshDb - 4.0f) / 20.0f);
    const float gateEnvCoeff = std::exp(-1.0f / (0.005f * sr));
    const float gateAtkCoeff = 1.0f - std::exp(-1.0f / (0.002f * sr));
    const float gateRelCoeff = 1.0f - std::exp(-1.0f / (0.130f * sr));
    const double phaseInc = (2.0 * static_cast<double>(kPi) * 5.0) / static_cast<double>(sr);

    const size_t delayLen = mDelayBuf.size();
    const float maxDelayS = static_cast<float>(delayLen > 2 ? delayLen - 2 : 1);
    const float targetDelaySamples = std::clamp(
        (mDelayMs.load(std::memory_order_relaxed) / 1000.0f) * sr,
        1.0f,
        maxDelayS
    );

    float inSqSum = 0.0f;
    float outSqSum = 0.0f;
    bool clipped = false;

    for (int32_t i = 0; i < numFrames; ++i) {
        // 1. Acquire mono input sample (average stereo if device ignored Mono request)
        float raw = 0.0f;
        if (demoMode) {
            raw = nextDemoSample();
        } else if (i < framesRead) {
            if (mInChannels == 1) {
                raw = mInputBuffer[static_cast<size_t>(i)];
            } else {
                const size_t base = static_cast<size_t>(i * mInChannels);
                raw = 0.5f * (mInputBuffer[base] + mInputBuffer[base + 1]);
            }
        }
        inSqSum += raw * raw;

        // Smooth control ramps to avoid zipper/pop artifacts
        mSmoothedGain += 0.01f * (targetGain - mSmoothedGain);
        mSmoothedMute += 0.05f * (targetMute - mSmoothedMute);
        mSmoothedMonitor += 0.02f * (targetMon - mSmoothedMonitor);

        float x = raw * mSmoothedGain;

        // 2. Low-Cut BEFORE Noise Gate so low rumble/wind does not falsely trip the gate
        x = mHighPass.process(x);

        // 3. Hysteresis Noise Gate
        if (gateOn) {
            const float absX = std::fabs(x);
            if (absX > mGateEnv) {
                mGateEnv = absX;
            } else {
                mGateEnv = mGateEnv * gateEnvCoeff + absX * (1.0f - gateEnvCoeff);
            }
            if (mGateEnv < 1e-12f) mGateEnv = 0.0f;

            if (mGateEnv >= gateOpenLin) {
                mGateOpen = true;
            } else if (mGateEnv <= gateCloseLin) {
                mGateOpen = false;
            }
            const float targetG = mGateOpen ? 1.0f : 0.0f;
            const float coeff = (targetG > mGateGain) ? gateAtkCoeff : gateRelCoeff;
            mGateGain += coeff * (targetG - mGateGain);
            if (mGateGain < 1e-12f) mGateGain = 0.0f;
            x *= mGateGain;
        } else {
            mGateGain = 1.0f;
            mGateOpen = true;
        }

        // 4. 3-Band EQ + optional High-Cut (tames shrill feedback whistles)
        x = mLowShelf.process(x);
        x = mMidPeak.process(x);
        x = mHighShelf.process(x);
        if (useLowPass) {
            x = mLowPass.process(x);
        }

        // 5. Parallel Echo & Schroeder Reverb
        float wetEcho = 0.0f;
        float wetRev = 0.0f;
        if (echoOn && !muted) {
            if (delayLen > 2) {
                float readPos = static_cast<float>(mDelayWriteIdx) - targetDelaySamples;
                while (readPos < 0.0f) readPos += static_cast<float>(delayLen);
                const size_t idx0 = static_cast<size_t>(readPos) % delayLen;
                const size_t idx1 = (idx0 + 1) % delayLen;
                const float frac = readPos - std::floor(readPos);
                const float delayed = mDelayBuf[idx0] * (1.0f - frac) + mDelayBuf[idx1] * frac;

                float fbSample = x + delayed * feedback;
                if (fbSample > -1e-12f && fbSample < 1e-12f) fbSample = 0.0f;
                mDelayBuf[mDelayWriteIdx] = std::clamp(fbSample, -1.5f, 1.5f);
                mDelayWriteIdx = (mDelayWriteIdx + 1) % delayLen;
                wetEcho = delayed * echoMix;
            }

            if (revMix > 0.001f) {
                float combSum = 0.0f;
                for (int c = 0; c < 4; ++c) {
                    combSum += mCombs[c].process(x * 0.25f);
                }
                float diffused = mAllPass[0].process(combSum);
                diffused = mAllPass[1].process(diffused);
                wetRev = diffused * revMix;
            }
        }

        float y = (x + wetEcho + wetRev) * mSmoothedMute;

        // 6. +5 Hz Hilbert SSB Frequency Shifter (breaks feedback phase coherence)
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

        // 7. Zero-latency soft limiter (protects speakers from harsh clipping)
        if (limiter) {
            const float absY = std::fabs(y);
            if (absY > 0.75f) {
                const float sign = (y >= 0.0f) ? 1.0f : -1.0f;
                const float excess = (absY - 0.75f) / 0.25f;
                y = sign * (0.75f + 0.23f * std::tanh(excess));
            }
        } else {
            y = std::clamp(y, -1.0f, 1.0f);
        }

        if (std::fabs(y) >= 0.96f) {
            clipped = true;
        }

        const float outSample = y * mSmoothedMonitor;
        outSqSum += outSample * outSample;

        if (mOutChannels == 1) {
            out[i] = outSample;
        } else {
            const size_t base = static_cast<size_t>(i * mOutChannels);
            for (int32_t ch = 0; ch < mOutChannels; ++ch) {
                out[base + ch] = outSample;
            }
        }
    }

    const float denom = static_cast<float>(std::max<int32_t>(1, numFrames));
    mInputRms.store(std::sqrt(inSqSum / denom), std::memory_order_relaxed);
    mOutputRms.store(std::sqrt(outSqSum / denom), std::memory_order_relaxed);
    mGateOpenTelemetry.store(mGateOpen, std::memory_order_relaxed);
    if (clipped) {
        mClipFlag.store(true, std::memory_order_relaxed);
    }

    return oboe::DataCallbackResult::Continue;
}

void OboeDspEngine::onErrorAfterClose(oboe::AudioStream *stream, oboe::Result error) {
    LOGW("Stream disconnected/error: %s", oboe::convertToText(error));
    if (error == oboe::Result::ErrorDisconnected && mRunning.load(std::memory_order_relaxed)) {
        // Defer stream reopen cleanly to Kotlin UI thread to prevent audio callback deadlocks
        mNeedsRestart.store(true, std::memory_order_release);
    }
}
""",

    "app/src/main/cpp/native-lib.cpp": r"""#include <jni.h>
#include "OboeDspEngine.h"

namespace {
OboeDspEngine gEngine;
}

extern "C" {

JNIEXPORT jboolean JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeStart(
        JNIEnv *, jobject, jboolean demoMode, jboolean hwAec) {
    return gEngine.start(demoMode == JNI_TRUE, hwAec == JNI_TRUE) ? JNI_TRUE : JNI_FALSE;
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
Java_com_miipro_micdsp_NativeAudioEngine_nativeSetMute(
        JNIEnv *, jobject, jboolean muted) {
    gEngine.setMute(muted == JNI_TRUE);
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeSetMonitorOut(
        JNIEnv *, jobject, jboolean enabled) {
    gEngine.setMonitorOut(enabled == JNI_TRUE);
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeSetDemoMode(
        JNIEnv *, jobject, jboolean enabled) {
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

JNIEXPORT jdoubleArray JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeGetTelemetry(JNIEnv *env, jobject) {
    DspTelemetry t = gEngine.getTelemetry();
    jdouble values[12] = {
        t.running ? 1.0 : 0.0,
        t.isAAudio ? 1.0 : 0.0,
        t.isExclusive ? 1.0 : 0.0,
        static_cast<jdouble>(t.sampleRate),
        static_cast<jdouble>(t.framesPerBurst),
        t.estLatencyMs,
        static_cast<jdouble>(t.xRunCount),
        static_cast<jdouble>(t.inputRms),
        static_cast<jdouble>(t.outputRms),
        t.clipped ? 1.0 : 0.0,
        t.gateOpen ? 1.0 : 0.0,
        t.needsRestart ? 1.0 : 0.0
    };
    jdoubleArray arr = env->NewDoubleArray(12);
    if (arr != nullptr) {
        env->SetDoubleArrayRegion(arr, 0, 12, values);
    }
    return arr;
}

} // extern "C"
""",

    # -------------------------------------------------------------------------
    # 5. Kotlin JNI Bridge & Studio Console UI
    # -------------------------------------------------------------------------
    "app/src/main/java/com/miipro/micdsp/NativeAudioEngine.kt": r"""package com.miipro.micdsp

/**
 * Kotlin JNI wrapper around the native C++ Oboe DSP engine (libmiipromicdsp.so).
 */
class NativeAudioEngine {
    val isLoaded: Boolean = try {
        System.loadLibrary("miipromicdsp")
        true
    } catch (t: Throwable) {
        false
    }

    external fun nativeStart(demoMode: Boolean, hwAec: Boolean): Boolean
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
    external fun nativeGetTelemetry(): DoubleArray
}
""",

    "app/src/main/java/com/miipro/micdsp/MainActivity.kt": r"""package com.miipro.micdsp

import android.Manifest
import android.content.Context
import android.content.pm.PackageManager
import android.content.res.ColorStateList
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.os.Handler
import android.os.Looper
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
import java.util.Locale
import kotlin.math.log10
import kotlin.math.max

/**
 * Mii Pro Mic DSP — Native Low-Latency Console (Kotlin + C++ Oboe/AAudio).
 * Built programmatically to avoid XML layout desync and keep UI responsive.
 */
class MainActivity : AppCompatActivity() {

    private val engine = NativeAudioEngine()
    private val uiHandler = Handler(Looper.getMainLooper())

    // Studio Palette
    private val colBg = Color.parseColor("#111216")
    private val colCard = Color.parseColor("#181A20")
    private val colInner = Color.parseColor("#111216")
    private val colBorder = Color.parseColor("#2A2E39")
    private val colGold = Color.parseColor("#D4AF63")
    private val colGoldLight = Color.parseColor("#E7C986")
    private val colGreen = Color.parseColor("#2ECC71")
    private val colPurple = Color.parseColor("#9B59B6")
    private val colPurpleLight = Color.parseColor("#C997E0")
    private val colRed = Color.parseColor("#E74C3C")
    private val colAmber = Color.parseColor("#F39C12")
    private val colText = Color.parseColor("#F1F3F5")
    private val colMuted = Color.parseColor("#9CA3AF")

    // Engine & DSP State
    private var isRunning = false
    private var isDemo = false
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
    private var freqShiftEnabled = false
    private var gateEnabled = false
    private var gateThresholdDb = -40
    private var highCutHz = 16000
    private var isSyncingUi = false
    private var pendingStartAfterPerm = false
    private var lastClipShownMs = 0L
    private var lastAutoRestartMs = 0L

    // UI References
    private lateinit var statusPill: TextView
    private lateinit var telemetryText: TextView
    private lateinit var startBtn: Button
    private lateinit var muteBtn: Button
    private lateinit var demoBtn: Button
    private lateinit var monitorSwitch: SwitchCompat
    private lateinit var hwAecSwitch: SwitchCompat
    private lateinit var inputDbText: TextView
    private lateinit var outputDbText: TextView
    private lateinit var gateBadge: TextView
    private lateinit var clipBadge: TextView
    private lateinit var levelMeterView: DualLevelMeterView

    // Anti-Feedback controls
    private lateinit var freqShiftSwitch: SwitchCompat
    private lateinit var gateSwitch: SwitchCompat
    private lateinit var gateSeek: SeekBar
    private lateinit var gateVal: TextView
    private lateinit var highCutSeek: SeekBar
    private lateinit var highCutVal: TextView

    // Echo & Reverb controls
    private lateinit var echoSwitch: SwitchCompat
    private lateinit var echoMixSeek: SeekBar
    private lateinit var echoMixVal: TextView
    private lateinit var delaySeek: SeekBar
    private lateinit var delayVal: TextView
    private lateinit var feedbackSeek: SeekBar
    private lateinit var feedbackVal: TextView
    private lateinit var reverbSeek: SeekBar
    private lateinit var reverbVal: TextView

    // EQ & Gain controls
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

    private val permLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            if (pendingStartAfterPerm) {
                pendingStartAfterPerm = false
                startAudioEngine(demo = false)
            }
        } else {
            pendingStartAfterPerm = false
            toast("ไม่ได้รับอนุญาตไมโครโฟน — ลองกดโหมดทดสอบ (Demo) ได้ครับ")
        }
    }

    private val pollRunnable = object : Runnable {
        override fun run() {
            pollTelemetry()
            uiHandler.postDelayed(this, 40L)
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        loadPrefs()
        buildUi()
        syncUi()
        if (!engine.isLoaded) {
            statusPill.text = "โหลดเอนจินไม่สำเร็จ"
            statusPill.setTextColor(colRed)
            toast("ไม่พบไลบรารี native miipromicdsp")
        }
    }

    override fun onResume() {
        super.onResume()
        uiHandler.removeCallbacks(pollRunnable)
        uiHandler.post(pollRunnable)
    }

    override fun onPause() {
        super.onPause()
        uiHandler.removeCallbacks(pollRunnable)
    }

    override fun onDestroy() {
        uiHandler.removeCallbacks(pollRunnable)
        if (engine.isLoaded) {
            try {
                engine.nativeStop()
            } catch (_: Throwable) {
            }
        }
        super.onDestroy()
    }

    // -------------------------------------------------------------------------
    // UI Construction
    // -------------------------------------------------------------------------
    private fun buildUi() {
        val scroll = ScrollView(this).apply {
            setBackgroundColor(colBg)
            isFillViewport = true
        }
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(12), dp(14), dp(12), dp(28))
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
            text = "Native C++ Oboe • สาย AUX / หูฟัง Low-Latency"
            textSize = 11.5f
            setTextColor(colMuted)
        })
        statusPill = TextView(this).apply {
            text = "พร้อมใช้งาน"
            textSize = 11.5f
            setTypeface(null, Typeface.BOLD)
            setTextColor(colMuted)
            setPadding(dp(10), dp(5), dp(10), dp(5))
            background = roundBg(Color.parseColor("#222630"), colBorder, 20)
        }
        headerTop.addView(titleCol)
        headerTop.addView(statusPill)
        header.addView(headerTop, lpMatch(bottomMarginDp = 8))

        telemetryText = TextView(this).apply {
            text = "API: --  •  RATE: --  •  BURST: --  •  LATENCY: --  •  XRUN: 0"
            textSize = 11f
            typeface = Typeface.MONOSPACE
            setTextColor(colGoldLight)
            setPadding(dp(10), dp(7), dp(10), dp(7))
            background = roundBg(colInner, colBorder, 8)
        }
        header.addView(telemetryText, lpMatch())
        root.addView(header, lpCard())

        // 2. Quick Safety Notice
        val noticeCard = makeCard(Color.parseColor("#1E1B14"), Color.parseColor("#6E5A31"))
        noticeCard.addView(TextView(this).apply {
            text = "ลดเสียงลำโพงก่อนเปิดไมค์ • หันหน้าลำโพงออกหรือยืนหลังลำโพงช่วยกันหอนสาย AUX 1 ม. ได้ดีสุด • Bluetooth และไมค์ลอย UHF 631.8 MHz เดิมยังมีข้อจำกัดเหมือนเดิม"
            textSize = 11.5f
            setTextColor(Color.parseColor("#F5DFB0"))
            setLineSpacing(dp(2).toFloat(), 1.0f)
        })
        root.addView(noticeCard, lpCard())

        // 3. Main Action Buttons & Hardware Switches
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
                if (isRunning) stopAudioEngine() else requestMicAndStart()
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
                if (isRunning && isDemo) stopAudioEngine() else startAudioEngine(demo = true)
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
            if (isRunning && !isDemo) {
                toast("กำลังรีสตาร์ทไมค์เพื่อสลับ AEC...")
                startAudioEngine(demo = false)
            }
        }
        root.addView(ctrlCard, lpCard())

        // 4. Dual Level Meter Card
        val meterCard = makeCard(colCard, colBorder)
        val meterTop = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        inputDbText = TextView(this).apply {
            text = "IN: -∞ dB"
            textSize = 11.5f
            typeface = Typeface.MONOSPACE
            setTextColor(colGreen)
        }
        outputDbText = TextView(this).apply {
            text = "OUT: -∞ dB"
            textSize = 11.5f
            typeface = Typeface.MONOSPACE
            setTextColor(colGold)
            setPadding(dp(12), 0, 0, 0)
        }
        val spacer = View(this).apply {
            layoutParams = LinearLayout.LayoutParams(0, 1, 1f)
        }
        gateBadge = TextView(this).apply {
            text = "GATE: OPEN"
            textSize = 10.5f
            typeface = Typeface.MONOSPACE
            setTextColor(colMuted)
            setPadding(dp(8), dp(3), dp(8), dp(3))
            background = roundBg(colInner, colBorder, 6)
        }
        clipBadge = TextView(this).apply {
            text = "CLIP!"
            textSize = 10.5f
            typeface = Typeface.MONOSPACE
            setTypeface(null, Typeface.BOLD)
            setTextColor(Color.WHITE)
            setPadding(dp(8), dp(3), dp(8), dp(3))
            background = roundBg(colRed, colRed, 6)
            visibility = View.GONE
        }
        meterTop.addView(inputDbText)
        meterTop.addView(outputDbText)
        meterTop.addView(spacer)
        meterTop.addView(gateBadge)
        meterTop.addView(clipBadge, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT
        ).apply { leftMargin = dp(6) })
        meterCard.addView(meterTop, lpMatch(bottomMarginDp = 8))

        levelMeterView = DualLevelMeterView(this)
        meterCard.addView(levelMeterView, LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, dp(34)
        ))
        root.addView(meterCard, lpCard())

        // 5. One-Tap Presets Card (including 1m Anti-Feedback!)
        val presetCard = makeCard(colCard, colBorder)
        presetCard.addView(sectionTitle("พรีเซ็ตเสียงกดทีเดียวจบ", colGold), lpMatch(bottomMarginDp = 8))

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
        pRow3.addView(makePresetBtn("กันหอนระยะใกล้ 1 ม. (แนะนำสายสั้น)").apply {
            background = roundBg(Color.parseColor("#2A2216"), colGold, 10)
            setTextColor(colGoldLight)
            setTypeface(null, Typeface.BOLD)
        }.apply {
            setOnClickListener {
                applyPreset(
                    echoOn = false, em = 0, dt = 180, fb = 20, rv = 0,
                    lc = 180, bass = -8, mid = 2, treble = -4, lim = true,
                    label = "กันหอนระยะใกล้ 1 ม.",
                    fShift = true, gate = true, gateDb = -38, hc = 6000
                )
            }
        }, lpMatch())

        presetCard.addView(pRow1, lpMatch(bottomMarginDp = 7))
        presetCard.addView(pRow2, lpMatch(bottomMarginDp = 7))
        presetCard.addView(pRow3)
        root.addView(presetCard, lpCard())

        // 6. Anti-Feedback Card (Freq Shift +5 Hz, Noise Gate, High-Cut)
        val afCard = makeCard(colCard, Color.parseColor("#8A6E33"))
        afCard.addView(sectionTitle("โหมดกันหอน (Anti-Feedback)", colGoldLight), lpMatch(bottomMarginDp = 3))
        afCard.addView(TextView(this).apply {
            text = "ช่วยยื้ออาการหอนสาย AUX สั้น (ควรลดเสียงลำโพงและหันหน้าลำโพงออกด้วยครับ)"
            textSize = 11.5f
            setTextColor(colMuted)
        }, lpMatch(bottomMarginDp = 8))

        freqShiftSwitch = addSwitchRow(afCard, "กันหอน Freq Shift (+5 Hz)", colGold) { checked ->
            freqShiftEnabled = checked
            pushAntiFeedbackParams()
            savePrefs()
            syncUi()
            toast(if (checked) "เปิด Freq Shift (+5 Hz) แล้ว" else "ปิด Freq Shift แล้ว")
        }
        gateSwitch = addSwitchRow(afCard, "Noise Gate (ตัดเสียงวนตอนเงียบ)", colGreen) { checked ->
            gateEnabled = checked
            pushAntiFeedbackParams()
            savePrefs()
            syncUi()
            toast(if (checked) "เปิด Noise Gate แล้ว" else "ปิด Noise Gate แล้ว")
        }
        val gt = addSliderRow(afCard, "ระดับตัดเสียง Gate (-60 ถึง -15 dB)", 45, colGreen) { p ->
            gateThresholdDb = -60 + p
            if (!gateEnabled) gateEnabled = true
            pushAntiFeedbackParams()
            savePrefs()
            syncUi()
        }
        gateVal = gt.first
        gateSeek = gt.second

        val hc = addSliderRow(afCard, "High-Cut (ตัดเสียงหวีดแหลม)", 52, colGold) { p ->
            highCutHz = 3000 + p * 250
            pushAntiFeedbackParams()
            savePrefs()
            syncUi()
        }
        highCutVal = hc.first
        highCutSeek = hc.second
        root.addView(afCard, lpCard())

        // 7. Echo & Reverb Card
        val fxCard = makeCard(colCard, Color.parseColor("#6B3F80"))
        fxCard.addView(sectionTitle("เสียงก้อง (Echo & Reverb)", colPurpleLight), lpMatch(bottomMarginDp = 6))
        echoSwitch = addSwitchRow(fxCard, "เปิด Echo & Reverb (ปิดแล้วตัดขาดทันที)", colPurple) { checked ->
            echoEnabled = checked
            if (checked && echoMix == 0 && reverbMix == 0) echoMix = 22
            pushEchoParams()
            savePrefs()
            syncUi()
        }
        val em = addSliderRow(fxCard, "Echo Mix (ปริมาณเสียงก้อง)", 100, colPurple) { p ->
            echoMix = p
            if (p > 0 && !echoEnabled) echoEnabled = true
            pushEchoParams()
            savePrefs()
            syncUi()
        }
        echoMixVal = em.first
        echoMixSeek = em.second

        val dt = addSliderRow(fxCard, "Delay Time (60–600 ms)", 108, colPurple) { p ->
            delayMs = 60 + p * 5
            pushEchoParams()
            savePrefs()
            syncUi()
        }
        delayVal = dt.first
        delaySeek = dt.second

        val fb = addSliderRow(fxCard, "Feedback (จำกัด 70% กันหอน)", 70, colPurple) { p ->
            feedback = p
            pushEchoParams()
            savePrefs()
            syncUi()
        }
        feedbackVal = fb.first
        feedbackSeek = fb.second

        val rv = addSliderRow(fxCard, "Reverb (ความก้องห้อง)", 60, colPurple) { p ->
            reverbMix = p
            if (p > 0 && !echoEnabled) echoEnabled = true
            pushEchoParams()
            savePrefs()
            syncUi()
        }
        reverbVal = rv.first
        reverbSeek = rv.second
        root.addView(fxCard, lpCard())

        // 8. EQ, Gain & Limiter Card
        val eqCard = makeCard(colCard, colBorder)
        val eqHeader = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        eqHeader.addView(sectionTitle("โทนเสียง EQ & Gain", colGold).apply {
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        })
        eqHeader.addView(Button(this).apply {
            text = "รีเซ็ต EQ"
            isAllCaps = false
            textSize = 11.5f
            setTextColor(colMuted)
            background = roundBg(Color.parseColor("#222630"), colBorder, 8)
            setPadding(dp(12), dp(6), dp(12), dp(6))
            setOnClickListener {
                micGain = 100; lowCutHz = 20; bassDb = 0; midDb = 0; trebleDb = 0
                pushEqParams(); savePrefs(); syncUi()
                toast("รีเซ็ต EQ แล้ว")
            }
        })
        eqCard.addView(eqHeader, lpMatch(bottomMarginDp = 8))

        val gn = addSliderRow(eqCard, "ความดังไมค์ (Mic Gain)", 250, colGold) { p ->
            micGain = p
            pushEqParams(); savePrefs(); syncUi()
        }
        gainVal = gn.first
        gainSeek = gn.second

        val lc = addSliderRow(eqCard, "Low-Cut (ตัดเสียงลม/เสียงฮัม)", 46, colGold) { p ->
            lowCutHz = 20 + p * 5
            pushEqParams(); savePrefs(); syncUi()
        }
        lowCutVal = lc.first
        lowCutSeek = lc.second

        val ba = addSliderRow(eqCard, "Bass (ทุ้ม 200 Hz)", 24, colGold) { p ->
            bassDb = -12 + p
            pushEqParams(); savePrefs(); syncUi()
        }
        bassVal = ba.first
        bassSeek = ba.second

        val mi = addSliderRow(eqCard, "Mid (กลาง 1.2 kHz)", 24, colGold) { p ->
            midDb = -12 + p
            pushEqParams(); savePrefs(); syncUi()
        }
        midVal = mi.first
        midSeek = mi.second

        val tr = addSliderRow(eqCard, "Treble (แหลม 4 kHz)", 24, colGold) { p ->
            trebleDb = -12 + p
            pushEqParams(); savePrefs(); syncUi()
        }
        trebleVal = tr.first
        trebleSeek = tr.second

        limiterSwitch = addSwitchRow(eqCard, "กันเสียงแตก (Soft Limiter)", colGreen) { checked ->
            limiterEnabled = checked
            pushEqParams(); savePrefs(); syncUi()
        }
        root.addView(eqCard, lpCard())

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
                pushAllParams(); savePrefs(); syncUi()
                toast("รีเซ็ตค่าทั้งหมดเรียบร้อยแล้ว")
            }
        }
        root.addView(resetAllBtn, lpMatch())

        setContentView(scroll)
    }

    // -------------------------------------------------------------------------
    // Audio Engine Controls
    // -------------------------------------------------------------------------
    private fun requestMicAndStart() {
        val hasPerm = ContextCompat.checkSelfPermission(
            this, Manifest.permission.RECORD_AUDIO
        ) == PackageManager.PERMISSION_GRANTED
        if (hasPerm) {
            startAudioEngine(demo = false)
        } else {
            pendingStartAfterPerm = true
            permLauncher.launch(Manifest.permission.RECORD_AUDIO)
        }
    }

    private fun startAudioEngine(demo: Boolean) {
        if (!engine.isLoaded) {
            toast("ไม่สามารถเริ่มได้: ไม่พบ native library")
            return
        }
        if (demo && isMuted) {
            isMuted = false
        }
        pushAllParams()
        val ok = engine.nativeStart(demo, hwAecEnabled)
        if (ok) {
            isRunning = true
            isDemo = demo
            pushAllParams()
            toast(if (demo) "เริ่มโหมดทดสอบ (Demo) แล้ว" else "เปิดไมค์สด Low-Latency แล้ว")
        } else {
            isRunning = false
            toast("เปิดระบบเสียงไม่สำเร็จ กรุณาเช็กสิทธิ์ไมค์หรือสายหูฟัง/AUX")
        }
        syncUi()
    }

    private fun stopAudioEngine() {
        if (engine.isLoaded) {
            engine.nativeStop()
        }
        isRunning = false
        isDemo = false
        levelMeterView.updateLevels(0f, 0f)
        inputDbText.text = "IN: -∞ dB"
        outputDbText.text = "OUT: -∞ dB"
        clipBadge.visibility = View.GONE
        syncUi()
    }

    private fun toggleMute() {
        isMuted = !isMuted
        if (engine.isLoaded) {
            engine.nativeSetMute(isMuted)
        }
        syncUi()
        toast(if (isMuted) "MUTE ตัดเสียงไมค์แล้ว" else "ยกเลิก MUTE แล้ว")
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

    private fun pushEchoParams() {
        if (!engine.isLoaded) return
        engine.nativeSetEchoParams(
            echoEnabled, echoMix / 100f, delayMs.toFloat(), feedback / 100f, reverbMix / 100f
        )
    }

    private fun pushEqParams() {
        if (!engine.isLoaded) return
        engine.nativeSetEqParams(
            micGain / 100f, lowCutHz.toFloat(), bassDb.toFloat(), midDb.toFloat(), trebleDb.toFloat(), limiterEnabled
        )
    }

    private fun pushAntiFeedbackParams() {
        if (!engine.isLoaded) return
        engine.nativeSetAntiFeedbackParams(
            freqShiftEnabled, gateEnabled, gateThresholdDb.toFloat(), highCutHz.toFloat()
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
    }

    // -------------------------------------------------------------------------
    // UI Sync & Telemetry Polling
    // -------------------------------------------------------------------------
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
        val burst = t[4].toInt()
        val latMs = t[5]
        val xrun = t[6].toInt()
        val inRms = t[7].toFloat()
        val outRms = t[8].toFloat()
        val clipped = t[9] > 0.5
        val gateOpen = t[10] > 0.5
        val needsRestart = t[11] > 0.5

        if (needsRestart && isRunning) {
            val now = System.currentTimeMillis()
            if (now - lastAutoRestartMs > 1000L) {
                lastAutoRestartMs = now
                engine.nativeClearRestartFlag()
                toast("พบการเปลี่ยนสายหูฟัง/AUX — กำลังเชื่อมต่อเสียงใหม่...")
                startAudioEngine(demo = isDemo)
                return
            }
        }

        if (running) {
            val apiLabel = if (isAAudio) "AAudio" else "OpenSL"
            val modeLabel = if (isExcl) "Excl" else "Shared"
            telemetryText.text = String.format(
                Locale.US,
                "%s (%s) • %dHz • Burst %d • Est %.1fms • XRun %d",
                apiLabel, modeLabel, sr, burst, latMs, xrun
            )
            val inDb = rmsToDb(inRms)
            val outDb = rmsToDb(outRms)
            inputDbText.text = if (inDb <= -60f) "IN: -∞ dB" else String.format(Locale.US, "IN: %.1f dB", inDb)
            outputDbText.text = if (isMuted || outDb <= -60f) "OUT: -∞ dB" else String.format(Locale.US, "OUT: %.1f dB", outDb)
            levelMeterView.updateLevels(dbToNorm(inDb), if (isMuted) 0f else dbToNorm(outDb))

            if (gateEnabled) {
                gateBadge.text = if (gateOpen) "GATE: OPEN" else "GATE: CUT"
                gateBadge.setTextColor(if (gateOpen) colGreen else colAmber)
            } else {
                gateBadge.text = "GATE: OFF"
                gateBadge.setTextColor(colMuted)
            }

            if (clipped && !isMuted) {
                lastClipShownMs = System.currentTimeMillis()
                clipBadge.visibility = View.VISIBLE
            } else if (System.currentTimeMillis() - lastClipShownMs > 600L) {
                clipBadge.visibility = View.GONE
            }
        }
    }

    private fun rmsToDb(rms: Float): Float {
        return if (rms <= 0.0001f) -100f else (20.0 * log10(rms.toDouble())).toFloat()
    }

    private fun dbToNorm(db: Float): Float {
        return max(0f, ((db + 60f) / 60f)).coerceAtMost(1f)
    }

    private fun syncUi() {
        isSyncingUi = true

        if (isRunning) {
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
            statusPill.text = if (isMuted) "MUTE (ปิดไมค์)" else "พร้อมใช้งาน"
            statusPill.setTextColor(if (isMuted) colRed else colMuted)
        }

        if (isMuted) {
            muteBtn.text = "ยกเลิก MUTE"
            muteBtn.background = roundBg(colRed, colRed, 12)
            muteBtn.setTextColor(Color.WHITE)
        } else {
            muteBtn.text = "MUTE ไมค์"
            muteBtn.background = roundBg(Color.parseColor("#2A1D1F"), colRed, 12)
            muteBtn.setTextColor(colRed)
        }

        demoBtn.text = if (isRunning && isDemo) "หยุดเสียงจำลอง (Stop Demo)" else "ทดสอบเสียงจำลอง (Demo C4 → E4)"

        monitorSwitch.isChecked = monitorOut
        hwAecSwitch.isChecked = hwAecEnabled

        freqShiftSwitch.isChecked = freqShiftEnabled
        gateSwitch.isChecked = gateEnabled
        gateSeek.progress = (gateThresholdDb + 60).coerceIn(0, 45)
        gateVal.text = "${gateThresholdDb} dB"
        highCutSeek.progress = ((highCutHz - 3000) / 250).coerceIn(0, 52)
        highCutVal.text = if (highCutHz >= 15900) "ปิด (16 kHz)" else String.format(Locale.US, "%.2f kHz", highCutHz / 1000f)

        echoSwitch.isChecked = echoEnabled
        echoMixSeek.progress = echoMix.coerceIn(0, 100)
        echoMixVal.text = "$echoMix%"
        delaySeek.progress = ((delayMs - 60) / 5).coerceIn(0, 108)
        delayVal.text = "$delayMs ms"
        feedbackSeek.progress = feedback.coerceIn(0, 70)
        feedbackVal.text = "$feedback%"
        reverbSeek.progress = reverbMix.coerceIn(0, 60)
        reverbVal.text = "$reverbMix%"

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

        isSyncingUi = false
    }

    private fun fmtDb(v: Int): String = if (v > 0) "+$v dB" else "$v dB"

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
    }

    // -------------------------------------------------------------------------
    // Small View Helper Builders
    // -------------------------------------------------------------------------
    private fun makeCard(bgColor: Int, strokeColor: Int): LinearLayout {
        return LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(14), dp(12), dp(14), dp(12))
            background = roundBg(bgColor, strokeColor, 14)
        }
    }

    private fun sectionTitle(title: String, color: Int): TextView {
        return TextView(this).apply {
            text = title
            textSize = 15f
            setTypeface(null, Typeface.BOLD)
            setTextColor(color)
        }
    }

    private fun makePresetBtn(label: String, onClick: (() -> Unit)? = null): Button {
        return Button(this).apply {
            text = label
            isAllCaps = false
            textSize = 12f
            setTextColor(colText)
            background = roundBg(colInner, colBorder, 10)
            setPadding(dp(10), dp(10), dp(10), dp(10))
            if (onClick != null) setOnClickListener { onClick() }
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
            setPadding(dp(10), dp(8), dp(10), dp(8))
            background = roundBg(colInner, colBorder, 10)
        }
        val tv = TextView(this).apply {
            text = label
            textSize = 12.5f
            setTextColor(colText)
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        val sw = SwitchCompat(this).apply {
            thumbTintList = ColorStateList(
                arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf()),
                intArrayOf(activeColor, Color.parseColor("#CBD5E1"))
            )
            trackTintList = ColorStateList(
                arrayOf(intArrayOf(android.R.attr.state_checked), intArrayOf()),
                intArrayOf(Color.argb(120, Color.red(activeColor), Color.green(activeColor), Color.blue(activeColor)), colBorder)
            )
            setOnCheckedChangeListener { _, checked ->
                if (!isSyncingUi) onToggle(checked)
            }
        }
        row.addView(tv)
        row.addView(sw)
        parent.addView(row, lpMatch(bottomMarginDp = 7))
        return sw
    }

    private fun addSliderRow(
        parent: LinearLayout,
        label: String,
        maxProgress: Int,
        accentColor: Int,
        onProgress: (Int) -> Unit
    ): Pair<TextView, SeekBar> {
        val top = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val lbl = TextView(this).apply {
            text = label
            textSize = 12f
            setTextColor(colMuted)
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        val valView = TextView(this).apply {
            text = "--"
            textSize = 12f
            typeface = Typeface.MONOSPACE
            setTypeface(null, Typeface.BOLD)
            setTextColor(accentColor)
        }
        top.addView(lbl)
        top.addView(valView)

        val seek = SeekBar(this).apply {
            max = maxProgress
            progressTintList = ColorStateList.valueOf(accentColor)
            thumbTintList = ColorStateList.valueOf(accentColor)
            setPadding(dp(8), dp(6), dp(8), dp(6))
            setOnSeekBarChangeListener(object : SeekBar.OnSeekBarChangeListener {
                override fun onProgressChanged(seekBar: SeekBar?, progress: Int, fromUser: Boolean) {
                    if (fromUser && !isSyncingUi) onProgress(progress)
                }
                override fun onStartTrackingTouch(seekBar: SeekBar?) {}
                override fun onStopTrackingTouch(seekBar: SeekBar?) {}
            })
        }

        parent.addView(top, lpMatch(topMarginDp = 4))
        parent.addView(seek, lpMatch(bottomMarginDp = 4))
        return Pair(valView, seek)
    }

    private fun roundBg(fill: Int, stroke: Int, radiusDp: Int): GradientDrawable {
        return GradientDrawable().apply {
            setColor(fill)
            cornerRadius = dp(radiusDp).toFloat()
            setStroke(dp(1), stroke)
        }
    }

    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    private fun lpCard(): LinearLayout.LayoutParams {
        return LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
        ).apply { bottomMargin = dp(10) }
    }

    private fun lpMatch(topMarginDp: Int = 0, bottomMarginDp: Int = 0): LinearLayout.LayoutParams {
        return LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT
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

    private fun toast(msg: String) {
        Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
    }

    /**
     * Compact custom dual horizontal level meter (INPUT top, OUTPUT bottom).
     */
    private class DualLevelMeterView(context: Context) : View(context) {
        private var inLevel = 0f
        private var outLevel = 0f
        private val bgPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = Color.parseColor("#0C0D11") }
        private val fillPaint = Paint(Paint.ANTI_ALIAS_FLAG)
        private val rect = RectF()

        fun updateLevels(inputNorm: Float, outputNorm: Float) {
            inLevel = inputNorm.coerceIn(0f, 1f)
            outLevel = outputNorm.coerceIn(0f, 1f)
            invalidate()
        }

        override fun onDraw(canvas: Canvas) {
            super.onDraw(canvas)
            val w = width.toFloat()
            val h = height.toFloat()
            val barH = (h - 6f) / 2f
            drawBar(canvas, 0f, barH, w, inLevel, true)
            drawBar(canvas, barH + 6f, h, w, outLevel, false)
        }

        private fun drawBar(canvas: Canvas, top: Float, bottom: Float, w: Float, norm: Float, isInput: Boolean) {
            val r = (bottom - top) / 2f
            rect.set(0f, top, w, bottom)
            canvas.drawRoundRect(rect, r, r, bgPaint)
            if (norm > 0.005f) {
                fillPaint.color = when {
                    norm > 0.88f -> Color.parseColor("#E74C3C")
                    norm > 0.70f -> Color.parseColor("#F39C12")
                    isInput -> Color.parseColor("#2ECC71")
                    else -> Color.parseColor("#D4AF63")
                }
                rect.set(0f, top, w * norm, bottom)
                canvas.drawRoundRect(rect, r, r, fillPaint)
            }
        }
    }
}
""",
}


def main() -> int:
    root = Path.cwd()
    created = 0
    for rel_path, content in PROJECT_FILES.items():
        target = root / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        created += 1
        print(f"Wrote: {rel_path}")
    print(f"\nGenerated {created} Android project files successfully in {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
