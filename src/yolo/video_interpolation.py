import cv2
import numpy as np
from ultralytics import YOLO
import os
import json

class VideoInterpolationProcessor:
    def __init__(self, model_path="yolo11n.pt"):
        self.model = YOLO(model_path)
        self.detection_cache = {}
    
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
                    
                    if class_name not in detection_data['boxes']:
                        detection_data['boxes'][class_name] = []
                    
                    detection_data['boxes'][class_name].append({
                        'location': [x1, y1, x2, y2],
                        'confidence': confidence
                    })
        
        return detection_data
    
    def draw_detections(self, frame, detection_data):
        annotated_frame = frame.copy()
        
        for class_name, detections in detection_data['boxes'].items():
            for detection in detections:
                x1, y1, x2, y2 = detection['location']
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
        
        return annotated_frame
    
    def process_video_with_interpolation(self, video_path, output_path, frame_interval=10):
        cap = cv2.VideoCapture(video_path)
        
        fps = int(cap.get(cv2.CAP_PROP_FPS))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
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
        
        cache_path = "detection_cache.json"
        
        serializable_cache = {}
        for timestamp_s, detection_data in self.detection_cache.items():
            serializable_cache[float(timestamp_s)] = detection_data
        
        with open(cache_path, 'w') as f:
            json.dump(serializable_cache, f, indent=2, ensure_ascii=False)

def main():
    video_path = "video/test.mp4"
    output_path = "video/interpolated_detection.mp4"
    
    processor = VideoInterpolationProcessor()
    
    processor.process_video_with_interpolation(
        video_path, output_path, frame_interval=10
    )

if __name__ == "__main__":
    main()