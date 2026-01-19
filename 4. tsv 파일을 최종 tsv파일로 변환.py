import os

def process_tsv_file_with_fixed_path():
    """
    고정된 경로에서 TSV 파일을 처리하여 첫 번째 열(시간구간)을 제거하고,
    '영어 원문' 열에 [sound:음성파일이름.mp3]을 삽입합니다.
    음성파일이름은 0001부터 1씩 증가합니다.
    입출력 경로는 C:\\Users\\donsh\\Desktop\\OneDrive\\Desktop\\[영어]\\111\\ 로 고정됩니다.
    """
    
    # 고정된 입출력 경로 - 역슬래시를 두 번씩 사용합니다.
    # r"" (raw string)이 작동하지 않는 경우, 이 방법이 가장 확실합니다.
    base_folder_path = "C:\\Users\\donsh\\Desktop\\OneDrive\\Desktop\\[영어]\\111"
    input_filename = "tsv.tsv"
    output_filename = "final.tsv"

    input_file_path = os.path.join(base_folder_path, input_filename)
    output_file_path = os.path.join(base_folder_path, output_filename)

    if not os.path.exists(input_file_path):
        print(f"오류: 입력 파일 '{input_file_path}'을(를) 찾을 수 없습니다.")
        return

    processed_lines = []
    sound_file_counter = 1 # 음성 파일 이름 카운터 (0001부터 시작)

    print(f"'{input_file_path}' 파일 처리 시작...")

    try:
        with open(input_file_path, 'r', encoding='utf-8') as infile:
            header = infile.readline().strip() # 첫 번째 줄은 헤더
            
            # 헤더에서 '시간구간' 항목 제거 및 재구성
            header_parts = header.split('\t')
            if "시간구간" in header_parts and header_parts[0] == "시간구간": # 첫 번째 열이 '시간구간'인지 명확히 확인
                header_parts.pop(0) # 첫 번째 열 (시간구간) 제거
                new_header = '\t'.join(header_parts)
                processed_lines.append(new_header)
            else:
                print("경고: 헤더의 첫 번째 열이 '시간구간'이 아니거나, '시간구간' 열이 없습니다. 헤더를 그대로 사용합니다.")
                processed_lines.append(header) # '시간구간'이 없으면 헤더 그대로 추가

            for line in infile:
                line = line.strip()
                if not line: # 빈 줄 건너뛰기
                    continue

                parts = line.split('\t')
                
                # 첫 번째 열 (시간구간) 제거
                if len(parts) > 0:
                    parts.pop(0) # 시간구간 항목 제거

                # "영어 원문" 열 (이제 인덱스 1)에 [sound:...] 삽입
                # 이 코드는 첫 번째 열 제거 후 '영어 원문'이 두 번째 열 (인덱스 1)에 있다고 가정합니다.
                
                if len(parts) > 1: # 최소한 '한글 해석'과 '영어 원문'이 있어야 함
                    sound_filename = f"{sound_file_counter:04d}.mp3" # 0001.mp3, 0002.mp3 등
                    parts[1] = f"{parts[1]} [sound:{sound_filename}]"
                    sound_file_counter += 1
                else:
                    print(f"경고: 처리할 수 없는 행입니다 (충분한 열이 없음): {line}")
                    # 열이 부족한 경우 해당 라인은 시간구간만 제거하고 그대로 추가
                    processed_lines.append('\t'.join(parts))
                    continue

                processed_lines.append('\t'.join(parts))

        # 결과를 새 파일에 쓰기
        with open(output_file_path, 'w', encoding='utf-8') as outfile:
            for processed_line in processed_lines:
                outfile.write(processed_line + '\n')

        print(f"'{input_filename}' 파일 처리가 완료되어 '{output_filename}' (으)로 '{base_folder_path}'에 저장되었습니다.")
        print(f"총 {sound_file_counter - 1}개의 음성 파일 참조가 삽입되었습니다.")

    except Exception as e:
        print(f"파일 처리 중 오류 발생: {e}")

# 함수 실행
if __name__ == "__main__":
    process_tsv_file_with_fixed_path()