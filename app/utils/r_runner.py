from pathlib import Path
from threading import Lock

import rpy2.robjects as ro
from rpy2.robjects import default_converter


# ========================================================================================================================

# 1. 경로 설정 및 기본 함수
## 프로젝트 경로 설정
BASE_DIR = Path(__file__).resolve().parents[2]
R_PIPELINE_PATH = BASE_DIR / "R" / "pipeline.R"


## rpy2를 위한 안전설정
R_LOCK = Lock()
_PIPELINE_LOADED = False


## VECTOR -> LIST
def r_vector_to_list(r_vector) -> list:
    if r_vector is None:
        return []

    if type(r_vector).__name__ == "NULLType":
        return []

    return list(r_vector)


# ========================================================================================================================

# version1: upload data
## R pipeline.R 파일 로드
def load_r_pipeline() -> None:
    """
    R/pipeline.R 파일을 R 환경에 source 한다.
    여러 번 호출되어도 한 번만 로드되도록 처리한다.
    """
    global _PIPELINE_LOADED

    if _PIPELINE_LOADED:
        return
    

    if not R_PIPELINE_PATH.exists():
        raise FileNotFoundError(f"pipeline.R을 찾을 수 없습니다: {R_PIPELINE_PATH}")

    r_path = R_PIPELINE_PATH.as_posix()

    with R_LOCK:
        if _PIPELINE_LOADED:
            return

        with default_converter.context():
            ro.r["source"](r_path)

        _PIPELINE_LOADED = True


## R의 inspect_positions() 호출 후 Python dict로 변환
def inspect_uploaded_file(path: str | Path) -> dict:
    """
    업로드된 BIN/RDA/RData 파일을 R 함수 inspect_positions()로 검사한다.

    R pipeline:
    - inspect_positions(path)
      - 내부에서 load_bin_data(path) 호출
      - 파일 정보, POSITION 정보, record type 정보 반환

    Python return:
    - Streamlit에서 바로 쓰기 좋은 dict
    """
    load_r_pipeline()

    file_path = Path(path).resolve()

    if not file_path.exists():
        raise FileNotFoundError(f"업로드 파일을 찾을 수 없습니다: {file_path}")

    r_file_path = file_path.as_posix()

    with R_LOCK:
        with default_converter.context():
            result = ro.r["inspect_positions"](r_file_path)

            file_name = str(result.rx2("file")[0])
            file_path_result = str(result.rx2("file_path")[0])
            file_type = str(result.rx2("file_type")[0])
            object_name = str(result.rx2("object_name")[0])

            n_metadata_rows = int(result.rx2("n_metadata_rows")[0])
            metadata_columns = [
                str(x) for x in r_vector_to_list(result.rx2("metadata_columns"))
            ]

            n_positions = int(result.rx2("n_positions")[0])
            positions = [
                int(x) for x in r_vector_to_list(result.rx2("positions"))
            ]

            record_types = [
                str(x) for x in r_vector_to_list(result.rx2("record_types"))
            ]

    return {
        "file": file_name,
        "file_path": file_path_result,
        "file_type": file_type,
        "object_name": object_name,
        "n_metadata_rows": n_metadata_rows,
        "metadata_columns": metadata_columns,
        "n_positions": n_positions,
        "positions": positions,
        "record_types": record_types,
    }

def inspect_rlum_records(path: str | Path, position: int) -> dict:
    """
    선택한 POSITION의 RLum record 목록을 R 함수 inspect_rlum_records_by_position()로 조회한다.

    R pipeline:
    - inspect_rlum_records_by_position(path, pos)
      - 내부에서 load_bin_data(path) 호출
      - POSITION에 해당하는 metadata row와 RLum record 정보를 반환

    Python return:
    - Streamlit에서 record table/selectbox에 바로 쓰기 좋은 dict
    """
    load_r_pipeline()

    file_path = Path(path).resolve()

    if not file_path.exists():
        raise FileNotFoundError(f"업로드 파일을 찾을 수 없습니다: {file_path}")

    r_file_path = file_path.as_posix()
    position = int(position)

    with R_LOCK:
        with default_converter.context():
            result = ro.r["inspect_rlum_records_by_position"](
                r_file_path,
                position,
            )

            r_position = int(result.rx2("position")[0])
            n_records = int(result.rx2("n_records")[0])

            record_index = [
                int(x) for x in r_vector_to_list(result.rx2("record_index"))
            ]

            metadata_index = [
                int(x) for x in r_vector_to_list(result.rx2("metadata_index"))
            ]

            record_type = [
                str(x) for x in r_vector_to_list(result.rx2("record_type"))
            ]

            dtype = [
                str(x) for x in r_vector_to_list(result.rx2("dtype"))
            ]

            comment = [
                str(x) for x in r_vector_to_list(result.rx2("comment"))
            ]

            run = [
                int(x) if x is not None else None
                for x in r_vector_to_list(result.rx2("run"))
            ]

            set_no = [
                int(x) if x is not None else None
                for x in r_vector_to_list(result.rx2("set"))
            ]

            irr_time = [
                float(x) if x is not None else None
                for x in r_vector_to_list(result.rx2("irr_time"))
            ]

            npoints = [
                int(x) if x is not None else None
                for x in r_vector_to_list(result.rx2("npoints"))
            ]

            low = [
                float(x) if x is not None else None
                for x in r_vector_to_list(result.rx2("low"))
            ]

            high = [
                float(x) if x is not None else None
                for x in r_vector_to_list(result.rx2("high"))
            ]

            an_temp = [
                float(x) if x is not None else None
                for x in r_vector_to_list(result.rx2("an_temp"))
            ]

            an_time = [
                float(x) if x is not None else None
                for x in r_vector_to_list(result.rx2("an_time"))
            ]

            light_source = [
                str(x) for x in r_vector_to_list(result.rx2("light_source"))
            ]

            record_label = [
                str(x) for x in r_vector_to_list(result.rx2("record_label"))
            ]

    return {
        "position": r_position,
        "n_records": n_records,
        "record_index": record_index,
        "metadata_index": metadata_index,
        "record_type": record_type,
        "dtype": dtype,
        "comment": comment,
        "run": run,
        "set": set_no,
        "irr_time": irr_time,
        "npoints": npoints,
        "low": low,
        "high": high,
        "an_temp": an_temp,
        "an_time": an_time,
        "light_source": light_source,
        "record_label": record_label,
    }

def generate_rlum_record_plot(
    path: str | Path,
    output_dir: str | Path,
    position: int,
    record_index: int,
) -> dict:
    """
    선택한 POSITION의 특정 record 하나를 plot_RLum으로 PNG 저장한다.

    R pipeline:
    - save_rlum_record_plot(path, pos, record_index, output_dir)
    """
    load_r_pipeline()

    file_path = Path(path).resolve()
    output_dir = Path(output_dir).resolve()

    if not file_path.exists():
        raise FileNotFoundError(f"업로드 파일을 찾을 수 없습니다: {file_path}")

    output_dir.mkdir(parents=True, exist_ok=True)

    with R_LOCK:
        with default_converter.context():
            result = ro.r["save_rlum_record_plot"](
                file_path.as_posix(),
                int(position),
                int(record_index),
                output_dir.as_posix(),
            )

            position_value = int(result.rx2("position")[0])
            record_index_value = int(result.rx2("record_index")[0])
            plot_file = str(result.rx2("plot_file")[0])

    return {
        "position": position_value,
        "record_index": record_index_value,
        "plot_file": plot_file,
    }