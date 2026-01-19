import whisper
import os
import re

# Whisper 모델 로드
# 모델 크기를 필요에 따라 'tiny', 'base', 'small', 'medium', 'large' 등으로 변경할 수 있습니다.
# 'base' 모델은 영어에 특화되어 있으며, 더 큰 모델은 다국어 지원 및 정확도가 높습니다.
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

    # 오디오 변환
    result = model.transcribe(audio_path)
    
    # 출력될 텍스트 파일 경로 설정
    txt_path = audio_path.replace(".mp3", "_timed.txt") # 파일명에 '_timed'를 추가하여 원본과 구분
    
    # 텍스트 파일에 시간 정보와 함께 저장
    with open(txt_path, "w", encoding="utf-8") as f:
        # 각 세그먼트(문장)를 순회하며 시간 정보와 텍스트를 파일에 작성
        for segment in result["segments"]:
            start_time = segment["start"]
            end_time = segment["end"]
            text = segment["text"]
            
            # (시작 시간) - (종료 시간) 텍스트 형식으로 저장
            f.write(f"[{start_time:.2f} - {end_time:.2f}] {text.strip()}\n")
            # strip()을 사용하여 텍스트 앞뒤의 불필요한 공백 제거
            
    print(f"✅ 저장 완료: {txt_path}")

print("\n모든 MP3 파일의 변환 및 시간 정보 저장이 완료되었습니다.")