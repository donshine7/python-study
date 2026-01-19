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
    txt_path = audio_path.replace(".mp3", "_timed_sentences_fixed.txt") 

    # 텍스트 파일에 문장 단위로 시간 정보와 함께 저장
    with open(txt_path, "w", encoding="utf-8") as f:
        # 모든 단어 정보를 하나의 리스트로 통합
        all_words_with_timestamps = []
        for segment in result["segments"]:
            if "words" in segment:
                all_words_with_timestamps.extend(segment["words"])
        
        # 문장 처리를 위한 버퍼 및 변수 초기화
        current_sentence_buffer_words = [] # 현재 처리 중인 문장의 단어 정보 (WordInfo 딕셔너리)
        
        # 모든 단어를 순회하며 문장 분리 및 저장
        for i, word_info in enumerate(all_words_with_timestamps):
            # 단어 텍스트와 시작/종료 시간
            word_text = word_info["word"].strip()
            
            if not word_text: # 빈 단어는 건너뛰기
                continue

            current_sentence_buffer_words.append(word_info) # 단어 정보 전체를 버퍼에 추가

            # 현재 버퍼의 모든 단어를 합쳐 전체 텍스트 생성
            full_buffer_text = "".join([w["word"] for w in current_sentence_buffer_words]).strip()
            
            # pysbd를 사용하여 문장 분리 시도
            # clean=False 이므로 원본 구두점 유지하며 문장 분리
            sentences = sentence_splitter.segment(full_buffer_text)

            # 버퍼에 한 개 이상의 완성된 문장이 있거나, 현재 단어가 마지막 단어인 경우
            # (마지막 단어의 경우, pysbd가 문장 끝 기호가 없어도 마지막 텍스트를 문장으로 간주하도록 함)
            if len(sentences) > 1 or (i == len(all_words_with_timestamps) - 1 and sentences):
                
                # 마지막 문장(아직 완성되지 않았을 수 있는 부분)을 제외한 나머지 완성된 문장들을 처리
                sentences_to_process = sentences[:-1] if len(sentences) > 1 else sentences
                if i == len(all_words_with_timestamps) - 1 and len(sentences) == 1:
                    sentences_to_process = sentences # 마지막 단어라면 버퍼의 모든 문장을 처리

                for sentence_text in sentences_to_process:
                    sentence_text = sentence_text.strip()
                    if not sentence_text:
                        continue
                    
                    # 이 문장을 구성하는 단어들의 시작과 끝을 찾아 타임스탬프 결정
                    sentence_start_time = -1
                    sentence_end_time = -1
                    
                    temp_text_builder = []
                    words_in_current_output_sentence = []

                    # 버퍼의 시작부터 현재 단어까지 역추적하며 해당 문장을 찾음
                    # 이 부분은 문장과 단어 매칭의 핵심입니다.
                    found_sentence = False
                    for k in range(len(current_sentence_buffer_words)):
                        word_to_check = current_sentence_buffer_words[k]
                        temp_text_builder.append(word_to_check["word"])
                        words_in_current_output_sentence.append(word_to_check)

                        if sentence_start_time == -1:
                            sentence_start_time = word_to_check["start"]

                        # 현재까지 합쳐진 텍스트가 추출하려는 문장과 일치하는지 확인
                        # 이 부분은 pysbd가 나눈 문장을 정확히 단어와 매칭시키기 위해 중요합니다.
                        combined_temp_text = "".join(temp_text_builder).strip()
                        
                        if combined_temp_text == sentence_text:
                            sentence_end_time = word_to_check["end"]
                            found_sentence = True
                            break
                    
                    if found_sentence:
                        f.write(f"[{sentence_start_time:.2f} - {sentence_end_time:.2f}] {sentence_text}\n")
                    else:
                        logging.warning(f"경고: 문장 '{sentence_text}'에 대한 정확한 단어 매핑을 찾을 수 없습니다. 임시 타임스탬프 사용.")
                        # 정확한 매핑을 찾지 못한 경우, 버퍼의 시작과 현재 단어의 끝을 사용
                        if current_sentence_buffer_words:
                             f.write(f"[{current_sentence_buffer_words[0]['start']:.2f} - {current_sentence_buffer_words[-1]['end']:.2f}] {full_buffer_text}\n")
                        else: # 비정상적인 경우 (버퍼가 비어있음)
                            logging.error(f"오류: 처리할 문장과 일치하는 단어가 버퍼에 없습니다. 텍스트: {sentence_text}")

                # 처리된 문장에 해당하는 단어들을 버퍼에서 제거
                # 이 부분이 핵심: pysbd가 분리한 문장에 해당하는 단어들만 버퍼에서 제거해야 함.
                # 예를 들어, full_buffer_text에서 처리된 문장(들)의 길이를 계산하여 해당 길이만큼의 단어들을 버퍼에서 제거
                
                # 남아있는 텍스트를 다음 문장의 시작으로 설정
                if len(sentences) > 1:
                    remaining_text = sentences[-1].strip() # 마지막 문장이 다음 루프의 시작
                    
                    # remaining_text를 구성하는 단어들을 current_sentence_buffer_words에서 찾아서 다시 버퍼에 넣음
                    new_buffer_words = []
                    current_len = 0
                    start_index_for_remaining = -1

                    # 남아있는 텍스트가 현재 버퍼의 어디서부터 시작하는지 찾기
                    for k, word_b in enumerate(current_sentence_buffer_words):
                        if "".join([w["word"] for w in current_sentence_buffer_words[k:]]).strip().startswith(remaining_text):
                            start_index_for_remaining = k
                            break
                    
                    if start_index_for_remaining != -1:
                        new_buffer_words = current_sentence_buffer_words[start_index_for_remaining:]
                    else: # 예외 상황 (정확히 매칭되지 않는 경우)
                        logging.warning(f"경고: 남은 텍스트 '{remaining_text}'에 대한 단어 매핑을 찾을 수 없습니다. 버퍼를 초기화합니다.")
                        new_buffer_words = []
                    
                    current_sentence_buffer_words = new_buffer_words
                else: # 마지막 단어가 문장 끝이어서 버퍼의 모든 문장을 처리한 경우
                    current_sentence_buffer_words = [] # 버퍼 초기화
            
            # 모든 단어를 처리한 후, 버퍼에 남은 미처리 단어들을 마지막 문장으로 간주하고 출력 (예: 파일의 끝에서 문장이 잘린 경우)
            if i == len(all_words_with_timestamps) - 1 and current_sentence_buffer_words:
                final_sentence_text = "".join([w["word"] for w in current_sentence_buffer_words]).strip()
                if final_sentence_text:
                    final_start_time = current_sentence_buffer_words[0]["start"]
                    final_end_time = current_sentence_buffer_words[-1]["end"]
                    f.write(f"[{final_start_time:.2f} - {final_end_time:.2f}] {final_sentence_text}\n")
                    
    logging.info(f"✅ 저장 완료: {txt_path}")

logging.info("\n모든 MP3 파일의 변환 및 시간 정보 저장이 완료되었습니다.")