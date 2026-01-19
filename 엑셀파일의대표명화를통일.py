import pandas as pd
import numpy as np
import os
import re

def normalize_company_name(name):
    """
    회사 이름을 정규화하여 유사한 이름을 그룹화하기 쉽게 만듭니다.
    - 소문자로 변환
    - 특정 법인명, 기호, 공백 제거 (LTD, INC, 주식회사 등)
    - 불필요한 공백 제거
    """
    if pd.isna(name):
        return None
    name = str(name).lower()
    # 흔히 사용되는 법인 형태 및 기호 제거 (한글 법인명도 포함)
    name = re.sub(r'\b(inc|llc|ltd|co|corp|gmbh|sa|bv|nv|ag|sarl|plc|lp|llp|group|holdings|주식회사|유한회사|합자회사|합명회사|유한책임회사|법인)\b', '', name)
    name = re.sub(r'[\s.,&()-]+', '', name) # 공백, 점, 콤마, 앰퍼샌드, 괄호, 하이픈 제거
    name = name.strip()
    return name

def unify_applicant_names_v4(input_file_path, output_file_path,
                             applicant_code_col='출원인 대표명화 코드',
                             priority_num_col='최우선출원번호',
                             inventor_col='발명자',
                             eng_applicant_col='출원인 대표명화 영문명',
                             applicant_col='출원인',
                             target_output_col='대표명화'): # 'n' 대신 '대표명화'로 변경
    """
    XLSX 파일에서 여러 기준을 사용하여 출원인 이름을 통일합니다.
    주요 통일 기준: '출원인 대표명화 코드', '최우선출원번호'.
    두 기준이 모두 없는 경우 '출원인'과 '출원인 대표명화 영문명'의 정규화된 조합을 사용하여 통일합니다.
    통일된 '출원인' 값은 '대표명화' 열에 기입됩니다.

    Args:
        input_file_path (str): 원본 XLSX 파일의 전체 경로.
        output_file_path (str): 새로 생성될 XLSX 파일의 전체 경로.
        applicant_code_col (str): 출원인 대표명화 코드가 있는 열 이름.
        priority_num_col (str): 최우선출원번호가 있는 열 이름.
        inventor_col (str): 발명자 열 이름 (현재 그룹화 키에 직접 사용되지 않음).
        eng_applicant_col (str): 출원인 대표명화 영문명이 있는 열 이름.
        applicant_col (str): '출원인' (대표명화 열을 채우고, 폴백 기준으로 사용될 열).
        target_output_col (str): 통일된 이름을 기록할 열 이름 ('대표명화').
    """
    try:
        df = pd.read_excel(input_file_path)
        print(f"파일 '{input_file_path}'을(를) 성공적으로 읽었습니다. 총 {len(df)} 행.")

        # 필수 열 존재 확인
        required_cols = [applicant_code_col, priority_num_col, inventor_col, eng_applicant_col, applicant_col]
        for col in required_cols:
            if col not in df.columns:
                print(f"오류: 필수 열 '{col}'이(가) 파일에 존재하지 않습니다. 열 이름을 확인해 주세요.")
                print(f"현재 파일의 열 목록: {df.columns.tolist()}") # 존재하는 열 목록 출력
                return # 함수 종료

        # '대표명화' 열이 없으면 생성
        if target_output_col not in df.columns:
            df[target_output_col] = pd.NA
        
        # 통일된 출원인을 매핑하기 위한 딕셔너리
        # key: (기준_타입, 값) 튜플, value: 해당 그룹의 대표 '출원인' (원본 값)
        unified_applicant_map = {}
        
        # '대표명화' 열에 데이터를 채우기 위한 임시 리스트
        output_target_column_data = [pd.NA] * len(df) # 변수명 변경

        print("\n--- 각 행 처리 및 그룹화 디버깅 정보 ---")
        for index, row in df.iterrows():
            app_code = row[applicant_code_col]
            priority_num = row[priority_num_col]
            current_applicant_name = row[applicant_col] # '출원인' 값
            eng_applicant_name_from_col = row[eng_applicant_col] # '출원인 대표명화 영문명' 값
            # inventor_name = row[inventor_col] # 현재 그룹화 키에 직접 사용되지 않음

            normalized_current_applicant_name = normalize_company_name(current_applicant_name)
            normalized_eng_applicant_name = normalize_company_name(eng_applicant_name_from_col)

            group_key = None
            representative_name = None

            debug_info = f"행 {index}: "
            debug_info += f"코드='{app_code}', 우선번호='{priority_num}', 출원인='{current_applicant_name}', 영문명='{eng_applicant_name_from_col}' -> "

            # 그룹 키 결정 (우선순위: 출원인 대표명화 코드 -> 최우선출원번호 -> 정규화된 출원인/영문명 조합)
            if pd.notna(app_code) and str(app_code).strip() != '':
                group_key = ('code', str(app_code).strip().upper())
                debug_info += f"그룹키 (코드): {group_key} "
            elif pd.notna(priority_num) and str(priority_num).strip() != '':
                group_key = ('priority', str(priority_num).strip().upper())
                debug_info += f"그룹키 (우선번호): {group_key} "
            else:
                # '출원인'과 '출원인 대표명화 영문명'의 정규화된 값을 조합하여 그룹키 생성
                combined_normalized_name_parts = []
                if normalized_current_applicant_name is not None and normalized_current_applicant_name != '':
                    combined_normalized_name_parts.append(normalized_current_applicant_name)
                if normalized_eng_applicant_name is not None and normalized_eng_applicant_name != '':
                    combined_normalized_name_parts.append(normalized_eng_applicant_name)
                
                if combined_normalized_name_parts:
                    # 조합된 이름을 정렬하고 중복을 제거하여 순서에 상관없이 동일한 키가 되도록 함
                    combined_normalized_key = "_".join(sorted(list(set(combined_normalized_name_parts))))
                    group_key = ('normalized_combined', combined_normalized_key)
                    debug_info += f"그룹키 (정규화 조합): {group_key} "
                else:
                    debug_info += "어떤 그룹키도 생성되지 않음. " # 모든 기준이 비어있는 경우

            if group_key is not None:
                if group_key in unified_applicant_map:
                    # 이미 그룹이 존재하면 기존 대표 이름 사용
                    representative_name = unified_applicant_map[group_key]
                    debug_info += f"기존 그룹에 속함. 대표명='{representative_name}'"
                else:
                    # 새로운 그룹이면 현재 행의 '출원인' 값을 대표 이름으로 설정
                    representative_name = current_applicant_name # '출원인' 열의 원본 값 사용
                    unified_applicant_map[group_key] = representative_name
                    debug_info += f"새로운 그룹 생성. 대표명='{representative_name}'"
            else:
                # 모든 그룹화 기준이 비어있으면, 현재 '출원인' 값을 그대로 사용 (통일되지 않음)
                representative_name = current_applicant_name
                debug_info += f"어떤 기준도 만족 안함. 대표명='{representative_name}'"
            
            output_target_column_data[index] = representative_name
            print(debug_info) # 각 행의 처리 결과 출력

        df[target_output_col] = output_target_column_data

        print("\n--- 처리 완료 ---")
        non_na_count_target_col = df[target_output_col].count()
        print(f"'{target_output_col}' 열에 채워진 유효한 데이터 수: {non_na_count_target_col} / {len(df)}")
        if non_na_count_target_col == 0:
            print(f"경고: '{target_output_col}' 열에 유효한 데이터가 전혀 채워지지 않았습니다. 입력 데이터와 조건 확인이 필요합니다.")


        # 새로운 엑셀 파일로 저장
        # 사용자 요청에 따라 output_file_name을 original_file_name과 다르게 유지하여 원본 덮어쓰기 방지
        df.to_excel(output_file_path, index=False)

        print(f"성공적으로 출원인 이름이 통일된 파일이 '{output_file_path}'로 저장되었습니다.")

    except FileNotFoundError:
        print(f"오류: '{input_file_path}' 파일을 찾을 수 없습니다. 파일 경로를 확인해 주세요.")
    except Exception as e:
        print(f"처리 중 오류가 발생했습니다: {e}")

# --- 사용 예시 ---
if __name__ == "__main__":
    # 공통 경로 정의
    base_path = r"C:\Users\donsh\Desktop\PYTHON"

    # 원본 파일명 및 출력 파일명
    original_file_name = "TextDown_20250625_pm041252_4817_new.xlsx"
    output_file_name = "TextDown_20250625_pm041252_4817_new1.xlsx" # 원본 덮어쓰기 방지를 위해 _new1.xlsx로 유지

    # 전체 파일 경로 생성
    input_excel_file_path = os.path.join(base_path, original_file_name)
    output_excel_file_path = os.path.join(base_path, output_file_name)

    # 함수 호출 (target_output_col을 '대표명화'로 변경)
    unify_applicant_names_v4(
        input_excel_file_path,
        output_excel_file_path,
        applicant_code_col='출원인 대표명화 코드',
        priority_num_col='최우선출원번호',
        inventor_col='발명자',
        eng_applicant_col='출원인 대표명화 영문명',
        applicant_col='출원인',
        target_output_col='대표명화' # 이 부분이 변경되었습니다.
    )