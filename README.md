# HCI 项目文档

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