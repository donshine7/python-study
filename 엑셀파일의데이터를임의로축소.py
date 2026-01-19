import pandas as pd
import numpy as np
import os # 파일 경로 조작을 위해 os 모듈 임포트

def reduce_excel_rows(input_file_path, output_file_path, ratio=5):
    """
    XLSX 파일에서 데이터를 읽어와 무작위로 행을 줄여 새로운 XLSX 파일을 생성합니다.

    Args:
        input_file_path (str): 원본 XLSX 파일의 전체 경로.
        output_file_path (str): 새로 생성될 XLSX 파일의 전체 경로.
        ratio (int): 행을 줄일 비율 (예: 5는 1/5로 줄임).
    """
    try:
        # 엑셀 파일 읽기
        df = pd.read_excel(input_file_path)

        # 전체 행 수 확인
        total_rows = len(df)
        print(f"원본 파일 '{input_file_path}'의 전체 행 수: {total_rows}")

        # 무작위로 선택할 행의 수 계산
        rows_to_keep = int(np.ceil(total_rows / ratio))
        print(f"유지할 행 수 (약 1/{ratio} 비율): {rows_to_keep}")

        # 무작위로 행 선택
        # frac=None, n=rows_to_keep를 사용하여 정확히 원하는 수의 행을 선택
        # replace=False는 중복 선택을 방지합니다.
        reduced_df = df.sample(n=rows_to_keep, random_state=42).reset_index(drop=True)
        # random_state를 설정하면 항상 동일한 결과를 얻을 수 있습니다 (재현성).

        # 새로운 엑셀 파일로 저장
        reduced_df.to_excel(output_file_path, index=False)

        print(f"성공적으로 행을 줄인 파일이 '{output_file_path}'로 저장되었습니다.")
        print(f"새 파일의 행 수: {len(reduced_df)}")

    except FileNotFoundError:
        print(f"오류: '{input_file_path}' 파일을 찾을 수 없습니다. 파일 경로를 확인해 주세요.")
    except Exception as e:
        print(f"처리 중 오류가 발생했습니다: {e}")

# --- 사용 예시 ---
if __name__ == "__main__":
    # 공통 경로 정의
    base_path = r"C:\Users\donsh\Desktop\PYTHON\\" # r""를 사용하여 백슬래시를 이스케이프 처리

    # 원본 파일명 및 출력 파일명
    original_file_name = "TextDown_20250625_pm041252_4817.xlsx"
    output_file_name = "TextDown_20250625_pm041252_4817_new.xlsx"

    # 전체 파일 경로 생성
    original_excel_file_path = os.path.join(base_path, original_file_name)
    output_excel_file_path = os.path.join(base_path, output_file_name)

    # 함수 호출
    reduce_excel_rows(original_excel_file_path, output_excel_file_path, ratio=3)