import whisper
import os
import re

# Whisper 모델 로드
model = whisper.load_model("base")

# 폴더 경로 지정
folder_path = r"C:\Users\donsh\Desktop\OneDrive\Desktop\[영어]\111"

# '_part숫자' 형식의 mp3 파일만 필터링
part_files = []
pattern = re.compile(r'_part(\d+)\.mp3$')

for file in os.listdir(folder_path):
    if pattern.search(file):
        part_files.append(file)

# 정렬: part1, part2, ..., partN 순으로
part_files.sort(key=lambda x: int(pattern.search(x).group(1)))

# Whisper로 변환 및 저장
for file_name in part_files:
    audio_path = os.path.join(folder_path, file_name)
    print(f"🎧 변환 중: {audio_path}")

    result = model.transcribe(audio_path)
    
    txt_path = audio_path.replace(".mp3", ".txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        for segment in result["segments"]:
            f.write(segment["text"] + "\n")

    print(f"✅ 저장 완료: {txt_path}")
