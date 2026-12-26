<p align="center">
  <img src="docs/images/hero_banner.png" alt="小白 · 60 FPS 24x24 手绘像素 Windows 桌面布偶猫" width="100%" />
</p>

# 像素桌宠 · 小白 (Xiaobai) (=^･ω･^=)

一只住在 Windows 桌面上的 **60 FPS 透明置顶 `24×24` 手绘像素小猫**。精选专属**布偶海双**外观，默认无头饰，纯颜文字 / 像素表情互动，安静不打扰。

## 实拍预览

### 日常动作图鉴
![小白日常动作实拍图鉴](docs/images/actions_showcase.png)

### 配饰、悬空停靠道具与玩具
![小白配饰、悬空停靠道具与玩具](docs/images/props_perches.png)

---

## 目录结构

```text
xiaobai-cat/
├── main.py                          # 轻量启动入口（兼容 start_pet.bat）
├── start_pet.bat                    # Windows 双击无黑框后台启动
├── requirements.txt                 # PySide6 依赖
├── README.md
├── src/
│   └── xiaobai/
│       ├── __init__.py              # 包信息与版本号
│       ├── app.py                   # QApplication、系统托盘与全局热键
│       ├── pet_widget.py            # 主桌宠状态机、物理、交互与绘制
│       ├── sprites.py               # 63 帧 24×24 手绘像素图集与缓存
│       ├── world_props.py           # 独立道具窗口（零食/逗猫棒/纸飞机/游乐场栏）
│       ├── particles.py             # 60 FPS 粒子特效系统
│       ├── desktop_sensor.py        # 只读 Win32 窗口/键鼠手势/剪贴板/WASAPI 感知
│       └── sound_fx.py              # 低音量合成轻柔音效（缓存至 assets/sfx/）
├── tools/
│   ├── export_review.py             # 生成离线动作审核工坊 HTML
│   └── generate_readme_previews.py  # 生成 README 实拍展示图
├── docs/
│   ├── review_studio.html           # 离线交互式动作审核工坊
│   └── images/                      # README 展示图
└── assets/
    └── sfx/                         # 运行时自动生成的轻柔 wav 音效（不入库）
```

## 快速启动

```powershell
# 1. 创建纯 ASCII 路径虚拟环境并安装依赖（推荐，避免中文路径导致 Qt 插件异常）
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt

# 2. 启动小白（无黑框后台运行，或直接双击 start_pet.bat）
.\.venv\Scripts\pythonw.exe main.py
```

## 快捷键与游乐场模式

- **`Ctrl+Alt+W`**：一键开关 **手动逗猫棒**（羽毛随鼠标摆动，不挡点击）
- **`Ctrl+Alt+P`**：一键开关 **游乐场模式**（底部浮现半透明工具栏，聚焦时按 **`1~6`** 切道具，**`0` / `Esc`** 收起）
- **`Ctrl+Alt+1~6`**：全局快速切换道具：`1` 逗猫棒 · `2` 毛线球 · `3` 纸飞机 · `4` 蝴蝶 · `5` 小鱼干 · `6` 纸箱（**`Ctrl+Alt+0`** 收起）

## 核心互动特色

- **多场景日常陪伴（数分钟舒缓节奏）**：待机（歪头杀/左右张望）、端坐、揣手猫猫面包（配软垫）、书脊居中翻页阅读、热茶发呆（冒热气）、舔毛、伸懒腰、打哈欠、午睡。
- **有主见的打字陪伴**：仅检测匿名按键脉冲（**不记录按键内容**），掏出迷你键盘依次演绎「交替拍爪 → 双爪兴奋 → 托腮思考 `...` → 满足庆祝」。
- **隐私安全的日常感知**：
  - **剪贴板复制反应**：仅监听 `GetClipboardSequenceNumber()` 变更序号（**绝不读取内容**），连续复制时冒像素小剪刀与闪光。
  - **音乐律动摇摆**：纯 `ctypes` 读取 WASAPI 输出峰值（**绝不录音**），放歌时晃脑冒音符 `♪`。
  - **45 分钟护眼提醒**：连续活跃满 45 分钟后伸大懒腰并端出热茶杯提醒休息。
- **作息彩蛋 & 物理趣味**：深夜（`23:30–05:30`）更容易犯困并自动戴上**晚安睡帽**；早晨（`06:00–10:30`）启动会伸懒腰打招呼；快速甩飞会翻滚旋转，高处落下偶尔打开条纹降落伞飘落；按住 **`Alt` 拖动松手** 可停靠在浮空云朵/木隔板/小月亮/小气球上。
- **靠近停留防误触手势 & 头顶轻吸附抚摸**：鼠标靠近小白头顶不按下时，会轻微贴合吸附（可自由左右来回摸头，快移或往外拉立刻松开不抢鼠标），小白会闭眼轻蹭冒爱心呼噜（右键可开关 `🧲 头顶轻吸附抚摸`）；在 `230px` 内停留满 `0.8s` 后绕圈（晕眩转圈）、左右急晃（伏低追击）、上下晃动（同步蹦跶）。
- **主动互动有声、被动状态静音**：
  - **主动互动（共 30 条多变体不重复音效）**：点击（慢点温柔放松、连点急促略生气）、拎起/抛起丢出（惊讶上扬喵声）、撞到屏幕边缘/重摔（软闷咚声+惊呼）、摇晕/摔晕/绕圈晕（晃脑晕眩呜喵）、抚摸/挠下巴（呼噜/温柔喵）、投喂、逗猫手势、切换菜单/玩具均有对应多版本随机声音回应（右键/托盘可随时静音）。
  - **被动变化**：早晨启动问候、45 分钟护眼提醒、剪贴板变化、自动随机事件、自动爬窗口等后台状态切换**默认静音不打扰**。

## 动作审核工坊

双击打开 [docs/review_studio.html](docs/review_studio.html) 即可离线查看全部 63 帧与动画组、切换配饰/放大倍率/背景/镜像，并一键导出 Markdown 修改意见。

修改 `src/xiaobai/sprites.py` 后可重新生成审核页与 README 展示图：

```powershell
.\.venv\Scripts\python.exe tools\export_review.py
.\.venv\Scripts\python.exe tools\generate_readme_previews.py
```
