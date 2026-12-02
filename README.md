# 方特 IP 智能互动系统

> 第十届全国大学生集成电路创新创业大赛（集创赛）· 企业命题 CICC1003682
>
> 基于 **昇腾 310B 边缘算力盒 + PC 服务端** 的双端人体动作识别互动系统：观众对镜头挥手 / 欢呼 / 比心 / 鼓掌，屏幕上的《熊出没》IP 角色即时给出视频与台词回应。

---

## 1. 项目简介

主题乐园的 IP 互动装置长期依赖"按钮触发"或"红外感应"，交互形式单一、复玩率低。本项目把**视觉动作理解**做到边缘侧，用一块昇腾 310B 算力盒完成"取图 → 检测 → 姿态 → 动作"全链路，只在网络上传输一个几十字节的动作事件，由 PC 端负责 IP 内容呈现与运营看板。

一句话概括设计取向：**重活留在边缘，网络只传结论。**

| 维度 | 方案 |
| --- | --- |
| 边缘算力 | 昇腾 310B（Ascend NPU），`ais_bench` InferSession 加载 `.om` 离线模型 |
| 视觉模型 | YOLO26n-pose 单模型同时输出人体框与 17 个 COCO 关键点 |
| 动作识别 | 关键点几何规则引擎（无需训练分类器，可解释、可调参） |
| 通信 | TCP 长连接 + `[4 字节大端长度][JSON]` 自定义帧 |
| 服务端 | 多线程 TCP Server + OpenCV/PIL 自绘主题 UI + 内嵌视频播放器 |
| 运营能力 | 响应延迟统计、识别置信度统计、客流密度分级与异常预警 |

---

## 2. 系统架构

```mermaid
flowchart LR
    subgraph Edge["昇腾 310B 边缘端 · board_client"]
        CAM["USB 摄像头<br/>640×480 @30fps"] --> PRE["letterbox 预处理<br/>→ 640×640"]
        PRE --> NPU["YOLO26n-pose.om<br/>NPU 推理"]
        NPU --> POST["后处理<br/>bbox + 17 keypoints<br/>反 letterbox 映射"]
        POST --> ACT["动作规则引擎<br/>wave / cheer / heart / clap"]
        ACT --> TX["TCP 发送<br/>4B 长度 + JSON"]
    end

    TX -->|"TCP :8888"| SRV

    subgraph PC["PC 服务端 · pc_server"]
        SRV["TCPServer<br/>accept 线程 + 每连接 recv 线程"] --> Q[["消息队列<br/>queue.Queue"]]
        Q --> H["handle_message<br/>冷却控制 / 延迟统计 / 客流更新"]
        H --> CFG["interaction_config<br/>4 种 IP 联动形式"]
        CFG --> VP["VideoPlayer<br/>解码 + 按帧率出帧"]
        VP --> UI["ThemeUIRenderer<br/>主题界面合成"]
        H --> MET["PerformanceMonitor<br/>CrowdDensityDetector"]
        MET --> UI
    end
```

设计上有两条硬约束，架构是围绕它们展开的：

1. **边缘端不能阻塞取流。** 摄像头读帧与推理在同一循环内串行执行，发送失败时不能卡住下一帧，因此网络层采用"发送失败即标记断开、下次发送前重连"的懒重连策略，而不是同步等待。
2. **PC 端不能阻塞渲染。** 接收、解码、渲染三者速度不一致，用 `queue.Queue` 做解耦，接收线程只负责把消息塞进队列，主循环只负责"取一条 → 处理 → 出图"。

---

## 3. 目录结构

```
jichuang_code/
├── board_client/               # 边缘端（昇腾 310B）
│   ├── board_client.py         # 主程序：取流 / 推理 / 后处理 / 动作识别 / 发送
│   ├── action_recognizer.py    # 基于规则的动作识别器（多帧历史版）
│   ├── pose_estimator.py       # MoveNet 姿态估计封装（可选链路）
│   ├── face_emotion.py         # 人脸表情分类封装（可选链路）
│   ├── det_utils.py            # letterbox / scale_coords 等检测工具
│   ├── config.py               # 板卡端与 PC 端集中配置
│   ├── camera_test.py          # 摄像头连通性自检
│   ├── fix_numpy.sh            # NumPy 1.26.4 修复脚本（2.x 不兼容）
│   ├── start_board_client.sh   # 一键启动（含网络连通性预检）
│   └── models/
│       └── yolo26n-pose.om     # 主推理模型（昇腾离线模型）
│
├── pc_server/                  # PC 服务端
│   ├── pc_server.py            # 主程序：TCP Server / 视频播放 / 主题 UI / 数据面板
│   ├── test_connection.py      # 双端 TCP 连通性与协议自测
│   ├── test_pc_server.py       # 服务端组件单元测试（监控/客流/渲染）
│   ├── test_background_image.py# 背景资源加载测试
│   ├── test_system.sh          # 系统级冒烟测试
│   ├── assets/
│   │   ├── background.png      # 主题背景
│   │   └── videos/             # 互动视频目录（.mp4 需自行放置）
│   └── video/                  # 互动视频目录（默认资源路径）
│
├── docs/
│   ├── deployment.md           # 双端环境部署与联调指南
│   ├── quick-start.md          # 5 分钟跑通流程
│   └── system-design.md        # 早期系统说明（含动作/配置对照表）
└── README.md
```

---

## 4. 核心实现

### 4.1 边缘端处理链路（`board_client.py`）

单帧处理顺序固定为 **取流 → letterbox → 归一化 → NPU 推理 → 解码 → 反变换 → 动作判定 → 条件发送**。

**① 输入预处理**

```python
img, ratio, pad = letterbox(image, new_shape=[640, 640])
img_rgb = img[:, :, ::-1].transpose(2, 0, 1)        # BGR→RGB, HWC→CHW
img_normalized = img_float / 255.0                   # 归一化到 [0,1]
```

**② 输出解码**

YOLO26n-pose 单次推理输出 `[1, N, 56]`：`4(bbox) + 1(conf) + 1(class) + 51(17×3 关键点)`。代码按维度自适应 `[1,N,56]` 与 `[N,56]` 两种排布，仅保留 `class_id == 0`（person）且置信度高于 `conf_thres` 的目标。

**③ 坐标自适应与反变换**（移植时最容易踩的坑）

同一个模型在不同量化/导出方式下，bbox 可能是归一化的 `xc,yc,w,h`，也可能是绝对像素的 `xyxy`；关键点也可能是归一化坐标。代码用取值域判断而非硬编码：

```python
if bbox_coords.max() <= 1.0 and bbox_coords.min() >= 0.0:
    # 归一化 xc,yc,w,h → 换算到 640×640 的 xyxy
else:
    x1_input, y1_input, x2_input, y2_input = bbox_coords   # 已是 xyxy
```

随后用 letterbox 的 `ratio / pad` 精确反算回原图坐标：

```python
x1_orig = (x1_input - pad[0]) / ratio[0]
```

> 注意：这里的反变换**必须**与预处理用同一组 `ratio/pad`。曾经因为只做了 resize 没做 padding 反算，导致画面边缘的人体框整体偏移。

**④ 多人体选择**

一帧里可能有多人，取 `confidence` 最高者作为交互主体（`max(persons, key=lambda x: x['confidence'])`），其余人体只画框不参与动作判定——避免围观人群互相"抢"触发。

### 4.2 动作识别：几何规则引擎

不训练动作分类器，直接用关键点几何关系判定。好处是**零标注成本、可解释、现场可调阈值**，代价是需要逐动作设计判据。

| 动作 | 判据（图像坐标系，y 向下） | 置信度 |
| --- | --- | --- |
| 挥手 `wave` | 手腕高于肩膀 50px 以上，且最近 1s 内手腕 x 坐标**方差 > 200** | `0.7 + var/2000`，上限 0.95 |
| 欢呼 `cheer` | 双手腕平均 y 高于双肩平均 y **80px 以上** | 0.85 |
| 比心 `heart` | 双腕间距 < 60px 且贴近胸口（肩线 +50px，容差 ±40px） | 0.80 |
| 鼓掌 `clap` | 腕距 30~80px、位于胸线附近，且 0.5s 内腕距**峰谷差 > 30px** | 0.75 |

三个工程细节：

- **静态姿势 + 动态特征分离。** 比心/欢呼是静态姿势，一帧即可判定；挥手/鼓掌必须看时序变化，因此维护一个滑动窗口历史（挥手 1s、鼓掌 0.5s）算方差/极差。
- **动作级冷却。** 每个动作有独立冷却计时（2s），触发后写入 `cooldowns[action]`，避免同一次挥手连续触发十几条消息。
- **发送级去抖。** 发送前再判一次 `动作变化 or 距上次发送 > action_cooldown`，双保险压掉重复事件。

### 4.3 通信协议

自定义极简应用层帧，避免粘包：

```
┌────────────────┬──────────────────────────────┐
│ 4 字节长度 (BE) │  JSON UTF-8 载荷              │
└────────────────┴──────────────────────────────┘
```

```json
{
  "timestamp": 1714982400.123,
  "action": "wave",
  "confidence": 0.85,
  "details": { "num_persons": 2 }
}
```

- 发送端：`sendall(长度)` + `sendall(载荷)`，两次调用避免一次大包阻塞。
- 接收端：`_recv_all()` 循环 `recv` 直到凑满声明长度，**正确处理 TCP 半包**——这是双端联调时最早暴露、也最容易写错的一处。
- `timestamp` 由板卡端在识别时刻打点，服务端收到后直接算 `(recv_time - timestamp)*1000` 得到**端到端延迟**，无需额外对时（同机时钟差异可忽略；跨设备时该值含时钟偏移，仅作趋势参考）。

**断线重连**采用指数退避：`delay = min(2 ** attempts, 30)`，且重连动作推迟到"下一次要发消息时"才发生，保证推理循环永不因网络阻塞。

### 4.4 服务端：接收、呈现与运营数据

- **`TCPServer`**：1 个 accept 线程 + 每客户端 1 个 recv 线程，全部 `daemon=True`；消息统一进 `queue.Queue`，主循环 `get_nowait()` 非阻塞取。
- **`VideoPlayer`**：内嵌式播放器，按视频自身帧率计时出帧（`frame_delay`），渲染时直接贴到主画布指定矩形区域，而不是另开 `imshow` 窗口——这样视频、数据面板、状态栏才在一张画布上。
- **`PerformanceMonitor`**：`deque(maxlen=100)` 滑窗统计平均/最大/最小延迟、动作总数、置信度 > 0.7 视为"有效识别"的准确率。
- **`CrowdDensityDetector`**：按 `details.num_persons` 更新客流，分 `normal / warning(≥3) / crowded(≥5)` 三级并带 10s 告警冷却，对应"客流疏导"这一乐园真实运营诉求。
- **`ThemeUIRenderer`**：整套界面用 OpenCV + PIL 手绘（木牌/花朵/树影/公告板），无 GUI 框架依赖，中文字体自动探测加载。

**IP 联动四种形式**（`interaction_config`）：

| 形式 | 动作 | 响应策略 |
| --- | --- | --- |
| 虚拟角色对话 | `wave` / `heart` | 随机挑视频 + 随机挑台词，强化"角色在回应你" |
| 动作互动 | `cheer` / `clap` | 高强度动作触发庆祝类视频与特效标签 |
| 剧情分支 | `scenario` | 由 `details.scenario` 选分支，同一动作可导向不同剧情 |
| 表情响应 | `emotion` | 由 `details.emotion` 选 happy/surprised 两套回应 |

---

## 5. 快速开始

### 5.1 边缘端（昇腾 310B）

```bash
# 关键：NumPy 必须是 1.26.4，2.x 与 ais_bench 不兼容
pip3 install "numpy==1.26.4" --user
sudo apt-get install -y libgl1-mesa-glx libglib2.0-0

# 启动（参数为 PC 端 IP）
cd board_client
./start_board_client.sh 192.168.1.100
# 或直接运行
python3 board_client.py --server_ip 192.168.1.100 --server_port 8888 --camera 0
```

常用参数：`--no-display`（无窗口，省资源）、`--models ./models`、`--camera 1`。

### 5.2 PC 端

```bash
pip install opencv-python numpy pillow
cd pc_server
python3 pc_server.py --assets ./video --port 8888
# 无硬件联调：自动模拟动作消息
python3 pc_server.py --assets ./video --simulate
```

快捷键：`q` 退出 · `ESC` 停止当前视频 · `t` 手动测试播放 · `c` 模拟客流变化。

### 5.3 联调前自检

```bash
python3 pc_server/test_connection.py --server_ip 192.168.1.100   # 协议握手 + 发一条测试动作
bash    pc_server/test_system.sh                                  # 整体冒烟
ls -la /dev/video*                                                # 摄像头是否被识别
```

> 双端需同一局域网，PC 防火墙放行 TCP 8888；虚拟机建议使用**桥接模式**，NAT 模式下板卡无法主动连入。

---

## 6. 踩过的坑（工程记录）

| 现象 | 根因 | 处理 |
| --- | --- | --- |
| 板卡端 `import numpy` 崩溃 / `ais_bench` 段错误 | 系统升级带入 NumPy 2.x，C 扩展 ABI 不兼容 | 锁死 `numpy==1.26.4`，提供 `fix_numpy.sh` |
| 检测框整体偏移、框住画面左上角 | 只做了 resize 未做 padding 反算 | 用预处理同一组 `ratio/pad` 精确反变换 |
| 关键点全为 0~1 小数值 | 模型导出为归一化输出 | 按取值域自适应判断，两种格式都兼容 |
| 同一动作连续触发十几次 | 无冷却 + 每帧都发送 | 动作级 2s 冷却 + 发送级去抖 |
| 服务端偶发 JSON 解析失败 | TCP 半包，一次 `recv` 读不全 | `_recv_all` 按声明长度循环收满 |
| 画面卡顿、视频与数据不同步 | 视频另开窗口 + 主循环阻塞 | 消息队列解耦，视频按帧率贴图到主画布 |
| 网络断开后板卡端整体卡死 | 同步 connect 阻塞推理循环 | 懒重连 + 指数退避，失败只丢本帧 |

---

## 7. 已知限制与后续方向

- **动作集偏小。** 当前 4 类动作由几何规则硬编码，遮挡或反光下稳定性依赖阈值调参；后续可用关键点序列 + 轻量时序模型（ST-GCN / TCN）替换规则层，规则层保留作兜底。
- **多人场景只跟一个人。** 现在取最高置信度目标，多人同时互动会丢失其余人的意图；可引入简单跟踪（IoU/ByteTrack）做多目标独立状态机。
- **表情链路未闭环。** `face_emotion.py` 已封装 OM 推理接口，但表情模型尚未随仓库提供，服务端 `emotion` 分支目前只能由模拟消息触发。
- **时钟依赖。** 延迟统计直接用两端 `time.time()` 差值，跨设备未对时，只适合看趋势。
- **视频素材不入库。** 互动视频版权归方特所有，仓库不含 mp4，需按 `pc_server/video/` 命名自行准备。

---

## 8. 环境与依赖

| 端 | 环境 | 依赖 |
| --- | --- | --- |
| 边缘端 | Ubuntu (aarch64) + 昇腾 CANN | `ais_bench`、OpenCV、NumPy 1.26.4 |
| 服务端 | Ubuntu 22.04 / Windows | `opencv-python`、`numpy`、`pillow` |

模型：`board_client/models/yolo26n-pose.om`（昇腾离线模型，已随仓库提供）。`pose_estimator.py` 中的 MoveNet 链路为可选实现，需自行转换 `movenet.om`。

---

## 9. 关于

第十届全国大学生集成电路创新创业大赛 · 企业命题赛 · 参赛编号 **CICC1003682**。

代码为参赛作品工程实现，欢迎交流指正。
