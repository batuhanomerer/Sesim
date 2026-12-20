# Tını

[![Android](https://github.com/batuhanomerer/Sesim/actions/workflows/android.yml/badge.svg)](https://github.com/batuhanomerer/Sesim/actions/workflows/android.yml)
[![iPhone](https://github.com/batuhanomerer/Sesim/actions/workflows/ios.yml/badge.svg)](https://github.com/batuhanomerer/Sesim/actions/workflows/ios.yml)

Record your own voice and turn a Turkish or English script into a 24 kHz WAV. Tını runs locally on Windows, Android and iPhone. The interface is in Turkish. A new library starts empty. The repository keeps its original Sesim address so existing links continue to work.

![Tını studio with an empty library](docs/windows.png)

<p align="center">
  <img src="docs/Android.png" height="500" alt="Android emulator, empty voice library">
  &nbsp;&nbsp;
  <img src="docs/iPhone.png" height="500" alt="iPhone simulator, empty voice library">
</p>

Both mobile first-launch checks use empty profiles. They check startup and the interface. They do not exercise microphone capture or full synthesis on a physical device.

## Kısa kullanım

1. **Ses profilim** bölümünde okuma dilini ve hedefini seç. 8, 16, 32 ve 64 hedefleri ilerlemeyi gösterir. Herhangi bir hedefi seçtiğinde eski kayıtların korunur. İlk kayıtla deneyebilirsin.
2. Mikrofonu aynı uzaklıkta tut. **Kayda başla** ile bir metni doğal hızında oku. Durdur, dinle ve yalnızca kendi sesini onayla. Farklı cümleler kullan. Bozuk, çok kısık veya gürültülü kayıtları silip yenile.
3. **Metni seslendir** bölümüne bir cümle yaz. İstersen saniye cinsinden süre gir veya doğal hız için boş bırak. **Sesimle oku** düğmesine bas. Her okumada tüm kayıtlar kullanılır.
4. Telefonda ilk okuma için Wi-Fi ve yaklaşık 1,56 GB model indirmesi gerekir. İndirmeden sonra ağ veya bilgisayar bağlantısı gerekmez. Uygulamayı işlem sırasında ön planda tut. Sonucu yeni bir okumadan önce **WAV kaydet** veya paylaş düğmesiyle sakla.

## What each app does

| Feature | Windows | Android and iPhone |
| --- | --- | --- |
| Native interface | Qt / PySide6 | Kotlin / SwiftUI |
| Microphone and local speaker profile | 1–64 takes | 1–64 takes |
| English and Turkish | Independent input and output language | Choose the language before recording or reading |
| Duration and emphasis | FFmpeg tempo and pause adjustment | Waveform overlap and alignment, 75–135% of generated duration |
| Pronunciation | Optional English recognition check and retries | Write numbers, abbreviations and symbols as spoken words |
| Optional English adapter training | Python command below | Uses the local recording profile |
| Output library | WAV history, sample import and dataset ZIP export | Last WAV, export or share before the next render |

Models can take minutes to load or generate audio, especially on phones. Start with a short sentence. Older devices may run out of memory. Review each result before sharing it, especially proper names, numbers and pronunciation. Different devices have separate libraries. There is no automatic sync.

## Windows

If you have the Windows ZIP, extract the entire folder and launch **Tini.exe** beside **_internal**. Click **Modelleri indir** on a fresh computer. The portable app includes its Python runtime. The initial public model download is about 1.7 GB.

To run from source, install 64-bit Python 3.12 with the Python launcher, extract the project, then run **Kur.cmd** once and **Baslat.cmd** to open the desktop app. The original browser version remains available separately through `python studio.py` in the virtual environment. The desktop app opens no server.

To package from source, activate the same virtual environment and run `python -m pip install pyinstaller` followed by `python package_windows.py`. Distribute the entire `dist/Tini` directory. Keep recordings, model weights and private adapters outside the distribution.

## Android

Use an ARM64 phone with Android 8 or newer. A debug APK for testing is available from the artifacts of a successful [Android build](https://github.com/batuhanomerer/Sesim/actions/workflows/android.yml). Sign in to GitHub, open a run and download **Tini-Android-arm64**. Extract the APK and open it on the phone. Test builds signed with different debug keys cannot update each other. Uninstalling removes the app's private data.

For a local build use JDK 17, Gradle 8.9, Python 3.10+, SDK 35, build tools 35.0.0 and Android NDK r27c. Run from the project root with the SDK path set and substitute your NDK path.

```sh
python mobile/prepare.py --ndk /path/to/android-ndk-r27c
gradle -p mobile/android :app:assembleDebug
```

The APK is in `mobile/android/app/build/outputs/apk/debug`. The separate emulator test builds an x86_64 variant in the disposable CI workspace.

## iPhone

The [iOS workflow](https://github.com/batuhanomerer/Sesim/actions/workflows/ios.yml) produces an **unsigned** iPhone archive. Installation on a physical device requires Apple signing. The studio can run independently of a computer after installation. The project targets iOS 16 or later.

On a Mac with Xcode and Python 3.10+, install XcodeGen with `brew install xcodegen` and run `bash mobile/ios/build.sh` from the repository root. Open `mobile/ios/Tini.xcodeproj`, choose your development team in Signing & Capabilities, select a unique bundle identifier and run on the iPhone. The simulator check uses a fresh device and opens the studio without microphone input.

## How the voice profile works

The [reading list](Okuma-Metinleri.txt) contains 64 prompts per language. A take lasts 3–30 seconds. Aim for 8–12 seconds. Record one speaker in a consistent room, with a mix of statements, questions and natural pauses. Extra examples can improve coverage. They can also reduce quality if the microphone changes or speech is distorted. The number of samples does not establish a similarity percentage.

The [desktop engine](voice.py) and [mobile engine](mobile/core/speech.cpp) trim quiet margins and run the speech encoder on overlapping windows up to ten seconds long. Each take contributes equally to the pooled speaker features. They also select contiguous speech tokens paired with their corresponding mel frames. The 240-token budget is shared across the entire profile. Even at 64 takes, every recording contributes. A pretrained Chatterbox Multilingual language model produces speech tokens and a decoder renders the waveform. On phones, the encoder, language model and decoder run in separate stages to reduce peak memory.

The public model locations and SHA-256 checksums are pinned in [models.json](models.json). The build helper prepares a token table and packaged prompts from public resources. It never reads a user's voice directory. The phone downloads the eight required ONNX files directly into app-private storage. On desktop, [reading.py](reading.py) also expands common English abbreviations and numbers. The optional English check uses Whisper to compare words and can try a second reading.

## Optional English adaptation

You can synthesize speech without training. For a more personal English voice, record 2–64 different English takes of 20 seconds or less each. Eight clear takes are a useful starting point. Check that each transcript matches what you actually said. Close the app before training.

Run these commands from the extracted project directory on Windows. The first command installs the optional CPU training dependency. The second replaces any existing personal adapter in the current library.

```powershell
.\.venv\Scripts\python.exe -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe train.py --confirm
```

Training uses labeled speech tokens and frozen model activations to learn a rank-32 correction for six optimization steps. The trainer stores 128 candidates per frame and accumulates gradients in blocks of 256 frames. Training may use several GB of RAM. Restart the studio and compare **Kişisel model** on and off. The adapter applies only to English. New recordings update the shared profile immediately. Rerun training to include them in the adapter. If you edit a transcript, train again to incorporate the correction. Removing a training take through the app removes the adapter.

## Privacy

- Only the legacy browser version starts a loopback server. No account, API key or cloud inference service is needed. Keep this single-user server off the network. Other programs or users with access to your computer may be able to access local files.
- The default library is `%LOCALAPPDATA%\Sesim\Veriler` on Windows or `~/.local/share/Sesim/Veriler` elsewhere. Recordings, transcripts, generated WAVs, and the optional adapter are private. The model cache is in the sibling `Models` directory. Both are outside the checkout.
- **Veri setini kaydet** exports a ZIP with your recordings and transcripts. Keep that ZIP, all downloads and the adapter private. Deleting a take does not erase earlier exports or generated audio.
- Use a separate operating system account for each speaker. Advanced users can set `SESIM_HOME` to a separate private directory outside the source tree before launching or training. Never upload personal profiles. Make clear when shared audio is synthetic.

## Development

Use Python 3.12 in a fresh virtual environment. Run these commands on Windows to bypass the batch launchers.

```sh
python -m pip install -r requirements.txt
python setup_models.py
python test_sesim.py
python desktop.py
```

The tests use generated tones and a temporary library. The setup script downloads public weights and exposes a hidden state for optional training. It never downloads a default voice. If an older project already uses the same local port, set `SESIM_PORT` to a free port.

## Components and credits

[Chatterbox Multilingual](https://huggingface.co/onnx-community/chatterbox-multilingual-ONNX) by Resemble AI, ONNX conversion by ONNX Community, [MIT license](Chatterbox-LICENSE.txt). English word checking uses [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [Whisper base.en](https://huggingface.co/Systran/faster-whisper-base.en). Inference uses [ONNX Runtime](https://github.com/microsoft/onnxruntime) and [Tokenizers](https://github.com/huggingface/tokenizers). Tempo processing uses [FFmpeg](https://ffmpeg.org/) through [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg). The default tempo filter is atempo. The alternative requires a build with Rubber Band support.
