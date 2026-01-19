import whisper
import os
import re
import pysbd
import logging

# 로깅 설정 (선택 사항: 디버깅에 유용)
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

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

# 문장 분리 도구 초기화 (다국어 지원)
sentence_splitter = pysbd.Segmenter(language="en", clean=False) 

# Whisper로 변환 및 저장
for file_name in part_files:
    audio_path = os.path.join(folder_path, file_name)
    logging.info(f"🎧 변환 중: {audio_path}")

    # 오디오 변환 (단어별 타임스탬프 포함)
    result = model.transcribe(audio_path, word_timestamps=True,
                              prepend_punctuations="「“¿([{'“", append_punctuations="”」!,.?)]}'”:;")
    
    # 출력될 텍스트 파일 경로 설정
    txt_path = audio_path.replace(".mp3", "_timed_sentences_final.txt") 

    # 텍스트 파일에 문장 단위로 시간 정보와 함께 저장
    with open(txt_path, "w", encoding="utf-8") as f:
        # 모든 단어 정보를 하나의 리스트로 통합
        all_words_with_timestamps = []
        for segment in result["segments"]:
            if "words" in segment:
                all_words_with_timestamps.extend(segment["words"])
        
        # 문장 처리를 위한 버퍼 및 변수 초기화
        # 이 버퍼는 아직 문장으로 확정되지 않은 단어들을 담고 있습니다.
        current_word_buffer = [] 
        
        # 모든 단어를 순회하며 문장 분리 및 저장
        for i, word_info in enumerate(all_words_with_timestamps):
            word_text_raw = word_info["word"] # Whisper가 제공하는 원본 단어 텍스트 (공백 포함 가능)
            word_text_stripped = word_info["word"].strip() # 공백 제거된 단어 텍스트

            if not word_text_stripped and not word_text_raw.strip() == "": # 의미 없는 빈 단어는 건너뛰기
                continue

            # 현재 단어를 버퍼에 추가
            current_word_buffer.append(word_info)

            # 버퍼의 모든 단어를 이어 붙여 현재까지의 텍스트 생성
            # 이때, Whisper가 제공하는 원본 단어 텍스트(공백 포함)를 그대로 사용하는 것이 중요합니다.
            # pysbd는 구두점과 공백을 포함한 문맥에서 문장을 더 잘 분리합니다.
            full_buffer_text = "".join([w["word"] for w in current_word_buffer])
            
            # pysbd를 사용하여 문장 분리 시도
            sentences = sentence_splitter.segment(full_buffer_text)

            # 이전에 처리된 텍스트의 길이를 추적하여 중복 방지
            # `pysbd`가 항상 새로운 문장을 반환하는 것이 아니라,
            # 버퍼의 전체 텍스트에서 모든 문장을 다시 반환할 수 있기 때문입니다.
            processed_char_count_in_buffer = 0 
            
            # 버퍼에 한 개 이상의 문장이 완성되었는지 확인 (혹은 마지막 단어인 경우)
            if len(sentences) > 0:
                # 마지막 문장만 제외하고 처리 (마지막 문장은 아직 완성되지 않았을 수 있음)
                # 다만, 현재 처리 중인 단어가 'all_words_with_timestamps'의 마지막 단어인 경우,
                # 버퍼에 남아있는 모든 것을 문장으로 간주하고 처리해야 합니다.
                sentences_to_process = sentences[:-1] if len(sentences) > 1 else []
                if i == len(all_words_with_timestamps) - 1: # 마지막 단어라면 모든 문장 처리
                    sentences_to_process = sentences
                
                output_sentences_count = 0 # 이번 반복에서 실제로 출력된 문장 수
                
                for sentence_text in sentences_to_process:
                    sentence_text = sentence_text.strip()
                    if not sentence_text:
                        continue

                    # 이 문장을 구성하는 단어들을 `current_word_buffer`에서 찾기
                    sentence_start_time = -1
                    sentence_end_time = -1
                    
                    temp_word_collector = []
                    found_exact_match = False

                    # 버퍼 내에서 해당 `sentence_text`에 정확히 매칭되는 단어들을 찾아 타임스탬프 결정
                    for k in range(len(current_word_buffer)):
                        word_obj = current_word_buffer[k]
                        temp_word_collector.append(word_obj["word"])
                        
                        current_combined_text = "".join(temp_word_collector).strip()
                        
                        if sentence_start_time == -1:
                            sentence_start_time = word_obj["start"]
                        
                        if current_combined_text == sentence_text:
                            sentence_end_time = word_obj["end"]
                            found_exact_match = True
                            processed_char_count_in_buffer = len("".join(temp_word_collector)) # 처리된 문자의 원본 길이
                            output_sentences_count += 1
                            break # 문장 찾았으면 이 단어 루프 종료
                        
                    if found_exact_match and sentence_start_time != -1 and sentence_end_time != -1:
                        f.write(f"[{sentence_start_time:.2f} - {sentence_end_time:.2f}] {sentence_text}\n")
                        
                    elif found_exact_match: # 타임스탬프 오류는 아니지만 뭔가 잘못된 경우
                         logging.warning(f"경고: 문장 '{sentence_text}'에 대한 시간 정보가 불완전합니다. 출력: [{sentence_start_time:.2f} - {sentence_end_time:.2f}] {sentence_text}")
                    else: # 정확한 매칭을 찾지 못한 경우 (일반적으로 발생해서는 안 됨)
                        logging.warning(f"경고: 문장 '{sentence_text}'에 대한 단어 매핑을 버퍼에서 찾지 못했습니다. 스킵하거나 fallback 처리.")
                        # 이 문장이 실제로 출력되지 않도록 함. (혹은 fallback 로직 추가)
                
                # 처리된 문장들만큼 `current_word_buffer`에서 단어를 제거
                # 이 부분이 중복 출력을 막는 핵심입니다.
                if output_sentences_count > 0:
                    # `processed_char_count_in_buffer`는 마지막으로 매칭된 문장의 원본 길이입니다.
                    # 이를 기반으로 버퍼에서 단어들을 제거해야 합니다.
                    # 가장 간단하고 효과적인 방법은 `pysbd`가 반환한 `sentences_to_process`의 전체 텍스트 길이를 구하고,
                    # 이 길이만큼의 단어들을 버퍼에서 제거하는 것입니다.
                    
                    total_chars_processed_by_pysbd = 0
                    for s in sentences_to_process:
                        total_chars_processed_by_pysbd += len(s) # pysbd가 반환한 원본 문장 길이

                    new_buffer = []
                    current_len = 0
                    words_to_remove_count = 0

                    # 처리된 문장들에 해당하는 단어들을 정확히 찾아 제거
                    for word_obj in current_word_buffer:
                        if current_len < total_chars_processed_by_pysbd:
                            current_len += len(word_obj["word"])
                            words_to_remove_count += 1
                        else:
                            new_buffer.append(word_obj)
                    
                    current_word_buffer = new_buffer
                
    logging.info(f"✅ 저장 완료: {txt_path}")

logging.info("\n모든 MP3 파일의 변환 및 시간 정보 저장이 완료되었습니다.")