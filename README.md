# Sesim

Turn text into speech using recordings of your own voice. Sesim runs a small web interface on your computer, combines the recordings in one local profile, and exports a WAV file. The interface is in Turkish. Speech generation supports English and Turkish.

**Bring your own voice.** A fresh installation has no recordings, personal model, example speaker or generated narration. You can start with one take. Keep one speaker per library and use only your own voice.

## Windows quick start

1. Install 64-bit Python 3.12 with the Python launcher. Download the repository as a ZIP and extract it to a writable folder.
2. Double-click **Kur.cmd**. This creates a virtual environment, installs Python packages and downloads about 1.7 GB of public model files. Allow several GB of free space. The installer verifies every model file against the pinned SHA-256 values in [models.json](models.json). Rerun it to retry interrupted downloads.
3. Double-click **Baslat.cmd** and keep the console open. The app opens at [127.0.0.1:18763](http://127.0.0.1:18763/). Use a recent Edge or Chrome browser. The default setup uses the CPU. The first generation can take several minutes.
4. Choose a language on the left. Press **Kayıt başlat**, allow microphone access and read a prompt in a quiet room. Aim for 8–12 seconds. You can also import a recording of your own voice with **Ses yükle**.
5. Stop and listen. Correct the transcript, confirm the voice is yours and click **Profile ekle**. Every saved take contributes to the profile. The recording selector only controls playback and editing.
6. Choose the output language on the right. Type a new sentence, for example *The last train leaves the station at seven.* Click **Sesimle oku**, listen and select **WAV indir** to download.
7. To adjust the duration, enter seconds under **Hedef süre**. If the requested speed would cut speech or sound unnatural, use the suggested range. Select **Kapat** when finished.

## Kurulum ve kullanım

Python 3.12 ile önce **Kur.cmd**, ardından **Baslat.cmd** dosyasını çalıştır. İlk kurulumda internet gerekir. Ses üretimi bilgisayarında gerçekleşir. **Kayıt başlat** ile yalnızca kendi sesini kaydet. Dinle, metni düzelt ve **Profile ekle** düğmesine bas. Sağda dili seç, yeni bir cümle yaz ve **Sesimle oku** düğmesine bas. İlk deneme için tek kayıt yeterli. [Okuma metinleri](Okuma-Metinleri.txt) ile profilini genişletebilirsin.

## What happens locally

- The browser records or converts input to 24 kHz mono PCM. Each recording must be 3–30 seconds with enough audible speech. The app accepts up to 32 takes per library.
- [voice.py](voice.py) trims quiet margins and encodes each take in windows of up to ten seconds. It averages each take's features before pooling across recordings. Short contiguous speech-token excerpts stay paired with their corresponding mel frames.
- A pretrained Chatterbox Multilingual model generates speech tokens. The decoder turns those tokens into audio. The general model weights stay fixed.
- [reading.py](reading.py) expands selected English abbreviations and numbers. The optional English check uses Whisper to compare words and may try another reading. If the word errors tie with a trained adapter active, speaker similarity breaks the tie. Listen for errors in names and pronunciation.
- FFmpeg adjusts the tempo and pauses. The input text is limited to 1,500 characters. Reusing the same text and settings lets the app retime the most recent generation.

## Optional English adaptation

You can synthesize speech without training. For a more personal English voice, record 2–32 different English takes of 20 seconds or less each. Eight clear takes are a useful starting point. Check that each transcript matches what you actually said. Close the app before training.

Run these commands from the extracted project directory on Windows. The first command installs the optional CPU training dependency. The second replaces any existing personal adapter in the current library.

```powershell
.\.venv\Scripts\python.exe -m pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe train.py --confirm
```

Training uses labeled speech tokens and frozen model activations to learn a rank-32 correction for six optimization steps. Features are processed in memory. Training may use several GB of RAM. Restart the studio and compare **Kişisel model** on and off. The adapter applies only to English. New recordings update the shared profile immediately. Rerun training to include them in the adapter. If you edit a transcript, train again to incorporate the correction. Removing a training take through the app removes the adapter.

## Privacy

- The server binds to the local loopback address. No account, API key or cloud inference service is needed. Keep this single-user server off the network. Other programs or users with access to your computer may be able to access local files.
- The default library is `%LOCALAPPDATA%\Sesim\Veriler` on Windows or `~/.local/share/Sesim/Veriler` elsewhere. Recordings, transcripts, generated WAVs, and the optional adapter are private. The model cache is in the sibling `Models` directory. Both are outside the checkout.
- **Veri setini indir** exports a ZIP with your recordings and transcripts. Keep that ZIP, all downloads and the adapter private. Deleting a take does not erase earlier exports or generated audio.
- Use a separate operating system account for each speaker. Advanced users can set `SESIM_HOME` to a separate private directory outside the source tree before launching or training. Never upload personal profiles. Make clear when shared audio is synthetic.

## Development

Use Python 3.12 in a fresh virtual environment. The same commands work without the Windows launchers.

```sh
python -m pip install -r requirements.txt
python setup_models.py
python test_sesim.py
python studio.py
```

The tests use generated tones and a temporary library. The setup script downloads public weights and exposes a hidden state for optional training. It never downloads a default voice. If an older project already uses the same local port, set `SESIM_PORT` to a free port.

## Components and credits

[Chatterbox Multilingual](https://huggingface.co/onnx-community/chatterbox-multilingual-ONNX) by Resemble AI, ONNX conversion by ONNX Community, [MIT license](Chatterbox-LICENSE.txt). English word checking uses [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [Whisper base.en](https://huggingface.co/Systran/faster-whisper-base.en). Inference uses [ONNX Runtime](https://github.com/microsoft/onnxruntime) and [Tokenizers](https://github.com/huggingface/tokenizers). Tempo processing uses [FFmpeg](https://ffmpeg.org/) through [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg). The default tempo filter is atempo. The alternative requires a build with Rubber Band support.
