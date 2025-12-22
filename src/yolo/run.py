import cv2
import numpy as np
from ultralytics import YOLO
import os
import json
from copy import deepcopy
import math

# ==========================================
# 1. 基础数据结构
# ==========================================

class HUDWidget:
    def __init__(self, widget_data):
        self.name = widget_data.get('name', widget_data.get('unique_id', 'Unknown'))
        self.type = widget_data.get('type', 'Widget')
        self.grid_x = int(widget_data.get('x', 0))
        self.grid_y = int(widget_data.get('y', 0))
        self.width = int(widget_data.get('width', 1))
        self.height = int(widget_data.get('height', 1))
        self.visible_config = True 
        self.color = widget_data.get('color', '')
        self.rel_x = 0
        self.rel_y = 0

class HUDGroup:
    def __init__(self, name, priority=1, anchor_strength=1.0, max_overlap=0.0):
        self.name = name
        self.widgets = []
        self.priority = priority 
        self.anchor_strength = anchor_strength
        
        self.max_overlap = max_overlap
        
        self.orig_x = 0
        self.orig_y = 0
        self.w = 0
        self.h = 0
        
        self.curr_x = 0.0
        self.curr_y = 0.0
        
        self.target_x = 0.0
        self.target_y = 0.0
        
        self.visible = True
        self.target_visible = True
        
        # 警告状态标记
        self.is_warning = False
        
        # 记录导致当前严重遮挡的障碍物像素坐标
        self.blocking_obstacle_rect = None

    def add_widget(self, widget):
        self.widgets.append(widget)

    def finalize_layout(self):
        if not self.widgets: return
        min_x = min(w.grid_x for w in self.widgets)
        min_y = min(w.grid_y for w in self.widgets)
        max_x = max(w.grid_x + w.width for w in self.widgets)
        max_y = max(w.grid_y + w.height for w in self.widgets)
        
        self.orig_x = min_x
        self.orig_y = min_y
        self.w = max_x - min_x
        self.h = max_y - min_y
        
        self.curr_x = float(self.orig_x)
        self.curr_y = float(self.orig_y)
        self.target_x = self.curr_x
        self.target_y = self.curr_y
        
        for w in self.widgets:
            w.rel_x = w.grid_x - self.orig_x
            w.rel_y = w.grid_y - self.orig_y

    def get_current_rect(self):
        x = int(round(self.curr_x))
        y = int(round(self.curr_y))
        return (x, y, x + self.w, y + self.h)

# ==========================================
# 2. 核心管理器
# ==========================================

class CostBasedHUDManager:
    def __init__(self, grid_w=32, grid_h=18):
        self.grid_w = grid_w
        self.grid_h = grid_h
        self.groups = []
        
        # setting1: 参数设定
        self.smoothing = 0.02  # 移动速度
        self.search_radius = 1  # 拥挤场景避免频繁移动可以设置小一点
        self.change_threshold = 8.0  # 变化阈值 
        self.reappear_safety_margin = 1

        # 警告阈值比例
        self.warning_ratio = 0.9

        self.block_w = 0
        self.block_h = 0
        self.original_json = None

    def setup_pixel_dims(self, w, h):
        self.block_w = w
        self.block_h = h

    def load_config(self, json_path):
        with open(json_path, 'r') as f:
            data = json.load(f)
        self.original_json = deepcopy(data)
        
        all_widgets = []
        widgets_data = data.get('GridLayout', {}).get('widgets', [])
        
        def parse_recursive(w_data, offset_x=0, offset_y=0):
            if w_data.get('type') == 'LinearLayout':
                lx = int(w_data.get('x', 0)) + offset_x
                ly = int(w_data.get('y', 0)) + offset_y
                orientation = w_data.get('orientation', 'horizontal')
                curr_off = 0
                for child in w_data.get('widgets', []):
                    c_copy = deepcopy(child)
                    cw = int(c_copy.get('width', 1))
                    ch = int(c_copy.get('height', 1))
                    if orientation == 'horizontal':
                        c_copy['x'] = lx + curr_off
                        c_copy['y'] = ly
                        curr_off += cw
                    else:
                        c_copy['x'] = lx
                        c_copy['y'] = ly + curr_off
                        curr_off += ch
                    parse_recursive(c_copy)
            else:
                w_data['x'] = int(w_data.get('x', 0)) + offset_x
                w_data['y'] = int(w_data.get('y', 0)) + offset_y
                all_widgets.append(HUDWidget(w_data))

        for w in widgets_data:
            parse_recursive(w)

        # setting2: 图标参数设定
        group_defs = {
            "CenterSpeed":   {"members": ["Speed"], "prio": 10, "anchor": 20.0, "max_overlap": 0.0}, 
            "BottomInfo":    {"members": ["BatteryLife", "SpeedLimit", "GearD"], "prio": 6, "anchor": 15.0, "max_overlap": 0.1},
            "LeftNav":       {"members": ["Navigation", "EndPoint"], "prio": 4, "anchor": 15.0, "max_overlap": 0.16},
            "PlanInfo":      {"members": ["Plan"], "prio": 3, "anchor": 10.0, "max_overlap": 0.2},
            "Indicators":    {"members": ["Left", "Right", "IndicatorLight"], "prio": 8, "anchor": 15.0, "max_overlap": 0.2},
            "Warnings":      {"members": ["WarningLight"], "prio": 9, "anchor": 18.0, "max_overlap": 0.1}
        }

        self.groups = []
        assigned_ids = set()
        
        for g_name, g_info in group_defs.items():
            overlap = g_info.get("max_overlap", 0.0)
            grp = HUDGroup(g_name, g_info["prio"], g_info["anchor"], max_overlap=overlap)
            
            found_any = False
            for w in all_widgets:
                if id(w) in assigned_ids: continue
                if w.name in g_info["members"]:
                    grp.add_widget(w)
                    assigned_ids.add(id(w))
                    found_any = True
            if found_any:
                grp.finalize_layout()
                self.groups.append(grp)
        
        for w in all_widgets:
            if id(w) not in assigned_ids:
                grp = HUDGroup(w.name, priority=1, anchor_strength=1.0, max_overlap=0.0)
                grp.add_widget(w)
                grp.finalize_layout()
                self.groups.append(grp)
                
        self.groups.sort(key=lambda g: g.priority, reverse=True)

    def _get_overlap_ratio(self, x, y, w, h, map_2d):
        if x < 0 or y < 0 or x + w > self.grid_w or y + h > self.grid_h:
            return 1.0 
        region = map_2d[int(y):int(y)+h, int(x):int(x)+w]
        total_area = w * h
        if total_area == 0: return 0.0
        occupied_count = np.sum(region)
        return float(occupied_count) / float(total_area)

    def _check_strict_overlap(self, x, y, w, h, map_2d):
        if x < 0 or y < 0 or x + w > self.grid_w or y + h > self.grid_h: return True
        return np.sum(map_2d[y:y+h, x:x+w]) > 0

    def _calculate_cost(self, group, tx, ty, obstacle_map, occupied_map):
        w, h = group.w, group.h
        if self._check_strict_overlap(tx, ty, w, h, occupied_map):
            return float('inf')
        obs_ratio = self._get_overlap_ratio(tx, ty, w, h, obstacle_map)
        if obs_ratio > group.max_overlap:
            return float('inf')
        cost = 0.0
        cost += obs_ratio * 100.0
        dist = math.sqrt((tx - group.orig_x)**2 + (ty - group.orig_y)**2)
        cost += (dist ** 3) * group.anchor_strength 
        v_dist = abs(ty - group.orig_y)
        cost += v_dist * 20.0
        return cost

    def update(self, detection_data):
        obstacle_map = np.zeros((self.grid_h, self.grid_w), dtype=np.int8)
        if detection_data and 'boxes' in detection_data:
            for cls_name, items in detection_data['boxes'].items():
                for item in items:
                    gx1, gy1, gx2, gy2 = item['location']
                    obstacle_map[gy1:gy2, gx1:gx2] = 1

        occupied_map = np.zeros((self.grid_h, self.grid_w), dtype=np.int8)

        for group in self.groups:
            # 1. 位置计算逻辑
            cost_orig = self._calculate_cost(group, group.orig_x, group.orig_y, obstacle_map, occupied_map)
            
            if cost_orig == 0:
                group.target_x = group.orig_x
                group.target_y = group.orig_y
                group.target_visible = True
            else:
                curr_tx, curr_ty = int(round(group.target_x)), int(round(group.target_y))
                cost_curr = self._calculate_cost(group, curr_tx, curr_ty, obstacle_map, occupied_map)
                
                best_cost = float('inf')
                best_pos = None
                
                search_range = range(-self.search_radius, self.search_radius + 1)
                for dy in search_range:
                    for dx in search_range:
                        tx = group.orig_x + dx
                        ty = group.orig_y + dy
                        cost = self._calculate_cost(group, tx, ty, obstacle_map, occupied_map)
                        if cost < best_cost:
                            best_cost = cost
                            best_pos = (tx, ty)
                
                should_switch = False
                if cost_curr == float('inf'):
                    if best_cost < float('inf'): should_switch = True
                else:
                    if best_cost < (cost_curr - self.change_threshold): should_switch = True
                
                if should_switch and best_pos:
                    group.target_x = best_pos[0]
                    group.target_y = best_pos[1]
                    group.target_visible = True
                elif cost_curr < float('inf'):
                    group.target_visible = True
                else:
                    if group.priority > 8: 
                        group.target_x = group.orig_x
                        group.target_y = group.orig_y
                        group.target_visible = True
                    else:
                        group.target_visible = False

            # 2. 恢复显示检查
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

            # 3. 严重遮挡计算
            curr_x_int = int(round(group.curr_x))
            curr_y_int = int(round(group.curr_y))
            curr_rect_overlap = self._get_overlap_ratio(
                curr_x_int, curr_y_int, group.w, group.h, obstacle_map
            )
            
            # 判断是否处于“警告/消失”状态
            is_dying = (not group.target_visible) and group.visible
            if group.max_overlap > 0:
                is_danger_zone = (curr_rect_overlap / group.max_overlap) > self.warning_ratio
            else:
                is_danger_zone = curr_rect_overlap > 0.0

            group.is_warning = is_dying or is_danger_zone
            
            # 如果处于警告状态，找出导致遮挡最严重的那个物体
            group.blocking_obstacle_rect = None
            if group.is_warning:
                max_inter_area = 0
                
                if detection_data and 'boxes' in detection_data:
                    gx, gy, gw, gh = curr_x_int, curr_y_int, group.w, group.h
                    
                    for cls_name, items in detection_data['boxes'].items():
                        for item in items:
                            # 障碍物的 Grid 坐标
                            ox1, oy1, ox2, oy2 = item['location']
                            
                            # 计算交集面积
                            ix1 = max(gx, ox1)
                            iy1 = max(gy, oy1)
                            ix2 = min(gx + gw, ox2)
                            iy2 = min(gy + gh, oy2)
                            
                            if ix2 > ix1 and iy2 > iy1:
                                area = (ix2 - ix1) * (iy2 - iy1)
                                if area > max_inter_area:
                                    max_inter_area = area
                                    # 记录像素坐标 (VideoInterpolationProcessor 传入)
                                    group.blocking_obstacle_rect = item.get('pixel_box')

            # 标记占位
            if group.target_visible:
                tx = int(round(group.target_x))
                ty = int(round(group.target_y))
                tx = max(0, min(tx, self.grid_w - group.w))
                ty = max(0, min(ty, self.grid_h - group.h))
                occupied_map[ty:ty+group.h, tx:tx+group.w] = 1

        # 平滑
        for group in self.groups:
            group.visible = group.target_visible
            if not group.visible: continue
            
            dx = group.target_x - group.curr_x
            dy = group.target_y - group.curr_y
            
            if abs(dx) < 0.01 and abs(dy) < 0.01:
                group.curr_x = group.target_x
                group.curr_y = group.target_y
            else:
                group.curr_x += dx * self.smoothing
                group.curr_y += dy * self.smoothing

    def draw(self, frame):
        annotated = frame.copy()
        
        # 遍历所有组
        for group in self.groups:
            if not group.visible: continue
            
            # --- 1. 绘制障碍物 Mark (仅当警告且存在遮挡物时) ---
            if group.is_warning and group.blocking_obstacle_rect:
                bx1, by1, bx2, by2 = group.blocking_obstacle_rect
                # 计算中心点
                cx = int((bx1 + bx2) / 2)
                cy = int((by1 + by2) / 2)
                
                # 绘制 'X' 标记
                mark_color = (192, 192, 192) # 灰色
                mark_len = 10 # 叉的大小
                thickness = 2
                
                # 画两条线组成 X
                cv2.line(annotated, (cx - mark_len, cy - mark_len), (cx + mark_len, cy + mark_len), mark_color, thickness)
                cv2.line(annotated, (cx + mark_len, cy - mark_len), (cx - mark_len, cy + mark_len), mark_color, thickness)
            
            # --- 2. 准备 HUD 自身样式 ---
            gx, gy = group.curr_x, group.curr_y
            
            # 基础颜色
            color = (255, 200, 0) # 默认
            if group.name == "Warnings": color = (0, 0, 255)
            if group.name == "CenterSpeed": color = (0, 255, 100)
            if group.name == "BottomInfo": color = (0, 200, 255)
            
            # 样式计算
            if group.is_warning:
                border_color = (160, 160, 164) # 警告时边框变色
                thickness = 3                  # 警告时边框变粗
            else:
                border_color = color           # 正常时边框同色
                thickness = 2                  # 正常时细边框
            
            # --- 3. 绘制 Widget ---
            for widget in group.widgets:
                wx = gx + widget.rel_x
                wy = gy + widget.rel_y
                
                px1 = int(wx * self.block_w)
                py1 = int(wy * self.block_h)
                px2 = int((wx + widget.width) * self.block_w)
                py2 = int((wy + widget.height) * self.block_h)
                
                overlay = annotated.copy()
                cv2.rectangle(overlay, (px1, py1), (px2, py2), color, -1)
                cv2.addWeighted(overlay, 0.25, annotated, 0.75, 0, annotated)
                
                # 绘制边框
                cv2.rectangle(annotated, (px1, py1), (px2, py2), border_color, thickness)
                
                text = widget.name
                font_scale = 0.5
                thickness_text = 1
                (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness_text)
                tx = int((px1 + px2 - tw) / 2)
                ty = int((py1 + py2 + th) / 2)
                tx = max(0, min(tx, frame.shape[1] - tw))
                ty = max(th, min(ty, frame.shape[0]))
                cv2.putText(annotated, text, (tx, ty), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (255,255,255), thickness_text)
        
        return annotated

    def generate_json_output(self, timestamp):
        out = deepcopy(self.original_json)
        out['timestamp'] = timestamp
        state_map = {}
        for group in self.groups:
            gx = int(round(group.curr_x))
            gy = int(round(group.curr_y))
            vis = group.visible
            for w in group.widgets:
                wx = gx + w.rel_x
                wy = gy + w.rel_y
                state_map[w.name] = (wx, wy, vis)
        
        def update_recursive(w_list):
            for w_data in w_list:
                name = w_data.get('name', w_data.get('unique_id'))
                if name in state_map:
                    nx, ny, nvis = state_map[name]
                    w_data['x'] = nx
                    w_data['y'] = ny
                    w_data['visible'] = nvis
                if 'widgets' in w_data:
                    update_recursive(w_data['widgets'])
        widgets = out.get('GridLayout', {}).get('widgets', [])
        update_recursive(widgets)
        return out

class VideoInterpolationProcessor:
    def __init__(self, model_path="yolo11n.pt"):
        self.model = YOLO(model_path)
        self.hud_manager = CostBasedHUDManager(32, 18)
        self.grid_w = 32
        self.grid_h = 18

    def pixel_to_grid(self, x1, y1, x2, y2, width, height):
        bw = width / self.grid_w
        bh = height / self.grid_h
        gx1 = min(int(x1 / bw), self.grid_w - 1)
        gy1 = min(int(y1 / bh), self.grid_h - 1)
        gx2 = min(int(x2 / bw) + 1, self.grid_w)
        gy2 = min(int(y2 / bh) + 1, self.grid_h)
        return [gx1, gy1, gx2, gy2]

    def process(self, video_path, output_path, json_path="hmi-api.json", timeline_path="hud_timeline.json"):
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        self.hud_manager.setup_pixel_dims(w / self.grid_w, h / self.grid_h)
        if os.path.exists(json_path):
            self.hud_manager.load_config(json_path)
        else:
            print("Error: Config not found.")
            return

        out = cv2.VideoWriter(output_path, cv2.VideoWriter_fourcc(*'mp4v'), fps, (w, h))
        
        frame_idx = 0
        last_det = None
        
        print(f"Start processing {video_path}...")
        
        while True:
            ret, frame = cap.read()
            if not ret: break
            
            det_data = {'boxes': {}}
            raw_boxes_for_vis = [] 

            if frame_idx % 5 == 0:
                results = self.model(frame, verbose=False, classes=[0, 1, 2, 3, 5, 7])
                for r in results:
                    for box in r.boxes:
                        cls_name = r.names[int(box.cls[0])]
                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        conf = float(box.conf[0])
                        raw_boxes_for_vis.append((cls_name, int(x1), int(y1), int(x2), int(y2), conf))
                        grid_box = self.pixel_to_grid(x1, y1, x2, y2, w, h)
                        if cls_name not in det_data['boxes']: det_data['boxes'][cls_name] = []
                        
                        det_data['boxes'][cls_name].append({
                            'location': grid_box,
                            'pixel_box': (int(x1), int(y1), int(x2), int(y2))
                        })
                last_det = det_data
                last_raw_boxes = raw_boxes_for_vis
            else:
                det_data = last_det
                raw_boxes_for_vis = last_raw_boxes
            
            self.hud_manager.update(det_data)
            
            vis_frame = frame.copy()
            final_frame = self.hud_manager.draw(vis_frame)
            out.write(final_frame)
            
            current_time = round(frame_idx / fps, 3)
            json_output = self.hud_manager.generate_json_output(current_time)
            with open(timeline_path, 'w') as f_timeline:
                json.dump(json_output, f_timeline, indent=None, ensure_ascii=False)
            
            frame_idx += 1
            if frame_idx % 50 == 0:
                print(f"Processed {frame_idx} frames...")

        cap.release()
        out.release()
        print("Done.")

def main():
    video = "video/test3.mp4"
    output = "video/t53.mp4" 
    json_cfg = "hmi-api.json"
    timeline = "hud_timeline.json"
    
    proc = VideoInterpolationProcessor()
    proc.process(video, output, json_cfg, timeline)

if __name__ == "__main__":
    main()