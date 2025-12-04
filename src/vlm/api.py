import os
import json
import base64
import re
import time 
import cv2
from openai import OpenAI


class VideoInterpolationProcessor:
    def __init__(self, api_key, base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"):
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
        )
        self.detection_cache = {}
        self.api_image_width = 640

    def encode_frame_to_base64(self, frame, quality=50):
        height, width = frame.shape[:2]
        scale = self.api_image_width / width
        new_height = int(height * scale)
        resized_frame = cv2.resize(frame, (self.api_image_width, new_height))
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        _, buffer = cv2.imencode('.jpg', resized_frame, encode_param)

        encoded_image = base64.b64encode(buffer).decode('utf-8')
        return encoded_image

    def parse_llm_response(self, content):
        data = []
        matches = re.findall(r'\[.*\]', content, re.DOTALL)
        if matches:
            data = json.loads(matches[0])
        return data

    def detect_frame(self, frame, frame_number, timestamp_s):
        # 获取原始尺寸，用于后续坐标还原
        orig_h, orig_w = frame.shape[:2]
        base64_image = self.encode_frame_to_base64(frame)

        print(f"Frame {frame_number}: 正在调用 API...")

        # --- 修改开始：添加重试机制 ---
        max_retries = 3  # 最大重试次数
        raw_data = []  # 初始化

        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model="qwen-vl-max",  # 建议使用 qwen-vl-max 或 qwen-vl-plus
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": """你是一个辅助驾驶场景下的视觉感知系统。请检测图像中的：
                                        1. **车辆** (Vehicle)
                                        2. **行人** (Person)
                                        3. **交通标志** (TrafficSign)

                                        **重要约束：**
                                        - 忽略植被、天空、背景建筑。
                                        - 必须输出标准 JSON 格式。

                                        **输出格式：**
                                        [{"bbox_2d": [xmin, ymin, xmax, ymax], "label": "LabelName"}, ...]
                                        """
                                },
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{base64_image}"
                                    }
                                }
                            ]
                        }
                    ],
                    timeout=30  # 可选：显式设置单次请求超时时间（秒）
                )

                content = response.choices[0].message.content
                print(f"API 原始响应: {content}")

                raw_data = self.parse_llm_response(content)
                break  # 如果成功，跳出循环

            except Exception as e:
                if attempt < max_retries - 1:
                    print(f"API 调用出错 (尝试 {attempt + 1}/{max_retries}): {e}，2秒后重试...")
                    time.sleep(2)  # 等待2秒后重试
                else:
                    print(f"API 调用最终失败 (已尝试 {max_retries} 次): {e}")
                    return {'boxes': {}}

        detection_data = {'boxes': {}}
        scale_factor = orig_w / self.api_image_width
        for item in raw_data:
            if 'bbox_2d' not in item or 'label' not in item:
                continue
            label = item['label']
            bbox = item['bbox_2d']

            # 坐标还原映射：将 640px 坐标映射回 1920px (举例)
            x1 = int(bbox[0] * scale_factor)
            y1 = int(bbox[1] * scale_factor)
            x2 = int(bbox[2] * scale_factor)
            y2 = int(bbox[3] * scale_factor)

            # 边界保护
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(orig_w, x2), min(orig_h, y2)

            if label not in detection_data['boxes']:
                detection_data['boxes'][label] = []

            detection_data['boxes'][label].append({
                'location': [x1, y1, x2, y2],
                'confidence': 1.0  # API 通常不返回置信度，设为 1.0
            })

        return detection_data

    def draw_detections(self, frame, detection_data):
        annotated_frame = frame.copy()

        # 定义不同类别的颜色
        colors = {
            "汽车": (0, 255, 0),  # 绿
            "Vehicle": (0, 255, 0),
            "人": (0, 0, 255),  # 红
            "Person": (0, 0, 255),
            "行人": (0, 0, 255),
            "交通标志": (255, 255, 0),  # 青
            "TrafficSign": (255, 255, 0)
        }

        for class_name, detections in detection_data['boxes'].items():
            color = colors.get(class_name, (255, 0, 0))  # 默认蓝色

            for detection in detections:
                x1, y1, x2, y2 = detection['location']

                # 绘制边界框
                cv2.rectangle(annotated_frame, (x1, y1), (x2, y2), color, 2)

                # 添加标签
                label_text = f'{class_name}'
                label_size = cv2.getTextSize(label_text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]

                # 标签背景
                cv2.rectangle(annotated_frame,
                              (x1, y1 - label_size[1] - 10),
                              (x1 + label_size[0], y1), color, -1)

                # 标签文字
                cv2.putText(annotated_frame, label_text, (x1, y1 - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        return annotated_frame

    def process_video_with_interpolation(self, save_dir, video_path, output_path, frame_interval):
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

        print(f"视频信息: {fps:.2f} FPS, {width}x{height}, 总帧数: {total_frames}")

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

        frame_count = 0
        last_detection_data = {'boxes': {}}  # 初始化为空字典

        # max_process_frames = 100

        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # if frame_count >= max_process_frames: break # 测试用

            frame_count += 1
            current_time_s = round(frame_count / fps, 3)

            need_detection = (frame_count == 1) or (frame_count % frame_interval == 0)

            if need_detection:
                print(f"正在处理关键帧: {frame_count} (时间: {current_time_s}s)")
                detection_data = self.detect_frame(frame, frame_count, current_time_s)

                # 如果 API 失败返回空，我们尽量沿用上一次的结果，或者就留空
                if detection_data and detection_data['boxes']:
                    last_detection_data = detection_data
                    last_timestamp_s = current_time_s
                    self.detection_cache[current_time_s] = detection_data

                    try:
                        keyframe_img = self.draw_detections(frame, detection_data)

                        # 构造文件名，例如: frame_000120.jpg
                        file_name = f"frame_{frame_count:06d}.jpg"
                        save_path = os.path.join(save_dir, file_name)

                        cv2.imwrite(save_path, keyframe_img)
                        print(f"   -> 已保存关键帧图片: {save_path}")
                    except Exception as e:
                        print(f"   -> 保存图片失败: {e}")
            else:
                detection_data = last_detection_data

            if detection_data and detection_data.get('boxes'):
                annotated_frame = self.draw_detections(frame, detection_data)
            else:
                annotated_frame = frame.copy()

            # 在左上角添加状态信息
            status_text = "AI Detection" if need_detection else "Interpolation (Hold)"
            color = (0, 255, 0) if need_detection else (0, 165, 255)
            cv2.putText(annotated_frame, f"Frame {frame_count} | {status_text}", (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

            out.write(annotated_frame)

            if frame_count % frame_interval == 0:
                print(f"进度: {frame_count}/{total_frames} ({frame_count / total_frames * 100:.1f}%)")

        cap.release()
        out.release()
        print(f"处理完成！视频已保存至: {output_path}")

        # 保存缓存数据
        with open("detection_cache.json", 'w', encoding='utf-8') as f:
            serializable = {str(k): v for k, v in self.detection_cache.items()}
            json.dump(serializable, f, indent=2, ensure_ascii=False)


def main():
    # 替换配置
    VIDEO_PATH = "video/test.mp4"  # 输入视频
    OUTPUT_PATH = "video/result_hud.mp4"  # 输出视频
    API_KEY = "sk"
    save_dir = "video/key_frame_qwen3_vl_plus"

    # 确保输出目录存在
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    os.makedirs(save_dir, exist_ok=True)

    processor = VideoInterpolationProcessor(api_key=API_KEY)

    processor.process_video_with_interpolation(
        save_dir, VIDEO_PATH, OUTPUT_PATH, frame_interval=10
    )


if __name__ == "__main__":
    main()