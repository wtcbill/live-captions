# 课前讲义导入技能 · prepare-caption-handout

配合 [live-captions 日中实时课堂字幕](https://github.com/wtcbill/live-captions) 和 Codex 使用。课前由 Codex 阅读讲义，生成日中术语、常见误识别写法和带页码的公式提示。上课时由字幕程序加载这些内容。ZIP 只包含技能、读取脚本和说明，不含字幕程序或模型。

## 安装到字幕项目

完整仓库已经内置此技能。如果项目中已有 `.agents/skills/prepare-caption-handout/SKILL.md`，可以直接使用。单独下载适用于缺少该目录的项目副本。

1. 按[主项目说明](https://github.com/wtcbill/live-captions#readme)准备 Windows 字幕程序。项目根目录应包含 `Start.cmd`、`handout_import.py` 和 `handout.py`。
2. 将 `prepare-caption-handout.zip` 中的整个 `prepare-caption-handout` 文件夹放入项目根目录的 `.agents/skills/` 下。不要再套一层同名文件夹。已有本地修改时先比较差异。
3. 在 Codex 中打开该项目，新建会话。读取脚本使用装有 `pypdfium2` 和 `Pillow` 的 Python，处理 PPT 或 PPTX 还需 LibreOffice。脚本按上述目录定位项目，命令示例见同目录的 `SKILL.md`。

## 配合使用

**课前**　在项目会话附上 PDF、PPT 或 PPTX，发送下面这句话。

> 请用 $prepare-caption-handout 为今天的实时字幕准备这份讲义，核对公式并更新日中词表。

如果只想检查内容，可追加“只预览，不写入”。同课可指定上一讲继承术语与别名，当前讲义的页码和公式单独核对。

**上课**　确认写入并回读成功后，双击 `Start.cmd`，点击「导入讲义」，选择刚才的原件或生成的 JSON。窗口显示讲义名即加载成功。使用 Parakeet JA 且讲义匹配布尔代数时，旁边还会显示「公式纠错」。日文栏保留识别原文，纠错作用于翻译输入。

**更新**　词表保存在项目内的 `.runtime/handouts/<SHA-256>.json`。同一文件改名仍能配对，内容改变后需重新备课。已加载时点击讲义名旁的 ×，再重新选择。请保留本地词表，勿随技能包公开分发课堂材料。
