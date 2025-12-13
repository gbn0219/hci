import cv2
import numpy as np
from ultralytics import YOLO
import os
import json

class VideoInterpolationProcessor:
    def __init__(self, model_path="yolo11n.pt"):
        self.model = YOLO(model_path)
        self.detection_cache = {}
        self.grid_width = 32  # 固定 32 列
        self.grid_height = 18  # 固定 18 行
        self.block_width = None  # 动态计算
        self.block_height = None  # 动态计算
    
    def setup_grid_system(self, video_width, video_height):
        """根据视频分辨率设置网格"""
        self.block_width = video_width / self.grid_width
        self.block_height = video_height / self.grid_height
    
    def pixel_to_grid_coords(self, x, y):
        """将像素坐标转换为网格坐标"""
        grid_x = min(int(x / self.block_width), self.grid_width - 1)
        grid_y = min(int(y / self.block_height), self.grid_height - 1)
        return grid_x, grid_y
    
    def pixel_bbox_to_grid_bbox(self, x1, y1, x2, y2):
        """将像素级别的边界框转换为网格级别的边界框"""
        grid_x1, grid_y1 = self.pixel_to_grid_coords(x1, y1)
        grid_x2, grid_y2 = self.pixel_to_grid_coords(x2, y2)
        
        # 确保边界框至少占据一个网格单元
        if grid_x1 == grid_x2:
            grid_x2 = min(grid_x1 + 1, self.grid_width - 1)
        if grid_y1 == grid_y2:
            grid_y2 = min(grid_y1 + 1, self.grid_height - 1)
        
        return grid_x1, grid_y1, grid_x2, grid_y2
    
    def detect_frame(self, frame, frame_number, timestamp_s):
        results = self.model(frame, verbose=False)
        
        detection_data = {
            'boxes': {}
        }
        
        for result in results:
            if result.boxes is not None:
                xyxy = result.boxes.xyxy.cpu().numpy()  # 边界框坐标
                names = [result.names[cls.item()] for cls in result.boxes.cls.int()]  # 类别名称
                confs = result.boxes.conf.cpu().numpy()  # 置信度
                
                for i in range(len(xyxy)):
                    x1, y1, x2, y2 = xyxy[i].astype(int)
                    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                    confidence = float(confs[i])
                    class_name = str(names[i])
                    
                    # 转换为网格坐标
                    grid_x1, grid_y1, grid_x2, grid_y2 = self.pixel_bbox_to_grid_bbox(x1, y1, x2, y2)
                    
                    if class_name not in detection_data['boxes']:
                        detection_data['boxes'][class_name] = []
                    
                    detection_data['boxes'][class_name].append({
                        'location': [grid_x1, grid_y1, grid_x2, grid_y2],
                        'confidence': confidence,
                        'pixel_location': [x1, y1, x2, y2]  # 保留原始像素坐标用于可视化
                    })
        
        return detection_data
    
    def draw_detections(self, frame, detection_data):
        annotated_frame = frame.copy()
        
        for class_name, detections in detection_data['boxes'].items():
            for detection in detections:
                # 使用网格坐标绘制边界框
                grid_x1, grid_y1, grid_x2, grid_y2 = detection['location']
                
                # 将网格坐标转换回像素坐标进行可视化
                x1 = int(grid_x1 * self.block_width)
                y1 = int(grid_y1 * self.block_height)
                x2 = int(grid_x2 * self.block_width)
                y2 = int(grid_y2 * self.block_height)
                
                confidence = detection['confidence']
                
                # 绘制边界框
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                
                # 添加标签背景
                label = f'{class_name}: {confidence:.2f}'
                label_size = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 2)[0]
                cv2.rectangle(annotated_frame, (x1, y1 - label_size[1] - 10), 
                             (x1 + label_size[0], y1), (0, 255, 0), -1)
                
                # 添加标签文本
                cv2.putText(annotated_frame, label, (x1, y1 - 5), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2)
                
                # 添加网格坐标信息
                grid_label = f'Grid: [{grid_x1},{grid_y1}]-[{grid_x2},{grid_y2}]'
                cv2.putText(annotated_frame, grid_label, (x1, y2 + 20), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
        
        return annotated_frame
    
    def process_video_with_interpolation(self, video_path, output_path, frame_interval=10):
        # 清理之前生成的文件
        if os.path.exists(output_path):
            os.remove(output_path)
            print(f"已删除之前的输出视频文件: {output_path}")
        
        cache_path = "detection_cache.json"
        if os.path.exists(cache_path):
            os.remove(cache_path)
            print(f"已删除之前的缓存文件: {cache_path}")
        
        cap = cv2.VideoCapture(video_path)
        
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # 验证视频分辨率是否为16:9
        expected_height = int(width * 9 / 16)
        if height != expected_height:
            print(f"警告: 视频分辨率 {width}x{height} 不是标准的16:9，期望高度为 {expected_height}")
        
        # 设置网格
        self.setup_grid_system(width, height)
        
        print(f"视频信息: {fps} FPS, {width}x{height}, 总帧数: {total_frames}")
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        frame_count = 0
        last_detection_data = None
        last_timestamp_s = 0.0
        
        print("开始处理视频帧...")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            frame_count += 1
            
            current_time_s = round(frame_count / fps, 3)  # 保留3位小数，即毫秒精度
            
            need_detection = (frame_count % frame_interval == 0 or frame_count == 1)
            
            if need_detection:
                detection_data = self.detect_frame(frame, frame_count, current_time_s)
                last_detection_data = detection_data
                last_timestamp_s = current_time_s
                
                self.detection_cache[current_time_s] = detection_data
            else:
                detection_data = last_detection_data
            
            if detection_data and len(detection_data['boxes']) > 0:
                annotated_frame = self.draw_detections(frame, detection_data)
            else:
                annotated_frame = frame.copy()
                # 添加时间戳信息
                cv2.putText(annotated_frame, f"Frame {frame_count} - {current_time_s}s", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            out.write(annotated_frame)
            
            if frame_count % 50 == 0:
                print(f"进度: {frame_count}/{total_frames} ({frame_count/total_frames*100:.1f}%)")
        
        cap.release()
        out.release()
        
        print(f"处理了 {frame_count} 帧，保存了 {len(self.detection_cache)} 个时间点的检测结果")
        
        # 创建包含视频信息和检测结果的完整数据结构
        video_info = {
            "video_metadata": {
                "width": width,
                "height": height,
                "fps": fps,
                "total_frames": total_frames,
                "duration_seconds": round(total_frames / fps, 3),
                "frame_interval": frame_interval,
                "grid_system": {
                    "grid_width": self.grid_width,
                    "grid_height": self.grid_height,
                    "block_width": self.block_width,
                    "block_height": self.block_height
                }
            },
            "detections": {}
        }
        
        # 添加检测数据
        for timestamp_s, detection_data in self.detection_cache.items():
            # 移除pixel_location字段，只保留网格坐标
            clean_detection_data = {'boxes': {}}
            for class_name, boxes in detection_data['boxes'].items():
                clean_detection_data['boxes'][class_name] = []
                for box in boxes:
                    clean_detection_data['boxes'][class_name].append({
                        'location': box['location'],
                        'confidence': box['confidence']
                    })
            
            video_info["detections"][float(timestamp_s)] = clean_detection_data
        
        with open(cache_path, 'w') as f:
            json.dump(video_info, f, indent=2, ensure_ascii=False)
        
        print(f"视频信息已保存到 {cache_path}:")
        print(f"  分辨率: {width} x {height} 像素")
        print(f"  帧率: {fps} FPS")
        print(f"  总帧数: {total_frames}")
        print(f"  时长: {round(total_frames / fps, 3)} 秒")
        print(f"  网格系统: {self.grid_width} x {self.grid_height} 个块")
        print(f"  每个块大小: {self.block_width:.1f} x {self.block_height:.1f} 像素")

def main():
    video_path = "video/test.mp4"
    output_path = "video/interpolated_detection.mp4"
    
    processor = VideoInterpolationProcessor()
    
    processor.process_video_with_interpolation(
        video_path, output_path, frame_interval=10
    )

if __name__ == "__main__":
    main()