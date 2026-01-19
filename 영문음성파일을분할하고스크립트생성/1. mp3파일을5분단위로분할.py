from pydub import AudioSegment
import math
import os

# 🔧 분할 기준: 5분 = 300,000ms
chunk_length_ms = 5 * 60 * 1000

# 📁 오디오 파일이 있는 폴더 경로
folder_path = r"C:\Users\donsh\Desktop\OneDrive\Desktop\[영어]\Diary of a Wimpy Kid"

# 폴더 내 모든 .mp3 파일을 처리
for file_name in os.listdir(folder_path):
    if file_name.endswith(".mp3"):
        input_path = os.path.join(folder_path, file_name)
        print(f"🔍 처리 중: {input_path}")

        # 🎧 오디오 로드
        audio = AudioSegment.from_mp3(input_path)
        total_length_ms = len(audio)
        num_chunks = math.ceil(total_length_ms / chunk_length_ms)

        # 🔁 파일 분할 및 저장
        for i in range(num_chunks):
            start_time = i * chunk_length_ms
            end_time = min((i + 1) * chunk_length_ms, total_length_ms)
            chunk = audio[start_time:end_time]

            # 저장 파일명 구성 (원본이름_part1.mp3 형식)
            base_name = os.path.splitext(file_name)[0]
            output_file = f"{base_name}_part{i+1}.mp3"
            output_path = os.path.join(folder_path, output_file)

            chunk.export(output_path, format="mp3")
            print(f"✅ 저장 완료: {output_path}")
