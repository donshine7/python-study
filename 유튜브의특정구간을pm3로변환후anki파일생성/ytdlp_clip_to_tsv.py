import os
import re
import csv
import argparse
import logging
from typing import List, Tuple, Optional

from yt_dlp import YoutubeDL
from pydub import AudioSegment
import whisper
import pysbd

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")


# ---------- 유틸 ----------
def ensure_dir(path: str):
    os.makedirs(path, exist_ok=True)

def sanitize_filename(name: str) -> str:
    """
    파일명을 영문 소문자로 변환하고,
    공백 제거 + 특수문자 제거 (알파벳, 숫자, ., _ 만 허용)
    """
    name = name.lower()
    name = name.replace(" ", "")
    name = re.sub(r"[^a-z0-9._-]", "", name)
    return name

def sanitize_path(path: str) -> str:
    d, f = os.path.split(path)
    clean_f = sanitize_filename(f)
    new_path = os.path.join(d, clean_f)
    if path != new_path and os.path.exists(path):
        os.rename(path, new_path)
    return new_path

def parse_hhmmss_to_ms(s: str) -> int:
    s = s.strip()
    parts = s.split(":")
    if len(parts) == 1:
        h, m, sec = 0, 0, float(parts[0])
    elif len(parts) == 2:
        h, m, sec = 0, int(parts[0]), float(parts[1])
    elif len(parts) == 3:
        h, m, sec = int(parts[0]), int(parts[1]), float(parts[2])
    else:
        raise ValueError(f"시간 형식 오류: {s}")
    return int(round((h * 3600 + m * 60 + sec) * 1000))

def parse_range(expr: str) -> Tuple[int, int]:
    m = re.match(r'^\[(.+?)\]\s*-\s*\[(.+?)\]\s*$', expr)
    if not m:
        raise ValueError("시간구간 형식은 [HH:MM:SS]-[HH:MM:SS] 또는 [MM:SS]-[MM:SS] 이어야 합니다.")
    start_ms = parse_hhmmss_to_ms(m.group(1))
    end_ms = parse_hhmmss_to_ms(m.group(2))
    if end_ms <= start_ms:
        raise ValueError(f"종료시간이 시작시간보다 작거나 같습니다: {expr}")
    return start_ms, end_ms

def find_mp3_in_requested_downloads(info_dict) -> List[str]:
    paths = []
    for req in info_dict.get("requested_downloads", []):
        p = req.get("filepath")
        if p and p.lower().endswith(".mp3"):
            paths.append(p)
    if "entries" in info_dict and info_dict["entries"]:
        for e in info_dict["entries"]:
            paths.extend(find_mp3_in_requested_downloads(e))
    return paths


# ---------- 0) 유튜브 → MP3 ----------
def download_youtube_to_mp3(url: str, outdir: str, prefix: Optional[str] = None, single_only=True) -> Tuple[str, str]:
    ensure_dir(outdir)
    prefix = (prefix.strip() + "_") if prefix else ""
    outtmpl = os.path.join(outdir, f"{prefix}%(title)s_%(id)s.%(ext)s")

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
        "noplaylist": True if single_only else False,
    }

    with YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)

    mp3s = find_mp3_in_requested_downloads(info)
    if not mp3s:
        raise RuntimeError("MP3 추출에 실패했습니다. ffmpeg 설치 및 PATH 등록을 확인하세요.")

    mp3_path = sanitize_path(mp3s[0])
    base_no_ext = os.path.splitext(os.path.basename(mp3_path))[0]
    return mp3_path, base_no_ext


# ---------- 1) 지정 구간 자르기 ----------
def cut_clip(src_mp3: str, start_ms: int, end_ms: int, outdir: str, base_no_ext: str) -> str:
    audio = AudioSegment.from_mp3(src_mp3)
    clip = audio[start_ms:end_ms]
    clip_name = sanitize_filename(f"{base_no_ext}_clip_{start_ms//1000:06d}-{end_ms//1000:06d}.mp3")
    clip_path = os.path.join(outdir, clip_name)
    clip.export(clip_path, format="mp3")
    return clip_path


# ---------- 2) Whisper 전사 ----------
def transcribe_to_timed_sentences(mp3_path: str, model_name="base") -> str:
    model = whisper.load_model(model_name)
    splitter = pysbd.Segmenter(language="en", clean=False)
    result = model.transcribe(mp3_path, word_timestamps=True)

    all_words = []
    for seg in result.get("segments", []):
        if "words" in seg:
            all_words.extend(seg["words"])

    current_buf, lines_out = [], []
    for i, w in enumerate(all_words):
        raw = w["word"]
        if not raw.strip():
            continue
        current_buf.append(w)
        full_text = "".join(x["word"] for x in current_buf)
        sentences = splitter.segment(full_text)

        if sentences:
            to_process = sentences[:-1] if len(sentences) > 1 else []
            if i == len(all_words) - 1:
                to_process = sentences
            if to_process:
                total_chars = 0
                for s in to_process:
                    sent = s.strip()
                    if not sent:
                        continue
                    tmp, start_t, end_t, found = [], -1, -1, False
                    for obj in current_buf:
                        tmp.append(obj["word"])
                        if start_t == -1:
                            start_t = obj["start"]
                        if "".join(tmp).strip() == sent:
                            end_t = obj["end"]
                            found = True
                            total_chars += len("".join(tmp))
                            break
                    if found:
                        lines_out.append(f"[{start_t:.2f} - {end_t:.2f}] {sent}")
                # 버퍼 정리
                new_buf, consumed = [], 0
                for obj in current_buf:
                    if consumed < total_chars:
                        consumed += len(obj["word"])
                    else:
                        new_buf.append(obj)
                current_buf = new_buf

    txt_path = sanitize_filename(mp3_path.replace(".mp3", "_timed_sentences_final.txt"))
    txt_path = os.path.join(os.path.dirname(mp3_path), txt_path)
    with open(txt_path, "w", encoding="utf-8") as f:
        for ln in lines_out:
            f.write(ln + "\n")
    return txt_path


# ---------- 3) 문장 단위 MP3 ----------
def parse_time_line(line: str) -> Tuple[Optional[float], Optional[float], Optional[str]]:
    m = re.match(r'^\[(\d+\.\d{2})\s*-\s*(\d+\.\d{2})\]\s*(.*)$', line.strip())
    if not m:
        return None, None, None
    return float(m.group(1)), float(m.group(2)), m.group(3)

def cut_sentence_mp3s(src_mp3: str, timed_txt: str) -> Tuple[str, List[str]]:
    audio = AudioSegment.from_mp3(src_mp3)
    base = os.path.splitext(os.path.basename(src_mp3))[0]
    out_folder = os.path.join(os.path.dirname(src_mp3), sanitize_filename(f"{base}_sentences"))
    ensure_dir(out_folder)

    saved, idx = [], 0
    with open(timed_txt, "r", encoding="utf-8") as f:
        for line in f:
            start_s, end_s, sent = parse_time_line(line)
            if start_s is None:
                continue
            start_ms = max(0, int(round(start_s * 1000)) - 100)
            end_ms = min(len(audio), int(round(end_s * 1000)) + 100)
            if end_ms <= start_ms:
                continue
            clip = audio[start_ms:end_ms]
            idx += 1
            out_name = sanitize_filename(f"{base}_{idx:04d}.mp3")
            out_path = os.path.join(out_folder, out_name)
            clip.export(out_path, format="mp3")
            saved.append(out_path)
    return out_folder, saved


# ---------- 4) TSV 행 생성 ----------
def build_rows_for_tsv(timed_txt: str, sentence_files: List[str]) -> List[List[str]]:
    lines = []
    with open(timed_txt, "r", encoding="utf-8") as f:
        for ln in f:
            ln = ln.strip()
            if ln:
                lines.append(ln)
    sentence_files = sorted(sentence_files)
    rows: List[List[str]] = []
    for i, line in enumerate(lines):
        m = re.match(r'^\[(\d+\.\d{2})\s*-\s*(\d+\.\d{2})\]\s*(.*)$', line)
        eng = m.group(3) if m else line
        snd = sentence_files[i] if i < len(sentence_files) else ""
        snd_tag = f" [sound:{sanitize_filename(os.path.basename(snd))}]" if snd else ""
        rows.append(["", eng + snd_tag])
    return rows


# ---------- 메인 파이프라인 ----------
def run_pipeline(url: str, timeranges: List[str], outdir: str, whisper_model="base", prefix: Optional[str]=None):
    ensure_dir(outdir)
    mp3_path, base_no_ext = download_youtube_to_mp3(url, outdir, prefix=prefix, single_only=True)
    all_rows: List[List[str]] = []
    for expr in timeranges:
        start_ms, end_ms = parse_range(expr)
        clip_mp3 = cut_clip(mp3_path, start_ms, end_ms, outdir, base_no_ext)
        timed_txt = transcribe_to_timed_sentences(clip_mp3, model_name=whisper_model)
        sent_folder, sent_files = cut_sentence_mp3s(clip_mp3, timed_txt)
        rows = build_rows_for_tsv(timed_txt, sent_files)
        all_rows.extend(rows)

    merged_tsv_path = os.path.join(outdir, sanitize_filename(f"{base_no_ext}_final.tsv"))
    with open(merged_tsv_path, "w", encoding="utf-8", newline="") as out:
        w = csv.writer(out, delimiter="\t")
        w.writerows(all_rows)
    logging.info(f"✅ 최종 TSV 저장 (정규화된 이름): {merged_tsv_path}")
    return merged_tsv_path


def main():
    parser = argparse.ArgumentParser(description="유튜브 여러 구간 → 전사 → 문장MP3 → 최종 TSV 하나 (파일명 정규화)")
    parser.add_argument("--url", required=True, help="유튜브 링크")
    parser.add_argument("--timerange", dest="timeranges", required=True, nargs="+",
                        help="구간 하나 이상. 예: [00:00]-[00:16] [01:00]-[01:20]")
    parser.add_argument("--outdir", required=True, help=r"출력 폴더")
    parser.add_argument("--whisper_model", default="base", help="tiny/base/small/medium/large")
    parser.add_argument("--prefix", default=None, help="파일명 앞에 붙일 접두사")
    args = parser.parse_args()
    run_pipeline(args.url, args.timeranges, args.outdir, whisper_model=args.whisper_model, prefix=args.prefix)


if __name__ == "__main__":
    main()
