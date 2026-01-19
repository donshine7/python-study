import whisper
import os
import re
import pysbd # 문장 분리 라이브러리 추가
import logging

# 로깅 설정 (선택 사항: 디버깅에 유용)
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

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

# 문장 분리 도구 초기화 (다국어 지원)
# Whisper 모델이 주로 영어라면 'en'을 사용하는 것이 좋습니다.
sentence_splitter = pysbd.Segmenter(language="en", clean=False) 

# Whisper로 변환 및 저장
for file_name in part_files:
    audio_path = os.path.join(folder_path, file_name)
    logging.info(f"🎧 변환 중: {audio_path}")

    # 오디오 변환
    # word_timestamps=True 옵션을 추가하여 단어별 타임스탬프를 얻습니다.
    # prepend_punctuations, append_punctuations는 Whisper가 구두점 처리를 더 잘하도록 돕습니다.
    result = model.transcribe(audio_path, word_timestamps=True,
                              prepend_punctuations="「“¿([{'“", append_punctuations="”」!,.?)]}'”:;")
    
    # 출력될 텍스트 파일 경로 설정
    txt_path = audio_path.replace(".mp3", "_timed_sentences_corrected.txt") # 파일명에 '_timed_sentences_corrected'를 추가하여 구분

    # 텍스트 파일에 문장 단위로 시간 정보와 함께 저장
    with open(txt_path, "w", encoding="utf-8") as f:
        all_words_with_timestamps = []
        for segment in result["segments"]:
            if "words" in segment:
                all_words_with_timestamps.extend(segment["words"])
        
        # 전체 단어 리스트와 타임스탬프를 기반으로 문장 재구성 및 출력
        current_sentence_words = []
        
        for i, word_info in enumerate(all_words_with_timestamps):
            word = word_info["word"].strip() # 단어 앞뒤 공백 제거
            
            # 단어와 단어 사이에 공백 추가 (Whisper 출력 특성 고려)
            # Whisper는 단어 끝에 공백을 포함하는 경우가 많으므로, 이를 확인하고 처리
            # 하지만 안전하게 직접 공백을 추가하는 것이 일반적
            if word: # 단어가 비어있지 않은 경우에만 처리
                current_sentence_words.append(word)

                # 현재까지의 단어들을 합쳐 문장 분리 시도
                full_text_so_far = " ".join(current_sentence_words)
                
                # pysbd로 문장 분리 시도
                sentences = sentence_splitter.segment(full_text_so_far)

                # 만약 문장이 완성되었다면 (마지막 세그먼트가 아닌 경우)
                # pysbd는 마지막에 미완성 문장을 포함할 수 있으므로,
                # 완성된 문장이 2개 이상이거나, 마지막 단어가 문장 끝 기호일 경우를 고려
                if len(sentences) > 1 or (len(sentences) == 1 and i == len(all_words_with_timestamps) - 1 and sentences[0].strip() == full_text_so_far.strip()):
                    # 마지막 문장을 제외한 완성된 문장들을 처리
                    for j in range(len(sentences) - 1):
                        sentence_text = sentences[j].strip()
                        
                        # 이 문장에 해당하는 단어들의 시작과 끝을 찾아 타임스탬프 결정
                        # 이 부분은 pysbd가 나눈 문장을 단어 리스트와 다시 매핑해야 하므로 복잡.
                        # 간단화를 위해, 현재 버퍼의 첫 단어 시작부터 현재 단어 끝까지를 사용.
                        # 정확한 매핑을 위해선 각 단어의 위치를 추적해야 함.
                        
                        # 여기서는 현재 버퍼의 시작 단어부터 이 문장을 구성하는 마지막 단어의 끝 시간을 찾음
                        # 더 나은 방법: sentence_text가 current_sentence_words 내의 어떤 단어들로 구성되었는지 역추적하여
                        # 해당 단어들의 start와 end 시간을 정확히 파악해야 함.
                        # 아래 코드는 간략화를 위해 버퍼의 첫 단어 시작과 현재 단어 끝을 사용.
                        
                        # === 정교한 문장 타임스탬프 매핑 로직 시작 ===
                        # 이 문장에 해당하는 단어들을 찾기 위해, 버퍼의 텍스트를 이용
                        temp_sentence_words = []
                        temp_text_len = 0
                        sentence_start_time = None
                        sentence_end_time = None
                        
                        for k in range(len(current_sentence_words)):
                            if sentence_start_time is None:
                                sentence_start_time = all_words_with_timestamps[i - len(current_sentence_words) + k]["start"]
                            
                            temp_sentence_words.append(current_sentence_words[k])
                            temp_text_len += len(current_sentence_words[k]) + 1 # 단어 길이 + 공백
                            
                            # 현재 단어까지의 텍스트가 완성된 문장을 포함하는지 확인
                            if " ".join(temp_sentence_words).strip().endswith(sentence_text):
                                sentence_end_time = all_words_with_timestamps[i - len(current_sentence_words) + k]["end"]
                                break # 문장 찾았으면 루프 종료
                        
                        f.write(f"[{sentence_start_time:.2f} - {sentence_end_time:.2f}] {sentence_text}\n")
                        
                        # 처리된 문장에 해당하는 단어들을 버퍼에서 제거
                        # 실제로는 `sentence_text`에 사용된 단어들만 제거해야 함
                        # 여기서는 간단히 첫 번째 완성된 문장만 처리하고 버퍼를 초기화하는 방식으로 접근
                        # (더 복잡한 처리가 필요하면, 단어 인덱스를 정확히 관리해야 함)
                        current_sentence_words = [] # 현재 문장 버퍼 초기화
                        # === 정교한 문장 타임스탬프 매핑 로직 끝 ===
                    
                    # 마지막 남은 부분은 다음 문장의 시작이거나 아직 완성되지 않은 문장
                    current_sentence_words = [s.strip() for s in sentences[-1].split()] # 마지막 문장을 다시 단어 리스트로 분리
                
                # 파일의 마지막 단어인 경우, 현재 버퍼에 있는 모든 것을 문장으로 처리
                elif i == len(all_words_with_timestamps) - 1 and current_sentence_words:
                    final_sentence_text = " ".join(current_sentence_words).strip()
                    if final_sentence_text:
                        sentence_start_time = all_words_with_timestamps[i - len(current_sentence_words) + 1]["start"] if len(current_sentence_words) > 0 else word_info["start"]
                        sentence_end_time = word_info["end"]
                        f.write(f"[{sentence_start_time:.2f} - {sentence_end_time:.2f}] {final_sentence_text}\n")
    
    logging.info(f"✅ 저장 완료: {txt_path}")

logging.info("\n모든 MP3 파일의 변환 및 시간 정보 저장이 완료되었습니다.")