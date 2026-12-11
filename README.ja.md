# Windows 向け日本語ライブ字幕・簡体字中国語翻訳

[简体中文](README.md)

日本語の音声を文字起こしし、簡体字中国語の訳をリアルタイムで表示する Windows アプリです。字幕ウィンドウには、現在の訳と対応する日本語字幕、直近 5 件の確定訳が表示されます。ウィンドウは既定で最前面に表示され、移動やサイズ変更ができます。

## セットアップ

Tkinter を含む Python 3.12 を用意し、リポジトリのフォルダーで次のコマンドを実行します。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`Start.cmd` をダブルクリックします。右上の「模型设置」（モデル設定）で「转写模型」（文字起こしモデル）と「翻译模型」（翻訳モデル）を選び、保存してから字幕ウィンドウを開き直します。初期設定は文字起こしが **Parakeet JA 0.6B CTC INT8**、翻訳が **DeepSeek Flash** です。

DeepSeek で翻訳や要約を行う場合は、右上の「API 密钥」から API キーを登録します。キーは現在の Windows ユーザーで暗号化され、`.runtime` に保存されます。環境変数 `DEEPSEEK_API_KEY` や `.\Launch.ps1 -Configure` も利用できます。別の PC や Windows ユーザーではキーを登録し直してください。

### Windows 標準のライブ キャプションを使う

ライブ キャプションに対応した Windows 11 と日本語の音声認識用言語ファイルが必要です。

1. `Win + Ctrl + L` で Windows のライブ キャプションを開き、キャプションの言語を日本語に設定します。
2. 対面での会話など、マイクで拾った音声も文字起こしする場合は、歯車メニューの「環境設定」から「マイク オーディオを含める」をオンにします。ライブ キャプションを開き直したときも設定を確認してください。
3. 本アプリの文字起こしモデルで「Windows 自带实时字幕」を選び、保存してから `Start.cmd` で開き直します。接続後も Windows 側のライブ キャプションは開いたままにします。

[Microsoft のライブ キャプションの使い方](https://support.microsoft.com/ja-jp/accessibility/windows/use-live-captions-to-better-understand-audio)

### NVIDIA GPU で文字起こし・翻訳する

Parakeet と Nemotron は Windows の既定の再生デバイスから音声を取り込み、CUDA で日本語を文字起こしします。Parakeet は Silero VAD で発話の区切りを検出し、発話中は約 1.25 秒間隔で暫定の文字起こしを更新します。Nemotron は末尾の無音 1.2 秒や発話長 20 秒を区切りの判定に使います。

Python 3.12 x64 を使います。ローカル文字起こしには CUDA 12.8 と cuDNN 9 が必要です。対応する cuDNN DLL は `.runtime/cudnn` に配置できます。

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-local.txt
```

- **Parakeet** を使う場合は、[Parakeet JA CTC INT8](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/offline-ctc/nemo/japanese.html) を `.runtime/models` に展開します。モデルのフォルダー名を保ち、その中に [silero_vad.onnx](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx) を置きます。
- **Nemotron** を使う場合は、[Nemotron 3.5 ASR 0.6B の多言語 560 ms INT8 版](https://k2-fsa.github.io/sherpa/onnx/nemo/nemotron-streaming.html) を `.runtime/models` に展開し、モデルのフォルダー名を保ちます。
- **Hy-MT3** で翻訳する場合は、[Hy-MT3-7B Q4_K_M](https://huggingface.co/tencent/Hy-MT3-7B-GGUF) の重みを `.runtime/models/Hy-MT3-7B-Q4_K_M.gguf` として配置し、[llama.cpp の Windows CUDA 版](https://github.com/ggml-org/llama.cpp/releases/tag/b12676) の `llama-server.exe` と付属 DLL を `.runtime/llama` に置きます。モデルの全レイヤーを GPU に読み込める環境が必要です。

## 翻訳の方針

1. **話の途中でも暫定訳を出す。** 日本語字幕の更新が短時間落ち着いたときや、発話が続いて一定量のテキストがたまったときに、そこまでの内容を翻訳します。認識結果に続きが追加されたときは、次の訳が届くまで表示中の暫定訳を残します。表示中の訳に対応する日本語が訂正されたときは、古い訳を隠して新しい訳を待ちます。
2. **区切りで確定する。** 文末の句読点や改行などで区切ります。Windows の字幕では字幕の更新が止まったときも区切り、ローカル文字起こしではモデルから発話の確定通知が届いたときも区切ります。暫定訳の元になった日本語と確定時の日本語が同じなら、その訳を再利用します。日本語が変わった場合は確定した文を翻訳します。
3. **直前の確定済み日本語を文脈として使う。** どちらの翻訳モデルにも、直前の確定済み字幕があれば文脈として渡します。モデルには今回の部分だけを簡体字中国語に訳し、人名・数字・否定を保ち、言いかけの文は発話済みの内容まで訳すよう指示します。DeepSeek には時刻・条件・因果関係も保ち、意味を確かめられない箇所を `【原文不清】` と示すよう指示します。

| 翻訳モデル | 処理場所と送信内容 |
| --- | --- |
| DeepSeek Flash | 今回の日本語字幕と、あれば直前の確定済み日本語字幕を `api.deepseek.com` に送信します。 |
| Hy-MT3-7B Q4_K_M | 同じ範囲のテキストを PC 内の `llama-server` に渡し、CUDA で翻訳します。 |

## 1 分ごとの要約と保存

リアルタイム翻訳とは別に、60 秒ごとに、その区間内で確定した日本語字幕と中国語訳を組にして処理します。DeepSeek の API キーが設定されている場合は、翻訳モデルの選択にかかわらず、その日中テキストを DeepSeek Flash に送り、日本語字幕を基準にした簡体字中国語の要点と対象時間を表示します。字幕の処理を PC 内で完結させるには、翻訳モデルに Hy-MT3 を選び、DeepSeek の API キーを設定せずに使います。その場合も確定訳は保存されます。

確定した日中の字幕は `.runtime/transcripts` に区間ごとの JSON として保存します。区間の切り替わり後に確定した字幕は次の回に入り、確定した字幕がない区間では直前の要約が残ります。ウィンドウを閉じると、その時点までに確定した字幕も保存されます。人名や時刻、条件などは日本語字幕と実際の発言を照合してください。

## 動作確認

- `.\Launch.ps1 -Check` は、内蔵の例文を DeepSeek に送り、訳と処理時間を表示します。
- `.\.venv\Scripts\python.exe -B captions.py --probe 5` は、Windows ライブ キャプションへの接続と、空でない字幕の更新回数を調べます。
