# 日中实时课堂字幕

**简体中文** · [日本語](README.ja.md)

**[▶ 打开在线演示 · 五分钟课堂字幕静音回放](https://wtcbill.github.io/live-captions/)**　《論理学2》第 5 回 14:45–19:45。按实测时间回看临时字幕和中文定稿，对照使用讲义前后的译文。无需安装，不含音频。

在 Windows 上听日语课时，把老师的日文原话和简体中文译文放在同一个置顶窗口。可以暂停滚动、回看前文，也可以在课前导入术语和公式。窗口可拖动、缩放。

| 使用场景 | 转写模型 | 声音来源 |
| --- | --- | --- |
| 教室里听老师说话 | Windows 自带实时字幕 | 在 Windows 实时字幕中开启麦克风音频 |
| 在电脑上看点播课 | Parakeet JA 或 Nemotron | Windows 默认播放设备的声音 |
| 本地转写和翻译 | Parakeet JA 或 Nemotron，搭配 Hy-MT3 | 默认播放设备。要让摘要也保持离线，请勿配置 DeepSeek 密钥 |

## 这次更新了什么

- **读到一半可以回看。** 原先只显示当前译文和最近五段前文。现在可以浏览本次会话的日中对照。向上滚动或点「暂停滚动」后，后台继续转写、翻译和保存。点「返回实时」追到最新一句。
- **减少整句反复改写。** 本地转写连续两次一致的开头达到长度要求后，才会发起临时翻译。草稿中的句号不再单独触发定稿。浅蓝色表示临时译文，白色表示定稿。
- **单独保存日文。** 识别定稿先写入日文记录，再调度翻译。即使翻译队列积压或请求失败，仍能回查日文。
- **支持课前备课。** 讲义词表可校正翻译输入。公式栏显示最近匹配的讲义内容与页码。新增 Agent 技能和增量写入接口，支持 PDF、PPT 和 PPTX。

### 十分钟课堂回放

使用同一段日语布尔代数课程录音，按原速把音频送入 Parakeet JA 和 Hy-MT3，记录字幕窗口的文字变化。三次测试都使用相同的本地模型。下表只统计最新一行中文，包含正常追加文字。

| 指标 | 原版 | 连续字幕 | 连续字幕＋讲义 |
| --- | ---: | ---: | ---: |
| 临时译文撤下后等待更新的次数 | 117 | 15 | 15 |
| 累计等待（秒） | 69.5 | 26.6 | 27.6 |
| 显示不足 1 秒就变化的次数 | 177 | 14 | 14 |
| 持续显示时间中位数（秒） | 0.81 | 3.02 | 2.99 |
| 中文回跳（A → B → A） | 26 | 0 | 0 |
| 首条中文出现（秒） | 1.83 | 4.28 | 4.41 |
| 单次最长等待（秒） | 1.66 | 4.47 | 4.64 |

连续字幕减少了闪烁和回跳，代价是首条中文出现较晚，个别句子等得更久。等待期间仍可阅读前文。回跳统计可能包含自然重复。

加讲义前后，77 条日文定稿逐条相同。词表调整了 11 条翻译输入，17 条匹配到讲义提示。例如，原先译成“保限”的词改为“补元”。词表用这段录音中的已知误识别做过校订。结果仅反映该样本，尚未测量教室噪声和麦克风距离的影响。

## 首次运行

在项目根目录打开 PowerShell。使用带 Tkinter 的 Python 3.12 x64。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

双击 [Start.cmd](Start.cmd)。默认使用 **Parakeet JA 转写、DeepSeek Flash 翻译**。只有基础依赖时，请先进入「模型设置」，在「转写模型」选择「Windows 自带实时字幕」。在「翻译模型」选择需要的后端，保存后关闭字幕窗口，再次启动。

### 教室麦克风

1. 在支持实时字幕的 Windows 11 上按 `Win + Ctrl + L`，选择日语并按提示准备语音识别语言包。
2. 在齿轮菜单的「首选项」中开启「包括麦克风音频」。每次重新打开 Windows 实时字幕都要确认这个开关。
3. 保持 Windows 实时字幕窗口打开，等本应用显示已连接。双屏教室可将字幕窗口拖到第二块屏幕。

### 翻译与密钥

- **DeepSeek Flash** 将当前日文、可用的前一句日文及匹配的术语提示发送到 `api.deepseek.com`。点右上角「API 密钥」保存密钥，或使用 `DEEPSEEK_API_KEY` 环境变量、`.\Launch.ps1 -Configure`。保存的密钥由当前 Windows 账户加密，换账户或电脑后需要重新配置。
- **Hy-MT3** 将相同范围的文本交给本机 `llama-server`。**只要已配置 DeepSeek 密钥，分钟摘要仍会发送日中对照文本**。使用本地翻译且不配置密钥时，仍可保存字幕。

### NVIDIA 本地模型

本地转写需要 CUDA 12.8 和 cuDNN 9。可将 cuDNN DLL 放在 `.runtime/cudnn`。在基础环境中追加安装：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-local.txt
```

按所选后端准备文件。转写模型解压到 `.runtime/models`，保留原目录名。

- [Parakeet JA 0.6B CTC INT8](https://k2-fsa.github.io/sherpa/onnx/pretrained_models/offline-ctc/nemo/japanese.html) 的目录内还需放入 [silero_vad.onnx](https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx)。发言期间约每 1.25 秒尝试更新识别草稿。
- [Nemotron 3.5 ASR 0.6B 多语 560 ms INT8](https://k2-fsa.github.io/sherpa/onnx/nemo/nemotron-streaming.html) 使用 1.2 秒尾部停顿和 20 秒最大发言长度作为分段条件。
- 本地翻译需要 [Hy-MT3 权重](https://huggingface.co/tencent/Hy-MT3-7B-GGUF)，文件路径为 `.runtime/models/Hy-MT3-7B-Q4_K_M.gguf`。将 [llama.cpp Windows CUDA 版](https://github.com/ggml-org/llama.cpp/releases/tag/b12676) 的 `llama-server.exe` 和配套 DLL 放入 `.runtime/llama`。显存需要容纳全部模型层。

## 课前导入讲义

**[单独下载讲义导入 Skill（ZIP）](https://github.com/wtcbill/live-captions/releases/download/skill-v1.0.0/prepare-caption-handout.zip)** · [安装与配合使用](.agents/skills/prepare-caption-handout/README.md)

完整仓库已内置此技能。单独安装时，把压缩包中的 `prepare-caption-handout` 文件夹放到本项目的 `.agents/skills/` 下。技能配合 Codex 和本项目的导入脚本备课，字幕程序负责上课时加载词表。仅下载技能无法运行字幕。

1. 在本仓库的 Agent 会话中附上课件，说明“用这份讲义准备今天的实时字幕”。同一课程可指定上一讲，继承术语和误识别写法。本讲公式和页码单独核对。
2. [课前字幕词表技能](.agents/skills/prepare-caption-handout/SKILL.md)逐页整理内容，核对否定横线、上下标和单位。读取器使用 `pypdfium2` 和 Pillow，PowerPoint 另需 LibreOffice。技能示例使用 Codex 自带的 Python，其他环境请替换解释器路径。
3. 在字幕窗口点「导入讲义」，选择原课件或配套 JSON。点击讲义名旁的 × 可卸载。更新词表后重新选择，选择仅在本次会话生效。

使用 **Parakeet JA** 时，导入布尔代数讲义后，讲义名旁会显示「公式纠错」。应用根据标题、术语和公式主题判断是否启用，例如标题含「ブール代数」，或词表同时包含「論理積」和「論理和」。它会结合上下文修正幂等律、补元律、交换律等术语和算式，例如把 `A×Aの飛定は0` 修成 `A×¬Aは0`。优先显示讲义已核对的页码，内置公式提示不标页码。卸载后停止对新字幕纠错，原词表文件不变。其他课程仍使用各自的词表。

应用按原件 SHA-256 查找 `.runtime/handouts/<摘要>.json`。修改课件后需要重新配对。日文栏保留识别原文，纠错作用于翻译输入。讲义栏可能保留前几句话匹配的公式。例如老师说 `A × ¬A` 时，若识别漏掉否定，字幕仍可能出错。请核对公式、数字、人名和截止时间。

### 手动准备或增量更新

可以将以下内容保存为 UTF-8 JSON，在窗口中直接选择。每条术语依次列出中文译名和可选的误识别写法。提示依次列出主题、显示内容和触发词，多条匹配时取第一条。

```json
{
  "title": "論理学2",
  "terms": {"同一律": ["同一律", "同一率"]},
  "cards": [["同一律", "第 10 页 · 同一律　A + 0 = A", "同一律", "A+0"]]
}
```

批量更新使用 [handout_import.py](handout_import.py)。`inspect` 返回文件摘要和现有词表，`preview` 预检增量，`apply` 备份已有版本并写入、回读验证。重复导入相同内容不会重复写入。译名、别名归属或提示触发词冲突时停止写入。增量 JSON 的字段示例和 `--base` 用法见[技能说明](.agents/skills/prepare-caption-handout/SKILL.md)。

## 翻译、摘要与存档

本地模型按发言结束信号定稿。Windows 字幕还会依据句末标点、换行和停顿分段。普通追加会保留已有临时译文；识别改写了译文对应的日文时，窗口撤下旧译并显示省略号，迟到的旧请求会被丢弃。原文完全相同的定稿可以复用临时译文。

翻译时以最近一条已译定稿的日文作上下文，仅翻译当前片段。提示要求保留人名、数字和否定，未说完的句子只译已表达的内容。DeepSeek 还会收到保留时间、条件、因果关系以及标注 `【原文不清】` 的要求。

每次会话在 `.runtime/transcripts` 下建立独立目录。

| 文件 | 内容 |
| --- | --- |
| `source/recognized.json` | 日文原文和时间。`revised` 表示被修订，`partial` 表示中断时未定稿，`corrected` 和 `reference` 分别记录修正后的输入与讲义提示。 |
| 按时间命名的 JSON | 每分钟保存成功翻译的日中对照。跨分钟完成的译文进入下一段，关窗时保存本分钟已完成的部分。排队过久或翻译失败可能导致中文缺失。 |

分钟摘要独立显示简体中文要点和时间段。没有新定稿时保留上次摘要。摘要不会回写字幕或已保存的档案。

## 验证

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -v
```

- `.\.venv\Scripts\python.exe -B captions.py --probe 5` 检查 Windows 实时字幕连接和非空更新次数。
- `.\Launch.ps1 -Check` 将内置测试句发送给 DeepSeek，显示译文和耗时。
