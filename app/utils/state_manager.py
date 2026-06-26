# app/utils/state_manager.py

from __future__ import annotations

import streamlit as st


# ============================================================
# 0. session_state key
# ============================================================

UPLOADED_SAMPLE_KEY = "uploaded_sample"
UPLOADED_FILE_NAME_KEY = "uploaded_file_name"
POSITION_RESULT_KEY = "position_result"


# ============================================================
# 1. Session state 초기화
# ============================================================

def get_default_session_state() -> dict:
    """
    Upload 단계에서 사용하는 session_state 기본값을 반환한다.
    """
    return {
        UPLOADED_SAMPLE_KEY: None,
        UPLOADED_FILE_NAME_KEY: None,
        POSITION_RESULT_KEY: None,
    }


def init_session_state() -> None:
    """
    Streamlit 앱에서 사용하는 session_state 기본값을 초기화한다.

    이미 값이 있는 key는 덮어쓰지 않는다.
    따라서 rerun 되어도 기존 업로드 상태가 유지된다.
    """
    for key, default_value in get_default_session_state().items():
        st.session_state.setdefault(key, default_value)


# ============================================================
# 2. Sample 상태
# ============================================================

def set_current_sample(sample: dict, uploaded_file_name: str) -> None:
    """
    현재 업로드된 sample 정보를 저장한다.
    """
    st.session_state[UPLOADED_SAMPLE_KEY] = sample
    st.session_state[UPLOADED_FILE_NAME_KEY] = uploaded_file_name


def get_current_sample() -> dict | None:
    """
    현재 업로드된 sample 정보를 반환한다.
    """
    return st.session_state.get(UPLOADED_SAMPLE_KEY)


def has_current_sample() -> bool:
    """
    현재 업로드된 sample이 있는지 확인한다.
    """
    return get_current_sample() is not None


def get_uploaded_file_name() -> str | None:
    """
    현재 업로드된 파일명을 반환한다.
    """
    return st.session_state.get(UPLOADED_FILE_NAME_KEY)


def is_new_uploaded_file(uploaded_file_name: str) -> bool:
    """
    현재 업로드된 파일이 기존 파일과 다른지 확인한다.

    지금 Version1에서는 파일명 기준으로만 판단한다.
    """
    return (
        st.session_state.get(UPLOADED_SAMPLE_KEY) is None
        or st.session_state.get(UPLOADED_FILE_NAME_KEY) != uploaded_file_name
    )


# ============================================================
# 3. POSITION 결과 상태
# ============================================================

def set_position_result(result: dict) -> None:
    """
    POSITION 확인 결과를 저장한다.
    """
    st.session_state[POSITION_RESULT_KEY] = result


def get_position_result() -> dict | None:
    """
    POSITION 확인 결과를 반환한다.
    """
    return st.session_state.get(POSITION_RESULT_KEY)


def has_position_result() -> bool:
    """
    POSITION 확인 결과가 있는지 확인한다.
    """
    return get_position_result() is not None


# ============================================================
# 4. Reset 함수
# ============================================================

def reset_after_new_upload() -> None:
    """
    새 파일이 업로드되었을 때 이전 파일 기준 검사 결과를 초기화한다.

    uploaded_sample / uploaded_file_name은 여기서 비우지 않는다.
    새 파일 저장 후 set_current_sample()로 갱신한다.
    """
    st.session_state[POSITION_RESULT_KEY] = None


def reset_upload_state() -> None:
    """
    Upload 단계 전체를 초기화한다.

    업로드된 sample 정보와 POSITION 확인 결과를 모두 비운다.
    """
    st.session_state[UPLOADED_SAMPLE_KEY] = None
    st.session_state[UPLOADED_FILE_NAME_KEY] = None
    st.session_state[POSITION_RESULT_KEY] = None


def reset_all_state() -> None:
    """
    현재 앱에서 관리하는 session_state 전체를 초기화한다.

    지금 Version1에서는 reset_upload_state()와 거의 같지만,
    main.py의 전체 초기화 버튼에서 사용하기 좋다.
    """
    for key in list(st.session_state.keys()):
        del st.session_state[key]

    init_session_state()