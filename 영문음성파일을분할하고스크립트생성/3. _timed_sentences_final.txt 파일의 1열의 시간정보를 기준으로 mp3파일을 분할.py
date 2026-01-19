import os
import re
from pydub import AudioSegment
from pydub.utils import mediainfo # mp3 파일의 정보 (원본 이름, 확장자 등)를 얻기 위해

# --- 설정 부분 ---
# _timed_sentences_final.txt 파일과 원본 mp3 파일이 있는 폴더 경로 지정
folder_path = r"C:\Users\donsh\Desktop\OneDrive\Desktop\[영어]\111"

# --- 코드 시작 ---

# '_timed_sentences_final.txt' 파일만 필터링
txt_files = []
# 정규 표현식 패턴: 파일명이 '_timed_sentences_final.txt'로 끝나는지 확인
# 캡처 그룹 (.*?)를 사용하여 원본 파일명 부분을 추출
txt_pattern = re.compile(r'^(.*?)_timed_sentences_final\.txt$')

for file_name in os.listdir(folder_path):
    match = txt_pattern.match(file_name)
    if match:
        txt_files.append(file_name)

if not txt_files:
    print(f"오류: '{folder_path}'에서 '_timed_sentences_final.txt' 파일을 찾을 수 없습니다.")
    exit()

print(f"'{folder_path}'에서 다음 .txt 파일을 찾았습니다: {txt_files}")

for txt_file_name in txt_files:
    # 원본 MP3 파일명 추출 (예: 'AAA_timed_sentences_final.txt' -> 'AAA.mp3')
    base_name_match = txt_pattern.match(txt_file_name)
    if not base_name_match:
        print(f"경고: '{txt_file_name}'에서 원본 파일명을 추출할 수 없습니다. 건너뜜니다.")
        continue
    
    original_mp3_base_name = base_name_match.group(1)
    original_mp3_path = os.path.join(folder_path, f"{original_mp3_base_name}.mp3")

    if not os.path.exists(original_mp3_path):
        print(f"오류: '{original_mp3_path}' 파일을 찾을 수 없습니다. '{txt_file_name}'에 해당하는 MP3가 없습니다.")
        continue

    print(f"\n--- '{txt_file_name}' 및 '{original_mp3_path}' 처리 시작 ---")

    try:
        # 원본 MP3 파일 로드
        audio = AudioSegment.from_mp3(original_mp3_path)
        print(f"'{original_mp3_base_name}.mp3' 파일을 성공적으로 로드했습니다.")
        
        # 분할된 MP3 파일을 저장할 새 폴더 생성
        output_subfolder = os.path.join(folder_path, f"{original_mp3_base_name}_sentences")
        os.makedirs(output_subfolder, exist_ok=True)
        print(f"분할된 파일을 저장할 폴더: '{output_subfolder}'")

        # .txt 파일 읽기 및 MP3 분할
        txt_file_path = os.path.join(folder_path, txt_file_name)
        
        sentence_count = 0
        with open(txt_file_path, "r", encoding="utf-8") as f:
            for line in f:
                # 라인에서 시작 시각과 종료 시각 추출 (예: "[9.92 - 16.40] First of all...")
                time_match = re.match(r'\[(\d+\.\d{2}) - (\d+\.\d{2})\]', line)
                
                if time_match:
                    start_time_sec = float(time_match.group(1))
                    end_time_sec = float(time_match.group(2))
                    
                    # pydub는 밀리초(ms) 단위를 사용
                    # 0.1초 (100ms) 여유를 두도록 시작 시간을 앞당기고 종료 시간을 늦춤
                    start_time_ms = max(0, (start_time_sec * 1000) - 100) # 시작 시간은 0ms보다 작아질 수 없음
                    end_time_ms = (end_time_sec * 1000) + 100

                    # 시작 시간이 종료 시간보다 크거나 같으면 건너뜀 (잘못된 데이터 방지)
                    if start_time_ms >= end_time_ms:
                        print(f"경고: 유효하지 않은 시간 범위 감지 ({start_time_sec:.2f} - {end_time_sec:.2f}초, 조정 후: {start_time_ms/1000:.2f} - {end_time_ms/1000:.2f}초). 이 문장은 건너뜁니다.")
                        continue

                    # 오디오 길이보다 긴 경우 조정
                    if end_time_ms > len(audio):
                        end_time_ms = len(audio)
                        print(f"정보: 조정된 종료 시간 ({end_time_ms/1000:.2f}초)이 오디오 길이를 초과하여 {end_time_ms/1000:.2f}초로 조정했습니다.")
                    
                    # 분할된 오디오 추출
                    sentence_audio = audio[start_time_ms:end_time_ms]
                    
                    sentence_count += 1
                    # 분할된 파일 이름 (원본MP3파일명_0001, 원본MP3파일명_0002 등)
                    output_file_name = os.path.join(output_subfolder, f"{original_mp3_base_name}_{sentence_count:04d}.mp3") # 04d는 4자리 숫자로 포맷팅 (0001, 0002 등)
                    
                    # 분할된 MP3 파일 저장
                    sentence_audio.export(output_file_name, format="mp3")
                    print(f"✅ '{output_file_name}' ({start_time_ms/1000:.2f}-{end_time_ms/1000:.2f}초) 저장 완료.")
                else:
                    print(f"경고: 시간 정보를 파싱할 수 없는 라인: {line.strip()}")

        print(f"--- '{original_mp3_base_name}.mp3' 파일에서 {sentence_count}개의 문장을 분할하여 저장했습니다. ---")

    except FileNotFoundError as e:
        print(f"오류: '{e.filename}' 파일을 찾을 수 없습니다. ffmpeg이 설치되어 있고 PATH에 추가되었는지 확인하세요.")
    except Exception as e:
        print(f"오류 발생 중 '{txt_file_name}' 처리: {e}")

print("\n모든 MP3 파일 분할 작업이 완료되었습니다.")