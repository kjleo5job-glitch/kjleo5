# ... existing code ...
  - Instant-cut Emergency MUTE & Echo/Reverb tail flush
  - 3-Band Mic EQ (Bass/Mid/Treble), Low-Cut, Soft Limiter, Echo, Schroeder Reverb
  - Built-in Music Player + 5-Band Music EQ (Manual -12..+12 dB & 6 One-Tap Presets)
  - Vocal-range Demo Mode (C4 -> E4) & Real-time Hardware Telemetry
  - Clean Studio Dark-Gold UI built programmatically in Kotlin (AppCompat)
"""
# ... existing code ...
    bool start(bool demoMode, bool hwAec, bool musicOnly = false);
    void stop();
    void clearRestartFlag();

    void setMute(bool muted);
    void setMonitorOut(bool enabled);
    void setDemoMode(bool enabled);
    void setEchoParams(bool enabled, float echoMix, float delayMs, float feedback, float reverbMix);
    void setEqParams(float micGain, float lowCutHz, float bassDb, float midDb, float trebleDb, bool limiterEnabled);
    void setAntiFeedbackParams(bool freqShiftEnabled, bool gateEnabled, float gateThresholdDb, float highCutHz);
    void setMusicParams(float musicGain, bool muteMusic, bool eqEnabled, float b60, float b230, float b910, float b3600, float b12000);

    int32_t getMusicFreeFrames() const;
    int32_t pushMusicSamples(const float *samples, int32_t count);
    void clearMusicBuffer();

    DspTelemetry getTelemetry() const;
# ... existing code ...
    // Control state atomics
    std::atomic<bool> mRunning{false};
    std::atomic<bool> mMuted{false};
    std::atomic<bool> mMonitorOut{true};
    std::atomic<bool> mDemoMode{false};
    std::atomic<bool> mMusicOnly{false};
    std::atomic<bool> mNeedsRestart{false};

    // Echo & Reverb parameters
# ... existing code ...
    // Anti-feedback parameters
    std::atomic<bool> mFreqShiftEnabled{false};
    std::atomic<bool> mGateEnabled{false};
    std::atomic<float> mGateThresholdDb{-40.0f};
    std::atomic<float> mHighCutHz{16000.0f};

    // Music player & 5-Band Music EQ parameters
    std::atomic<float> mMusicGain{0.80f};
    std::atomic<bool> mMuteMusic{false};
    std::atomic<bool> mMusicEqEnabled{true};
    std::atomic<float> mMusicBandDb[5]{{0.0f}, {0.0f}, {0.0f}, {0.0f}, {0.0f}};

    // Telemetry atomics (safe lock-free updates from audio thread)
# ... existing code ...
    // Smoothing & state tracking (audio thread only)
    float mSmoothedGain = 1.0f;
    float mSmoothedMute = 1.0f;
    float mSmoothedMonitor = 1.0f;
    float mSmoothedMusicGain = 0.80f;
    bool mWasFxActive = false;
    bool mWasMuted = false;
    bool mWasFreqShiftActive = false;
    int32_t mDrainCallbacks = 0;

    // Delay & Schroeder Reverb buffers
    std::vector<float> mDelayBuf;
    size_t mDelayWriteIdx = 0;
    CombFilter mCombs[4];
    AllPassFilter mAllPass[2];

    // Biquad EQ filters & parameter cache (Mic + 5-Band Music EQ)
    Biquad mHighPass, mLowShelf, mMidPeak, mHighShelf, mLowPass;
    Biquad mMusicEq[5];
    float mCachedLowCut = -1.0f;
    float mCachedBass = -999.0f;
    float mCachedMid = -999.0f;
    float mCachedTreble = -999.0f;
    float mCachedHighCut = -1.0f;
    float mCachedMusicBandDb[5]{-999.0f, -999.0f, -999.0f, -999.0f, -999.0f};

    // Lock-free SPSC ring buffer for decoded backing-track PCM (65536 samples)
    static constexpr uint32_t kMusicRingSize = 65536u;
    static constexpr uint32_t kMusicRingMask = kMusicRingSize - 1u;
    std::vector<float> mMusicRing = std::vector<float>(kMusicRingSize, 0.0f);
    std::atomic<uint32_t> mMusicWritePos{0};
    std::atomic<uint32_t> mMusicReadPos{0};
    std::atomic<bool> mMusicClearReq{false};

    // Noise gate envelope state
# ... existing code ...
OboeDspEngine::~OboeDspEngine() {
    stop();
}

bool OboeDspEngine::start(bool demoMode, bool hwAec, bool musicOnly) {
    std::lock_guard<std::mutex> lock(mStreamLock);
    stopUnlocked();

    mDemoMode.store(demoMode, std::memory_order_release);
    mMusicOnly.store(musicOnly && !demoMode, std::memory_order_release);
    mNeedsRestart.store(false, std::memory_order_release);

    // 1. Open low-latency output stream first (Media usage prevents earpiece routing)
# ... existing code ...
    // Keep output buffer tight (2 bursts) for minimal latency without harsh glitches
    mOutStream->setBufferSizeInFrames(std::min<int32_t>(burstFrames * 2, outCap));

    // 2. Open low-latency microphone input stream (unless Demo-only or Music-only)
    mInChannels = 1;
    if (!demoMode && !musicOnly) {
        oboe::AudioStreamBuilder inBuilder;
# ... existing code ...
    mHighShelf.reset();
    mLowPass.reset();
    for (int b = 0; b < 5; ++b) {
        mMusicEq[b].reset();
        mCachedMusicBandDb[b] = -999.0f;
    }
    mCachedLowCut = -1.0f;
    mCachedBass = -999.0f;
    mCachedMid = -999.0f;
    mCachedTreble = -999.0f;
    mCachedHighCut = -1.0f;
    updateBiquadsIfNeeded();
# ... existing code ...
    mSmoothedGain = mMicGain.load(std::memory_order_relaxed);
    mSmoothedMute = mMuted.load(std::memory_order_relaxed) ? 0.0f : 1.0f;
    mSmoothedMonitor = mMonitorOut.load(std::memory_order_relaxed) ? 1.0f : 0.0f;
    mSmoothedMusicGain = mMusicGain.load(std::memory_order_relaxed);
    mWasFxActive = mEchoEnabled.load(std::memory_order_relaxed);
# ... existing code ...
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

int32_t OboeDspEngine::pushMusicSamples(const float *samples, int32_t count) {
    if (!samples || count <= 0 || mMusicClearReq.load(std::memory_order_acquire)) {
        return 0;
    }
    const uint32_t w = mMusicWritePos.load(std::memory_order_relaxed);
    const uint32_t r = mMusicReadPos.load(std::memory_order_acquire);
    const uint32_t used = w - r;
    if (used >= kMusicRingSize) return 0;
    const uint32_t freeSpace = kMusicRingSize - used;
    const uint32_t toWrite = std::min<uint32_t>(static_cast<uint32_t>(count), freeSpace);
    for (uint32_t i = 0; i < toWrite; ++i) {
        mMusicRing[(w + i) & kMusicRingMask] = samples[i];
    }
    mMusicWritePos.store(w + toWrite, std::memory_order_release);
    return static_cast<int32_t>(toWrite);
}

void OboeDspEngine::clearMusicBuffer() {
    if (!mRunning.load(std::memory_order_acquire)) {
        const uint32_t w = mMusicWritePos.load(std::memory_order_relaxed);
        mMusicReadPos.store(w, std::memory_order_release);
        mMusicClearReq.store(false, std::memory_order_release);
    } else {
        mMusicClearReq.store(true, std::memory_order_release);
    }
}

DspTelemetry OboeDspEngine::getTelemetry() const {
# ... existing code ...
    if (std::fabs(hc - mCachedHighCut) > 1.0f) {
        computeLowPass(mLowPass, hc, 0.7071f);
        mCachedHighCut = hc;
    }

    static constexpr float kMusicFreqs[5] = { 60.0f, 230.0f, 910.0f, 3600.0f, 12000.0f };
    for (int b = 0; b < 5; ++b) {
        const float db = mMusicBandDb[b].load(std::memory_order_relaxed);
        if (std::fabs(db - mCachedMusicBandDb[b]) > 0.05f) {
            if (b == 0) {
                computeLowShelf(mMusicEq[b], kMusicFreqs[b], db);
            } else if (b == 4) {
                computeHighShelf(mMusicEq[b], kMusicFreqs[b], db);
            } else {
                computePeaking(mMusicEq[b], kMusicFreqs[b], 1.0f, db);
            }
            mCachedMusicBandDb[b] = db;
        }
    }
}
# ... existing code ...
    const bool demoMode = mDemoMode.load(std::memory_order_relaxed);
    const bool musicOnly = mMusicOnly.load(std::memory_order_relaxed);
    const bool muted = mMuted.load(std::memory_order_relaxed);
    const bool monitorOut = mMonitorOut.load(std::memory_order_relaxed);
    const bool muteMusic = mMuteMusic.load(std::memory_order_relaxed);
    const bool musicEqOn = mMusicEqEnabled.load(std::memory_order_relaxed);
    const bool echoOn = mEchoEnabled.load(std::memory_order_relaxed);
# ... existing code ...
    const int32_t maxReadFrames = static_cast<int32_t>(mInputBuffer.size()) / std::max<int32_t>(1, mInChannels);
    const int32_t framesToRead = std::min<int32_t>(numFrames, maxReadFrames);

    if (!demoMode && !musicOnly && mInStream) {
        if (mDrainInputOnStart && mDrainCallbacks > 0) {
# ... existing code ...
    const float sr = static_cast<float>(std::max<int32_t>(1, mSampleRate.load(std::memory_order_relaxed)));
    const float targetGain = mMicGain.load(std::memory_order_relaxed);
    const float targetMute = muted ? 0.0f : 1.0f;
    const float targetMon = (monitorOut && !muted) ? 1.0f : 0.0f;
    const float targetMusicGain = (muted && muteMusic) ? 0.0f : mMusicGain.load(std::memory_order_relaxed);

    if (mMusicClearReq.exchange(false, std::memory_order_acquire)) {
        mMusicReadPos.store(mMusicWritePos.load(std::memory_order_acquire), std::memory_order_release);
        for (int b = 0; b < 5; ++b) mMusicEq[b].reset();
    }
    uint32_t musicRead = mMusicReadPos.load(std::memory_order_relaxed);
    const uint32_t musicWrite = mMusicWritePos.load(std::memory_order_acquire);

    const float gateOpenLin = std::pow(10.0f, gateThreshDb / 20.0f);
# ... existing code ...
    for (int32_t i = 0; i < numFrames; ++i) {
        // 1. Acquire mono input sample (average stereo if device ignored Mono request)
        float raw = 0.0f;
        if (demoMode) {
            raw = nextDemoSample();
        } else if (!musicOnly && i < framesRead) {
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
        mSmoothedMusicGain += 0.01f * (targetMusicGain - mSmoothedMusicGain);

        float x = raw * mSmoothedGain;
# ... existing code ...
            y = static_cast<float>(shifted);
        }

        // 6.5 Backing-Track Music Sample -> 5-Band Music EQ -> Clean Mix (bypasses mic Echo/Shift)
        float musicRaw = 0.0f;
        if (musicRead != musicWrite) {
            musicRaw = mMusicRing[musicRead & kMusicRingMask];
            ++musicRead;
        }
        float musicOut = musicRaw * mSmoothedMusicGain;
        if (musicEqOn) {
            for (int b = 0; b < 5; ++b) {
                musicOut = mMusicEq[b].process(musicOut);
            }
        }

        float mixed = (y * mSmoothedMonitor) + musicOut;

        // 7. Zero-latency soft limiter (protects speakers from combined mic+music clipping)
        if (limiter) {
            const float absY = std::fabs(mixed);
            if (absY > 0.75f) {
                const float sign = (mixed >= 0.0f) ? 1.0f : -1.0f;
                const float excess = (absY - 0.75f) / 0.25f;
                mixed = sign * (0.75f + 0.23f * std::tanh(excess));
            }
        } else {
            mixed = std::clamp(mixed, -1.0f, 1.0f);
        }

        if (std::fabs(mixed) >= 0.96f) {
            clipped = true;
        }

        const float outSample = mixed;
        outSqSum += outSample * outSample;
# ... existing code ...
    mMusicReadPos.store(musicRead, std::memory_order_release);

    const float denom = static_cast<float>(std::max<int32_t>(1, numFrames));
# ... existing code ...
JNIEXPORT jboolean JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeStart(
        JNIEnv *, jobject, jboolean demoMode, jboolean hwAec, jboolean musicOnly) {
    return gEngine.start(demoMode == JNI_TRUE, hwAec == JNI_TRUE, musicOnly == JNI_TRUE) ? JNI_TRUE : JNI_FALSE;
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeStop(JNIEnv *, jobject) {
# ... existing code ...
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

JNIEXPORT jint JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeGetMusicFreeFrames(JNIEnv *, jobject) {
    return gEngine.getMusicFreeFrames();
}

JNIEXPORT jint JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativePushMusicSamples(
        JNIEnv *env, jobject, jfloatArray samples, jint count) {
    if (samples == nullptr || count <= 0) return 0;
    const jsize arrLen = env->GetArrayLength(samples);
    const int32_t safeCount = std::min<int32_t>(count, static_cast<int32_t>(arrLen));
    if (safeCount <= 0) return 0;
    jfloat *ptr = env->GetFloatArrayElements(samples, nullptr);
    if (ptr == nullptr) return 0;
    const int32_t written = gEngine.pushMusicSamples(ptr, safeCount);
    env->ReleaseFloatArrayElements(samples, ptr, JNI_ABORT);
    return written;
}

JNIEXPORT void JNICALL
Java_com_miipro_micdsp_NativeAudioEngine_nativeClearMusicBuffer(JNIEnv *, jobject) {
    gEngine.clearMusicBuffer();
}

JNIEXPORT jdoubleArray JNICALL
# ... existing code ...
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
# ... existing code ...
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
    external fun nativeGetMusicFreeFrames(): Int
    external fun nativePushMusicSamples(samples: FloatArray, count: Int): Int
    external fun nativeClearMusicBuffer()
    external fun nativeGetTelemetry(): DoubleArray
}
""",
# ... existing code ...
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
import java.nio.ByteOrder
import java.util.Locale
import java.util.concurrent.atomic.AtomicBoolean
import java.util.concurrent.atomic.AtomicLong
import kotlin.math.log10
import kotlin.math.max
import kotlin.math.min

/**
 * Mii Pro Mic DSP — Native Low-Latency Console (Kotlin + C++ Oboe/AAudio).
# ... existing code ...
    // Engine & DSP State
    private var isRunning = false
    private var isDemo = false
    private var isMusicOnlyEngine = false
    private var isMuted = false
    private var monitorOut = true
    private var hwAecEnabled = false
# ... existing code ...
    private var freqShiftEnabled = false
    private var gateEnabled = false
    private var gateThresholdDb = -40
    private var highCutHz = 16000

    // Music Player & 5-Band Music EQ State
    private var musicVolume = 80
    private var muteMusic = false
    private var musicEqEnabled = true
    private var musicPreset = "flat"
    private val musicBandDb = intArrayOf(0, 0, 0, 0, 0)
    private var currentSampleRate = 48000

    // Background PCM Music Decoder State
    private var selectedMusicUri: Uri? = null
    private var selectedMusicName = "ยังไม่ได้เลือกไฟล์เพลง"
    private val isMusicPlaying = AtomicBoolean(false)
    private val musicStopReq = AtomicBoolean(false)
    private val musicSeekReqUs = AtomicLong(-1L)
    private val musicPosUs = AtomicLong(0L)
    private val musicDurationUs = AtomicLong(0L)
    private var musicDecoderThread: Thread? = null
    private var isUserSeekingMusic = false

    private var isSyncingUi = false
# ... existing code ...
    private lateinit var trebleSeek: SeekBar
    private lateinit var trebleVal: TextView
    private lateinit var limiterSwitch: SwitchCompat

    // Music Player & Music EQ controls
    private lateinit var musicPickBtn: Button
    private lateinit var musicPlayBtn: Button
    private lateinit var musicTrackTitle: TextView
    private lateinit var musicTimeText: TextView
    private lateinit var musicSeekBar: SeekBar
    private lateinit var musicVolSeek: SeekBar
    private lateinit var musicVolVal: TextView
    private lateinit var muteMusicSwitch: SwitchCompat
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
            toast("ไม่ได้รับอนุญาตไมโครโฟน — ลองกดโหมดทดสอบ (Demo) หรือเล่นเพลงได้ครับ")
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
# ... existing code ...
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
# ... existing code ...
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
# ... existing code ...
        limiterSwitch = addSwitchRow(eqCard, "กันเสียงแตก (Soft Limiter)", colGreen) { checked ->
            limiterEnabled = checked
            pushEqParams(); savePrefs(); syncUi()
        }
        root.addView(eqCard, lpCard())

        // 8.5 Backing Track Player & 5-Band Music EQ (Manual + Presets)
        val musicCard = makeCard(colCard, Color.parseColor("#2A6B4A"))
        val musicHead = LinearLayout(this).apply {
            orientation = LinearLayout.HORIZONTAL
            gravity = Gravity.CENTER_VERTICAL
        }
        val musicTitleCol = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            layoutParams = LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f)
        }
        musicTitleCol.addView(sectionTitle("ตัวเล่นเพลง & EQ ปรับเสียงเพลง", colGreen))
        musicTitleCol.addView(TextView(this).apply {
            text = "ปรับ EQ เพลงแยกจากไมค์ (ทั้งพรีเซ็ตและแมนนวล 5 แบนด์)"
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

        // Transport Box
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

        // Music EQ Header + Enable Switch + Reset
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
        musicCard.addView(mEqHeader, lpMatch(topMarginDp = 4, bottomMarginDp = 6))

        musicEqSwitch = addSwitchRow(musicCard, "เปิดใช้งาน EQ เพลง (Music EQ ON/OFF)", colGreen) { checked ->
            musicEqEnabled = checked
            pushMusicParams(); savePrefs(); syncUi()
        }

        // 6 One-Tap Music EQ Presets (2 columns x 3 rows)
        val mPresets = listOf(
            Triple("flat", "ปกติ (Flat)", intArrayOf(0, 0, 0, 0, 0)),
            Triple("bass", "เบสแน่น (Bass)", intArrayOf(6, 3, 0, 1, 2)),
            Triple("karaoke", "คาราโอเกะ (ลดเสียงร้อง)", intArrayOf(2, 1, -5, -4, 3)),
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

        // 5 Manual Music EQ Band Sliders (-12 dB to +12 dB)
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
            text = "รีเซ็ต EQ เพลงเป็น 0 dB (Flat)"
            isAllCaps = false
            textSize = 11.5f
            setTextColor(colMuted)
            background = roundBg(Color.parseColor("#222630"), colBorder, 8)
            setPadding(dp(12), dp(8), dp(12), dp(8))
            setOnClickListener {
                applyMusicPreset("flat", "ปกติ (Flat)", intArrayOf(0, 0, 0, 0, 0))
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
                for (b in 0 until 5) musicBandDb[b] = 0
                pushAllParams(); savePrefs(); syncUi()
                toast("รีเซ็ตค่าทั้งหมดเรียบร้อยแล้ว")
            }
        }
        root.addView(resetAllBtn, lpMatch())

        setContentView(scroll)
    }

    // -------------------------------------------------------------------------
    // Audio Engine & Music Playback Controls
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
        levelMeterView.updateLevels(0f, 0f)
        inputDbText.text = "IN: -∞ dB"
        outputDbText.text = "OUT: -∞ dB"
        clipBadge.visibility = View.GONE
        syncUi()
    }

    private fun onMusicFileSelected(uri: Uri) {
        try {
            contentResolver.takePersistableUriPermission(
                uri, android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION
            )
        } catch (_: Throwable) {
        }
        selectedMusicUri = uri
        selectedMusicName = queryDisplayName(uri)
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
            musicDecoderThread?.join(300L)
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
                    trackFormat.getInteger(MediaFormat.KEY_SAMPLE_RATE)
                } else {
                    44100
                }
                var srcChannels = if (trackFormat.containsKey(MediaFormat.KEY_CHANNEL_COUNT)) {
                    trackFormat.getInteger(MediaFormat.KEY_CHANNEL_COUNT)
                } else {
                    2
                }
                var pcmEncoding = AudioFormat.ENCODING_PCM_16BIT

                codec = MediaCodec.createDecoderByType(mime)
                codec.configure(trackFormat, null, null, 0)
                codec.start()

                val info = MediaCodec.BufferInfo()
                var sawInputEos = false
                var monoScratch = FloatArray(8192)
                var resampleScratch = FloatArray(16384)
                var resamplePhase = 0.0
                var prevSample = 0.0f

                while (!musicStopReq.get()) {
                    val seekTarget = musicSeekReqUs.getAndSet(-1L)
                    if (seekTarget >= 0L) {
                        engine.nativeClearMusicBuffer()
                        extractor.seekTo(seekTarget, MediaExtractor.SEEK_TO_CLOSEST_SYNC)
                        codec.flush()
                        sawInputEos = false
                        resamplePhase = 0.0
                        prevSample = 0.0f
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
                            srcRate = outFmt.getInteger(MediaFormat.KEY_SAMPLE_RATE)
                        }
                        if (outFmt.containsKey(MediaFormat.KEY_CHANNEL_COUNT)) {
                            srcChannels = max(1, outFmt.getInteger(MediaFormat.KEY_CHANNEL_COUNT))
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
                                val frameCount = info.size / (bytesPerSample * ch)
                                if (frameCount > 0) {
                                    if (monoScratch.size < frameCount) {
                                        monoScratch = FloatArray(frameCount * 2)
                                    }
                                    if (pcmEncoding == AudioFormat.ENCODING_PCM_FLOAT) {
                                        val fb = outBuf.asFloatBuffer()
                                        for (f in 0 until frameCount) {
                                            var sum = 0f
                                            for (c in 0 until ch) sum += fb.get()
                                            monoScratch[f] = sum / ch
                                        }
                                    } else {
                                        val sb = outBuf.asShortBuffer()
                                        for (f in 0 until frameCount) {
                                            var sum = 0f
                                            for (c in 0 until ch) sum += sb.get() / 32768.0f
                                            monoScratch[f] = sum / ch
                                        }
                                    }

                                    val dstRate = max(8000, currentSampleRate)
                                    if (srcRate == dstRate) {
                                        pushAllToRing(monoScratch, frameCount)
                                    } else {
                                        val step = srcRate.toDouble() / dstRate.toDouble()
                                        val estOut = ((frameCount / step) + 8).toInt()
                                        if (resampleScratch.size < estOut) {
                                            resampleScratch = FloatArray(estOut * 2)
                                        }
                                        var outCount = 0
                                        while (resamplePhase < frameCount.toDouble() && outCount < resampleScratch.size) {
                                            val idx0 = resamplePhase.toInt()
                                            val frac = (resamplePhase - idx0).toFloat()
                                            val s0 = if (idx0 == 0) prevSample else monoScratch[idx0 - 1]
                                            val s1 = monoScratch[idx0]
                                            resampleScratch[outCount++] = s0 + (s1 - s0) * frac
                                            resamplePhase += step
                                        }
                                        resamplePhase -= frameCount.toDouble()
                                        if (resamplePhase < 0.0) resamplePhase = 0.0
                                        prevSample = monoScratch[frameCount - 1]
                                        if (outCount > 0) {
                                            pushAllToRing(resampleScratch, outCount)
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
                            prevSample = 0.0f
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

    private fun pushAllToRing(samples: FloatArray, count: Int) {
        var offset = 0
        while (offset < count && !musicStopReq.get() && isMusicPlaying.get()) {
            val remaining = count - offset
            val slice = if (offset == 0) samples else samples.copyOfRange(offset, count)
            val pushed = engine.nativePushMusicSamples(slice, remaining)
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

    private fun applyMusicPreset(key: String, label: String, bands: IntArray) {
        musicPreset = key
        musicEqEnabled = true
        for (b in 0 until min(5, bands.size)) {
            musicBandDb[b] = bands[b].coerceIn(-12, 12)
        }
        pushMusicParams()
        savePrefs()
        syncUi()
        toast("ใช้ EQ เพลง: $label")
    }
# ... existing code ...
    private fun pushAntiFeedbackParams() {
        if (!engine.isLoaded) return
        engine.nativeSetAntiFeedbackParams(
            freqShiftEnabled, gateEnabled, gateThresholdDb.toFloat(), highCutHz.toFloat()
        )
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

    private fun pushAllParams() {
        if (!engine.isLoaded) return
        engine.nativeSetMute(isMuted)
        engine.nativeSetMonitorOut(monitorOut)
        engine.nativeSetDemoMode(isDemo)
        pushEchoParams()
        pushEqParams()
        pushAntiFeedbackParams()
        pushMusicParams()
    }
# ... existing code ...
        val running = t[0] > 0.5
        val isAAudio = t[1] > 0.5
        val isExcl = t[2] > 0.5
        val sr = t[3].toInt()
        if (sr > 0) currentSampleRate = sr
        val burst = t[4].toInt()
# ... existing code ...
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
# ... existing code ...
            if (clipped && !isMuted) {
                lastClipShownMs = System.currentTimeMillis()
                clipBadge.visibility = View.VISIBLE
            } else if (System.currentTimeMillis() - lastClipShownMs > 600L) {
                clipBadge.visibility = View.GONE
            }
        }

        if (selectedMusicUri != null && !isUserSeekingMusic) {
            val dur = musicDurationUs.get()
            val pos = musicPosUs.get()
            musicTimeText.text = "${formatUs(pos)} / ${formatUs(dur)}"
            if (dur > 0L) {
                musicSeekBar.progress = ((pos * 1000L) / dur).toInt().coerceIn(0, 1000)
            }
        }
    }

    private fun formatUs(us: Long): String {
        val totalSec = max(0L, us / 1_000_000L)
        val m = totalSec / 60L
        val s = totalSec % 60L
        return String.format(Locale.US, "%02d:%02d", m, s)
    }
# ... existing code ...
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
# ... existing code ...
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
        musicEqSwitch.isChecked = musicEqEnabled

        val presetNames = mapOf(
            "flat" to "พรีเซ็ต: ปกติ (Flat)",
            "bass" to "พรีเซ็ต: เบสแน่น",
            "karaoke" to "พรีเซ็ต: คาราโอเกะ",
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
# ... existing code ...
            putBoolean("limiterEnabled", limiterEnabled)
            putBoolean("freqShiftEnabled", freqShiftEnabled)
            putBoolean("gateEnabled", gateEnabled)
            putInt("gateThresholdDb", gateThresholdDb)
            putInt("highCutHz", highCutHz)
            putInt("musicVolume", musicVolume)
            putBoolean("muteMusic", muteMusic)
            putBoolean("musicEqEnabled", musicEqEnabled)
            putString("musicPreset", musicPreset)
            for (b in 0 until 5) {
                putInt("musicBand_$b", musicBandDb[b])
            }
            apply()
        }
    }

    private fun loadPrefs() {
        val p = getSharedPreferences("mii_pro_dsp_prefs", Context.MODE_PRIVATE)
# ... existing code ...
        limiterEnabled = p.getBoolean("limiterEnabled", true)
        freqShiftEnabled = p.getBoolean("freqShiftEnabled", false)
        gateEnabled = p.getBoolean("gateEnabled", false)
        gateThresholdDb = p.getInt("gateThresholdDb", -40).coerceIn(-60, -15)
        highCutHz = p.getInt("highCutHz", 16000).coerceIn(3000, 16000)
        musicVolume = p.getInt("musicVolume", 80).coerceIn(0, 150)
        muteMusic = p.getBoolean("muteMusic", false)
        musicEqEnabled = p.getBoolean("musicEqEnabled", true)
        musicPreset = p.getString("musicPreset", "flat") ?: "flat"
        for (b in 0 until 5) {
            musicBandDb[b] = p.getInt("musicBand_$b", 0).coerceIn(-12, 12)
        }
    }
# ... existing code ...
