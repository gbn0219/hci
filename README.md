# HCI 项目技术报告

## 项目概述

HCI项目是一个智能汽车HUD（平视显示器）界面管理系统，结合了计算机视觉技术和界面布局优化算法。项目通过YOLO目标检测和自定义的HUD管理算法，实现智能界面布局调整，确保驾驶信息在复杂环境中保持可见性和安全性。

## 技术架构

### 核心模块组成

#### 1. HUD界面管理模块 (`src/hud_interface/`)
- **Layout.py** - 界面布局核心类库，提供完整的HUD组件管理系统
- **request.py** - 数据通信接口，支持HTTP POST请求与外部系统交互

#### 2. 计算机视觉模块
- **YOLO检测模块** (`src/yolo/`) - 基于Ultralytics YOLO的目标检测，支持实时物体识别
- **VLM模块** (`src/vlm/`) - 视觉语言模型集成，使用阿里云Qwen-VL模型进行高级视觉理解

#### 3. 数据处理模块
- 视频帧插值处理 - 实现关键帧检测与帧间插值
- 检测结果缓存管理 - 优化性能，避免重复计算
- 实时布局优化 - 基于代价函数的智能避障算法

## 核心技术特性

### 1. 智能布局管理系统

项目实现了基于代价函数的HUD布局优化算法，具有以下特点：

#### 多优先级组管理
将HUD组件分为6个优先级组，每个组具有不同的避障策略：
- **CenterSpeed** (优先级10) - 中心速度显示，最高优先级，几乎不允许遮挡
- **Warnings** (优先级9) - 警告指示灯，高优先级，轻微避障
- **Indicators** (优先级8) - 转向指示灯，中等优先级
- **BottomInfo** (优先级6) - 底部信息显示，可适度避障
- **LeftNav** (优先级4) - 左侧导航信息，较大避障范围
- **PlanInfo** (优先级3) - 计划信息，最低优先级，可完全避让

#### 动态避障算法
```python
def _calculate_cost(self, group, tx, ty, obstacle_map, occupied_map):
    # 计算位置代价，综合考虑遮挡率、移动距离、垂直偏移
    w, h = group.w, group.h
    if self._check_strict_overlap(tx, ty, w, h, occupied_map):
        return float('inf')
    obs_ratio = self._get_overlap_ratio(tx, ty, w, h, obstacle_map)
    if obs_ratio > group.max_overlap:
        return float('inf')
    cost = 0.0
    cost += obs_ratio * 100.0  # 遮挡代价
    dist = math.sqrt((tx - group.orig_x)**2 + (ty - group.orig_y)**2)
    cost += (dist ** 3) * group.anchor_strength  # 移动距离代价
    v_dist = abs(ty - group.orig_y)
    cost += v_dist * 20.0  # 垂直偏移代价
    return cost
```

#### 平滑过渡效果
使用指数平滑算法确保界面变化自然流畅：
```python
# 平滑移动算法
dx = group.target_x - group.curr_x
dy = group.target_y - group.curr_y
if abs(dx) < 0.01 and abs(dy) < 0.01:
    group.curr_x = group.target_x
    group.curr_y = group.target_y
else:
    group.curr_x += dx * self.smoothing  # 平滑系数0.02
    group.curr_y += dy * self.smoothing
```

### 2. 先进的计算机视觉集成

#### YOLO目标检测
- **模型选择**：使用YOLOv11n预训练模型，平衡精度与速度
- **检测类别**：支持车辆、行人、交通标志等6个关键类别
- **性能优化**：每5帧进行一次完整检测，显著降低计算开销

#### VLM视觉语言模型
- **模型集成**：集成阿里云Qwen-VL模型进行高级视觉理解
- **智能检测**：能够理解复杂场景，识别车辆、行人、交通标志等
- **重试机制**：内置3次重试机制，提高API调用稳定性

```python
# VLM检测流程
def detect_frame(self, frame, frame_number, timestamp_s):
    # 图像预处理和编码
    base64_image = self.encode_frame_to_base64(frame)
    
    # API调用与重试机制
    for attempt in range(max_retries):
        try:
            response = self.client.chat.completions.create(
                model="qwen-vl-max",
                messages=[...],
                timeout=30
            )
            # 解析响应并处理检测结果
            raw_data = self.parse_llm_response(content)
            break
        except Exception as e:
            # 重试逻辑
            pass
```

#### 网格化处理系统
- **网格划分**：将视频帧划分为32×18的网格系统
- **动态适配**：根据视频分辨率自动调整网格单元大小
- **坐标转换**：实现像素坐标到网格坐标的精确映射

```python
def pixel_to_grid(self, x1, y1, x2, y2, width, height):
    # 像素坐标到网格坐标转换
    bw = width / self.grid_w  # 每个网格块的宽度
    bh = height / self.grid_h  # 每个网格块的高度
    gx1 = min(int(x1 / bw), self.grid_w - 1)
    gy1 = min(int(y1 / bh), self.grid_h - 1)
    gx2 = min(int(x2 / bw) + 1, self.grid_w)
    gy2 = min(int(y2 / bh) + 1, self.grid_h)
    return [gx1, gy1, gx2, gy2]
```

### 3. 模块化架构设计

```python
# 核心类结构
CostBasedHUDManager  # 主管理器 - 负责整体布局优化
HUDGroup            # 组件组管理 - 管理相关组件集合
HUDWidget           # 单个组件 - 基础显示单元
VideoInterpolationProcessor  # 视频处理 - 负责视频流处理
```

## 详细技术实现

### 1. 代价函数优化算法

项目的核心是代价函数优化算法，该算法综合考虑多个因素：

#### 遮挡率计算
```python
def _get_overlap_ratio(self, x, y, w, h, map_2d):
    # 计算指定区域与障碍物的重叠比例
    if x < 0 or y < 0 or x + w > self.grid_w or y + h > self.grid_h:
        return 1.0  # 超出边界视为完全遮挡
    region = map_2d[int(y):int(y)+h, int(x):int(x)+w]
    total_area = w * h
    if total_area == 0: return 0.0
    occupied_count = np.sum(region)
    return float(occupied_count) / float(total_area)
```

#### 搜索策略
- **搜索半径**：在原始位置周围±1个网格单位内搜索最优位置
- **代价比较**：只有当新位置的代价比当前位置低8.0以上时才进行移动
- **优先级保护**：高优先级组件（优先级>8）在严重遮挡时仍保持显示

### 2. 实时性能优化策略

#### 检测帧间隔优化
```python
# 每5帧进行一次完整检测
if frame_idx % 5 == 0:
    results = self.model(frame, verbose=False, classes=[0, 1, 2, 3, 5, 7])
    # 处理检测结果...
```

#### 缓存机制
- **检测结果缓存**：避免对相同帧进行重复检测
- **时间戳映射**：建立时间戳到检测结果的映射关系
- **JSON序列化**：支持检测结果的持久化存储

### 3. 可视化反馈系统

#### 遮挡标记系统
```python
# 绘制遮挡标记
if group.is_warning and group.blocking_obstacle_rect:
    bx1, by1, bx2, by2 = group.blocking_obstacle_rect
    cx = int((bx1 + bx2) / 2)  # 计算中心点
    cy = int((by1 + by2) / 2)
    # 绘制X标记
    cv2.line(annotated, (cx - mark_len, cy - mark_len), 
             (cx + mark_len, cy + mark_len), mark_color, thickness)
```

#### 状态指示
- **颜色编码**：不同优先级组件使用不同颜色
- **边框变化**：警告状态时边框变色加粗
- **透明度控制**：使用alpha混合实现半透明效果

## 使用指南

### 环境要求
- **Python版本**：3.7+
- **核心依赖**：
  - `ultralytics` - YOLO目标检测
  - `opencv-python` - 图像处理和视频操作
  - `numpy` - 数值计算
  - `requests` - HTTP通信
  - `openai` - VLM模型调用（可选）

### 快速开始

1. **安装依赖**
```bash
pip install ultralytics opencv-python numpy requests openai
```

2. **运行基础演示**
```bash
python main.py
```

3. **视频处理示例**
```python
from src.yolo.run import VideoInterpolationProcessor

# 使用YOLO进行视频处理
processor = VideoInterpolationProcessor("yolo11n.pt")
processor.process("input.mp4", "output.mp4", "hmi-api.json")

# 使用VLM进行高级视觉理解（需要API密钥）
from src.vlm.api import VideoInterpolationProcessor as VLMProcessor
vlm_processor = VLMProcessor(api_key="your-api-key")
vlm_processor.process_video_with_interpolation(save_dir, "input.mp4", "output.mp4", 10)
```

### 配置文件说明

项目使用JSON格式的配置文件定义HUD布局，支持复杂的嵌套结构：

```json
{
  "timestamp": 0,
  "channel": "HUD",
  "GridLayout": {
    "row-num": 18,
    "col-num": 32,
    "row-height": 60,
    "col-width": 60,
    "margin": [0, 0],
    "vertical-compact": "false",
    "horizontal-compact": "false",
    "widgets": [
      {
        "type": "Widget",
        "name": "Speed",
        "x": 15,
        "y": 14,
        "width": "2",
        "height": "2",
        "visible": "true",
        "color": "#00ff00",
        "motion": 0
      },
      {
        "type": "LinearLayout",
        "name": "WarningLight",
        "x": 18,
        "y": 16,
        "width": "warp_content",
        "height": "1",
        "orientation": "horizontal",
        "widgets": [
          {
            "unique_id": "TirePressureWarning",
            "width": "1",
            "height": "match_parent",
            "visible": "true",
            "color": "",
            "motion": 0
          }
        ]
      }
    ]
  }
}
```

## 技术亮点

### 1. 自适应避障算法

#### 多维度代价计算
- **遮挡率权重**：100倍放大遮挡代价
- **距离代价**：使用距离的立方乘以锚点强度
- **垂直偏移惩罚**：垂直移动比水平移动代价更高

#### 智能恢复机制
```python
# 恢复显示安全检查
if group.target_visible == True and not group.visible:
    tx, ty = int(group.target_x), int(group.target_y)
    chk_x = max(0, tx - self.reappear_safety_margin)
    chk_y = max(0, ty - self.reappear_safety_margin)
    chk_w = group.w + (self.reappear_safety_margin * 2)
    chk_h = group.h + (self.reappear_safety_margin * 2)
    proximity_ratio = self._get_overlap_ratio(chk_x, chk_y, chk_w, chk_h, obstacle_map)
    strict_tolerance = max(0.0, group.max_overlap - 0.1)
    if proximity_ratio > strict_tolerance:
        group.target_visible = False
```

### 2. 实时性能优化

#### 计算复杂度控制
- **网格化处理**：将1280x720视频转换为32x18网格，计算量减少99.9%
- **检测间隔**：每5帧检测一次，性能提升5倍
- **缓存复用**：避免重复检测，进一步优化性能

#### 内存优化
- **NumPy数组**：使用高效的数值计算库
- **对象复用**：避免不必要的对象创建和销毁
- **流式处理**：支持大视频文件的流式处理

### 3. 可视化反馈

#### 多层次视觉提示
- **基础显示**：半透明矩形显示组件区域
- **状态边框**：正常状态细边框，警告状态粗边框
- **遮挡标记**：X标记标识遮挡物体
- **文本标签**：显示组件名称和状态信息

## 应用场景

### 1. 智能汽车HUD系统
- **实时避障**：自动调整信息显示位置，避免被前方车辆遮挡
- **优先级管理**：确保关键信息（速度、警告）始终可见
- **安全增强**：减少驾驶员分心，提升驾驶安全性

### 2. 增强现实界面
- **动态布局**：根据环境变化自动调整界面元素
- **多目标处理**：支持复杂场景下的多物体避障
- **实时反馈**：提供直观的视觉反馈机制

### 3. 人机交互研究
- **算法验证**：为智能界面布局算法提供实验平台
- **性能评估**：评估不同算法在真实场景下的表现
- **用户体验**：研究智能避障对用户体验的影响

## 项目优势

1. **技术先进性**：结合了最新的目标检测、VLM和界面优化技术
2. **实用性**：经过优化的算法可直接应用于实际产品
3. **可扩展性**：模块化设计支持功能扩展和定制
4. **性能优化**：针对实时应用场景进行了深度优化
5. **可视化完善**：提供完整的可视化反馈和调试工具

## 未来发展

项目具有很好的扩展潜力，可以进一步开发：

### 技术扩展
- **多传感器融合**：结合雷达、激光雷达等传感器数据
- **深度学习优化**：使用神经网络学习最优布局策略
- **云端协同**：实现云端模型更新和数据处理

### 功能增强
- **个性化定制**：支持用户自定义布局偏好
- **多场景适配**：针对不同驾驶场景优化布局策略
- **智能学习**：基于用户行为学习最优显示策略

### 应用拓展
- **其他AR场景**：扩展到其他增强现实应用领域
- **移动设备**：适配手机、平板等移动设备
- **工业应用**：应用于工业监控、安防等领域

这个项目展示了计算机视觉技术在智能汽车和人机交互领域的创新应用，为未来的智能驾驶系统提供了重要的技术基础。

---

# interpolation 文档

## 使用方法
- 解压"布局可视化软件（或透明版）"，打开 AutoFlow.exe 以安装软件并打开软件
- 运行 main.py，这是一个改变软件界面的例子，其包含以下内容
    - 添加 NEW_ICON 组件
    - 添加 NEW_LL 线性组件集合
    - 改变 NEW_ICON 组件的属性（此处修改的是 x 坐标）
    - 改变 NEW_LL 线性组件集合的属性（此处修改的是 x 坐标）
    - 删除 NEW_ICON 组件
    - 删除 NEW_LL 线性组件集合
- 对应的演示视频见 demo/demo.mp4

---

## 第一部分：hud_interface/Layout.py 接口文档

### 概述
Layout.py 提供了 HUD 界面布局的类定义，用于创建和管理 HUD 界面中的各种组件。

### 类和方法说明

#### 1. Widget 类
**功能**：基础组件类，用于创建单个 HUD 组件。

**构造函数**：
```python
def __init__(self, type="Widget", name=None, unique_id=None, x=0, y=0, width="1", height="1",
             visible="true", color="", motion=0)
```

**参数说明**：
- `type`: 组件类型，默认为"Widget"
- `name`: 组件名称（与 unique_id 二选一）
- `unique_id`: 唯一标识符（与 name 二选一）
- `x`, `y`: 组件在网格中的位置坐标
- `width`, `height`: 组件的宽度和高度，有如下情况：字符串形式的数字，"warp_content"，"match_parent"（这两种仅适用于线性布局，见使用示例）
- `visible`: 是否可见，"true"或"false"，默认为"true"
- `color`: 组件颜色
- `motion`: 运动参数，默认为 0

**方法**：
- `get_data()`: 返回组件数据字典
- `get_name()`: 返回组件名称
- `get_unique_id()`: 返回唯一标识符
- `modify_data(**kwargs)`: 修改组件属性

#### 2. LinearLayoutWidget 类
**功能**：线性布局中的子组件类。

**构造函数**：
```python
def __init__(self, unique_id=None, width="1", height="match_parent",
             visible="true", color="", motion=0)
```

**参数说明**：
- `unique_id`: 必须提供的唯一标识符
- 其他参数同Widget类

**方法**：同Widget类

#### 3. LinearLayout 类
**功能**：线性布局容器类，用于水平或垂直排列多个组件。

**构造函数**：
```python
def __init__(self, type="LinearLayout", name=None, x=0, y=0, width="warp_content", height="1",
             orientation="horizontal", widgets: list[LinearLayoutWidget]=[])
```

**参数说明**：
- `orientation`: 布局方向，"horizontal"或"vertical"
- `widgets`: 包含的子组件列表
- 其他参数同Widget类

**方法**：
- `append_widget(widget)`: 添加子组件
- `delete_widget(unique_id)`: 删除指定子组件
- `modify_widget(unique_id, **kwargs)`: 修改子组件属性

#### 4. Layout 类
**功能**：主布局类，管理整个HUD界面的所有组件。

**构造函数**：
```python
def __init__(self, timestamp=0)
```

**参数说明**：
- `timestamp`: 时间戳

**方法**：
- `append_widget(widget, type="Widget")`: 添加组件或布局
- `delete_widget(widget_name)`: 删除组件
- `modify_widget(widget_name, **kwargs)`: 修改组件属性
- `get_data()`: 返回完整的布局数据

### 调用规范示例
```python
# 如果要添加组件，需要先创建组件对象
# 创建基础组件
Widget(type="Widget", name="Speed", x=15, y=14, width="2", height="2", visible="true", color="#00ff00", motion=0)

# 创建线性布局
LinearLayout(type="LinearLayout", name="WarningLight", x=18, y=16, width="warp_content", height="1", orientation="horizontal",
            widgets=[
                LinearLayoutWidget(unique_id="TirePressureWarning", width="1", height="match_parent", visible="true", color="", motion=0),
                LinearLayoutWidget(unique_id="BatteryFault",        width="1", height="match_parent", visible="true", color="", motion=0),
                LinearLayoutWidget(unique_id="PowerFault",          width="1", height="match_parent", visible="true", color="", motion=0),
                LinearLayoutWidget(unique_id="NoSeatBelts",         width="1", height="match_parent", visible="true", color="", motion=0),
                LinearLayoutWidget(unique_id="BrakeFault",          width="1", height="match_parent", visible="true", color="", motion=0),
                LinearLayoutWidget(unique_id="CollisionWarning",    width="1", height="match_parent", visible="true", color="", motion=0),
                LinearLayoutWidget(unique_id="ICAFault",            width="1", height="match_parent", visible="true", color="", motion=0),
            ])

# 创建主布局
layout = Layout(timestamp=timestamp)
layout_data = layout.get_data()  # 获取完整布局数据
```

---

## 第二部分：YOLO 检测缓存 JSON 格式说明
```json
{
  "video_metadata": {
    "width": width,
    "height": height,
    "fps": fps,
    "total_frames": total_frames,
    "duration_seconds": duration_seconds,
    "frame_interval": frame_interval,
    "grid_system": {
      "grid_width": 32,
      "grid_height": 18,
      "block_width": block_width,
      "block_height": block_height
    }
  },
  "detections": {
    "时间戳(秒)": {
      "boxes": {
        "类别名称": [
          {
            "location": [grid_x1, grid_y1, grid_x2, grid_y2],
            "confidence": 置信度
          },
          // 更多检测框...
        ],
        // 更多类别...
      }
    },
    // 更多时间戳...
  }
}
```

### 字段说明

#### 根级别
- **video_metadata**: 视频元数据信息
- **detections**: 检测结果数据

#### video_metadata 对象
- `width`: 视频宽度（像素）
- `height`: 视频高度（像素）
- `fps`: 视频帧率
- `total_frames`: 总帧数
- `duration_seconds`: 视频时长（秒）
- `frame_interval`: 检测帧间隔
- `grid_system`: 网格系统配置
  - `grid_width`: 网格宽度（固定32列）
  - `grid_height`: 网格高度（固定18行）
  - `block_width`: 每个块的宽度（像素，动态计算）
  - `block_height`: 每个块的高度（像素，动态计算）

#### detections 对象
- **键名**: 时间戳（浮点数，单位：秒），表示视频中的时间点
- **值**: 该时间点的检测数据对象

#### boxes 对象
- 包含所有检测到的物体类别
- 每个类别对应一个检测框数组

#### 检测框对象（块级别标注）
- `location`: 边界框在网格中的坐标数组 `[grid_x1, grid_y1, grid_x2, grid_y2]`
  - `grid_x1, grid_y1`: 左上角网格坐标（0-31, 0-17）
  - `grid_x2, grid_y2`: 右下角网格坐标（0-31, 0-17）
  - **注意**: 坐标基于32x18网格系统，每个网格单元对应视频中的一块区域
- `confidence`: 检测置信度（0-1之间的浮点数）

### 示例解析
```json
{
  "video_metadata": {
    "width": 1280,
    "height": 720,
    "fps": 30,
    "total_frames": 900,
    "duration_seconds": 30.0,
    "frame_interval": 10,
    "grid_system": {
      "grid_width": 32,
      "grid_height": 18,
      "block_width": 40.0,
      "block_height": 40.0
    }
  },
  "detections": {
    "0.033": {
      "boxes": {
        "car": [
          {
            "location": [21, 11, 30, 16],
            "confidence": 0.9260563254356384
          }
        ],
        "person": [
          {
            "location": [14, 10, 15, 13],
            "confidence": 0.6496053338050842
          }
        ]
      }
    }
  }
}
```

**说明**：
- 视频信息：1280x720分辨率，30FPS，30秒时长
- 网格系统：32x18个块，每个块40x40像素
- 在视频第0.033秒时检测到：
  - 1辆汽车（置信度92.6%），位于网格坐标(21,11)到(30,16)
  - 1个人（置信度64.9%），位于网格坐标(14,10)到(15,13)

### 网格系统说明
- 视频被划分为32列×18行的网格系统
- 每个网格单元的大小根据视频分辨率动态计算：`block_width = width / 32`, `block_height = height / 18`
- 检测框位置从像素坐标转换为网格坐标，便于后续处理和分析
- 支持16:9比例的视频，动态适应不同分辨率（如1280x720、1920x1080等）

### 视频格式要求
- 必须是16:9比例的视频
- 支持常见分辨率：1280x720、1920x1080等
- 网格系统会根据实际分辨率自动调整块大小
