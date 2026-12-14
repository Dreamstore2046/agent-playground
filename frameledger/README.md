# FrameLedger 0.5.0

一个面向 Agent 的本地镜头工具箱。用一份 JSON 描述一个镜头版本，定位内容、检查异常、保存审核依据，并输出能离线打开的审片页。当前是单机试用版，面向恒定帧率短镜头。

[打开演示文件的源码页](examples/FrameLedger.html) · [Agent 操作约定](AGENT.md) · [格式定义](shot.schema.json) · [迭代自查](ITERATIONS.md) · [发布稿](RELEASE.md)

![列车演示](examples/review.png)

下载项目后双击 examples/FrameLedger.html 即可播放。点击橙色区间或问题卡片定位，切换 R2 保留时间，点视觉检查查看依据。HTML 内嵌静音代理、标注、审核状态和模型判断，分享它即分享这些内容。演示均为原创合成素材。

## 首次运行

Python 3.11+，在项目目录运行。Windows PowerShell 示例，macOS/Linux 将 .venv/Scripts/python 换成 .venv/bin/python。

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
.venv/Scripts/python fl.py demo
.venv/Scripts/python fl.py history
.venv/Scripts/python fl.py qc 1
.venv/Scripts/python fl.py find 落日
.venv/Scripts/python fl.py cut 2 48 88 work/clip.mp4
.venv/Scripts/python fl.py preview work/review.html
```

首次空库中演示生成 R1、R2。R1 人工插入黑场和静止段，R2 连续。新生成的演示不自带模型判断。预制 HTML 的 R2 另有一次 Agent 看图记录。重复演示请用新的目录，如 `python fl.py --db work/demo2 demo`。下文 python 指已安装依赖的解释器。FFmpeg 由 imageio-ffmpeg 提供。

## 处理自己的镜头

复制 [示例 JSON](examples/shot.json)，把 media 改为相对该文件的本地路径，修改镜号、帧范围和预期。也可从空标注开始。

```json
{"schema":"fl/1","shot":"E01_S012","media":"take.mp4","events":[]}
```

帧号从 0 开始，start 包含、end 不含。真实尺寸、帧率和帧数取自文件。expect 是目标规格，events 是时间标注，generation 保存可选生成信息。描述单个主视频，参考图仅记路径。音频可随主文件保留，不含多轨剪辑工程、ASR 或模型权重。

```powershell
python fl.py --db work/film add shot.json --note 初版
python fl.py --db work/film add revised.json --parent 1 --note 调整表演
python fl.py --db work/film history --shot E01_S012
python fl.py --db work/film get 2
python fl.py --db work/film qc 2
python fl.py --db work/film decide 2 approved --note 导演确认
python fl.py --db work/film restore 1 work/restored
python fl.py --db work/film preview work/film.html --shot E01_S012
```

示例假定新库返回 1、2。真实操作用 add 返回的 rev。相同父版本可多次派生。审核可选 pending、rework、approved，最新决定生效，get 可查审核历史。恢复会先验哈希，再导出原始文件和改为本地路径的清单，目标目录必须不存在。要在历史版上继续，可修改导出清单后再次 add --parent。关闭程序后整体备份库目录，包含 ledger.db 和 objects。素材按 SHA-256 去重，软件版本由 Git 管，素材不进 Git。

## 内容检索与 AI 质检

- 默认 find 在人工标注和最新视觉描述中做双字匹配，含少量回头同义词归一。没有标注时先看图或运行 vision。--embed 用向量余弦相似度排名，最多返回 5 个正分候选。分数不能用作置信度。
- qc 逐帧缩小到 96×54，超过 98% 像素灰度低于 18 且持续约 0.12 秒提示黑场。连续非黑帧平均绝对差低于 0.6 达约 0.5 秒提示疑似冻结。另查尺寸、帧率和解码帧数。暗景、定帧均可能误报。未发现异常不能自动批准。
- 可让有视觉能力的 Agent 按 [操作约定](AGENT.md) 运行 packet、读图、ingest。每次最多 8 帧。自动 API 方式需要自行配置兼容 chat/completions 多图 JSON 响应或 embeddings 的服务。

```powershell
$env:FL_API='http://localhost:8000/v1'
$env:FL_VISION='替换为视觉模型名'
$env:FL_EMBED='替换为向量模型名'
python fl.py vision 2
python fl.py find "暖色的车窗" --embed
python fl.py qc 2
```

需要鉴权时在进程环境提供 FL_KEY。只有 vision 和 find --embed 调用配置的服务，前者发送抽帧和检查要求，后者发送查询及事件文字。向量按服务地址、模型名与文本缓存在本地 SQLite，模型更新后请换模型标识。报告按次追加，默认读取最新一份。短暂穿帮可能落在采样间隙，出现 unknown 或 flag 请人工复查。未验证任何具体第三方模型准确率。

## 运行范围与验证

推荐 8 位、偶数宽高、恒定帧率 MP4。cut 重新编码 H.264/AAC，按平均帧率计算音频切点，变帧率、HDR、旋转元数据、多音轨或专业交付请先转换并复核。preview 仅供审阅，每次 1–12 个版本，每版最长 120 秒。静态页的搜索框只查当前版本清单标注，CLI 可查模型事件。仅导入可信清单和媒体。自定义库、预览及导出请放在 work/ 内，避免误提交。

运行 `python -m unittest -v`。可选浏览器检查需另装 playwright 与 Chromium 或 Chrome，在空库执行 demo 及 preview work/review.html 后运行 `python check_review.py`。检验环境为 Windows、Python 3.14、OpenCV 5。测试集为合成样本，API 使用模拟响应。
