import re
import os
from docx import Document

def remove_pattern_from_docx(input_path, output_path, pattern):
    """
    .docx 파일에서 특정 패턴을 찾아 삭제하고 새로운 .docx 파일을 생성합니다.

    Args:
        input_path (str): 원본 .docx 파일 경로.
        output_path (str): 수정된 .docx 파일을 저장할 경로.
        pattern (str): 삭제할 정규 표현식 패턴.
    """
    try:
        document = Document(input_path)
        for paragraph in document.paragraphs:
            for run in paragraph.runs:
                run.text = re.sub(pattern, '', run.text)
        document.save(output_path)
        print(f"'{input_path}' 파일에서 '{pattern}' 패턴을 삭제하고 '{output_path}'로 저장했습니다.")
    except FileNotFoundError:
        print(f"오류: '{input_path}' 파일을 찾을 수 없습니다.")
    except Exception as e:
        print(f"오류 발생: {e}")

if __name__ == "__main__":
    input_file_path = r"C:\Users\donsh\Desktop\PYTHON\a. word 파일 편집\심판청구서.docx"
    output_file_path = r"C:\Users\donsh\Desktop\PYTHON\a. word 파일 편집\심판청구서1.docx"
    regex_pattern = r"45-\d{2}"  # '45-' 뒤에 두 자리 숫자를 찾는 정규 표현식

    if input_file_path.endswith(".docx"):
        remove_pattern_from_docx(input_file_path, output_file_path, regex_pattern)
    else:
        print(".doc 파일은 직접 수정하기 어려우므로 .docx 파일로 변환 후 실행해주세요.")