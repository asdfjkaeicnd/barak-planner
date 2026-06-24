import math
from datetime import date, datetime

import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="벼락치기 생존 플래너",
    page_icon="📚",
    layout="wide",
)

# -----------------------------
# 기본 데이터 및 계산 함수
# -----------------------------

CONFIDENCE_SCORE = {
    "낮음": 5,
    "보통": 3,
    "높음": 1,
}

DEFAULT_SUBJECTS = [
    {
        "과목": "언어와매체",
        "시험일": date(2026, 7, 1),
        "남은진도": "음운과 표준발음, 한글 맞춤법, 외래어 표기법",
        "필요시간": 2.0,
        "중요도": 4,
        "난이도": 3,
        "자신감": "보통",
        "진행률": 40,
    },
    {
        "과목": "대수",
        "시험일": date(2026, 7, 2),
        "남은진도": "수열의 합",
        "필요시간": 2.0,
        "중요도": 4,
        "난이도": 2,
        "자신감": "높음",
        "진행률": 65,
    },
    {
        "과목": "화학1",
        "시험일": date(2026, 7, 3),
        "남은진도": "중화반응",
        "필요시간": 2.0,
        "중요도": 5,
        "난이도": 5,
        "자신감": "낮음",
        "진행률": 25,
    },
]


def urgency_score(days_left: int) -> int:
    """시험일까지 남은 날짜를 1~5점으로 변환한다."""
    if days_left <= 0:
        return 5
    if days_left <= 1:
        return 5
    if days_left <= 3:
        return 4
    if days_left <= 5:
        return 3
    if days_left <= 7:
        return 2
    return 1


def classify_task(priority: float, days_left: int) -> str:
    """우선순위 점수와 긴급도를 기준으로 공부 항목을 분류한다."""
    if days_left <= 1 or priority >= 16:
        return "오늘 반드시 해야 할 것"
    if priority >= 12:
        return "가능하면 해야 할 것"
    return "시간이 부족하면 최소한만 할 것"


def calculate_priority(subject: dict, today: date) -> dict:
    days_left = (subject["시험일"] - today).days
    urgency = urgency_score(days_left)
    confidence = CONFIDENCE_SCORE[subject["자신감"]]
    remaining_progress = (100 - subject["진행률"]) / 20

    # 계산 기준:
    # 시험이 가까울수록, 중요도가 높을수록, 난이도가 높을수록,
    # 자신감이 낮을수록, 남은 진도가 많을수록 우선순위를 높인다.
    priority = (
        urgency * 2.0
        + subject["중요도"] * 1.5
        + subject["난이도"] * 1.2
        + confidence * 1.4
        + remaining_progress
    )

    result = subject.copy()
    result["남은날짜"] = days_left
    result["긴급도점수"] = urgency
    result["자신감점수"] = confidence
    result["우선순위점수"] = round(priority, 2)
    result["분류"] = classify_task(priority, days_left)
    return result


def distribute_time(subjects: list[dict], available_hours: float) -> list[dict]:
    """우선순위 점수 비율에 따라 오늘 공부 시간을 배분한다."""
    if not subjects or available_hours <= 0:
        return subjects

    total_score = sum(item["우선순위점수"] for item in subjects)
    total_minutes = int(available_hours * 60)

    for item in subjects:
        raw_minutes = total_minutes * item["우선순위점수"] / total_score
        rounded_minutes = int(round(raw_minutes / 10) * 10)
        max_needed = int(item["필요시간"] * 60)
        item["추천공부시간"] = max(20, min(rounded_minutes, max_needed))

    # 반올림 때문에 전체 시간이 초과될 수 있으므로 뒤에서부터 조정한다.
    while sum(item["추천공부시간"] for item in subjects) > total_minutes:
        adjustable = [item for item in subjects if item["추천공부시간"] > 20]
        if not adjustable:
            break
        adjustable[-1]["추천공부시간"] -= 10

    return subjects


def format_days_left(days_left: int) -> str:
    if days_left < 0:
        return f"시험일 지남({abs(days_left)}일 전)"
    if days_left == 0:
        return "D-DAY"
    return f"D-{days_left}"


def make_action_plan(item: dict) -> str:
    minutes = item["추천공부시간"]
    subject = item["과목"]
    topic = item["남은진도"]

    if item["분류"] == "오늘 반드시 해야 할 것":
        return f"{subject}: {minutes}분 동안 {topic}의 핵심 개념 정리 → 대표 문제 풀이 → 틀린 부분 표시"
    if item["분류"] == "가능하면 해야 할 것":
        return f"{subject}: {minutes}분 동안 {topic} 중 헷갈리는 부분 위주로 복습"
    return f"{subject}: {minutes}분 동안 {topic}의 최소 암기/공식만 확인"


# -----------------------------
# 세션 상태 초기화
# -----------------------------

if "subjects" not in st.session_state:
    st.session_state.subjects = DEFAULT_SUBJECTS.copy()

if "completed" not in st.session_state:
    st.session_state.completed = set()

# -----------------------------
# 화면 구성
# -----------------------------

st.title("📚 벼락치기 생존 플래너")
st.caption("시험이 얼마 남지 않았을 때, 남은 시간 안에서 무엇을 먼저 공부해야 하는지 추천해 주는 파이썬 기반 공부 플래너입니다.")

with st.expander("이 프로그램의 기준 보기", expanded=False):
    st.write(
        """
        이 플래너는 과목별 시험일까지 남은 날짜, 중요도, 난이도, 자신감, 진행률을 점수화합니다.  
        시험이 가까울수록, 중요도가 높을수록, 난이도가 높을수록, 자신감이 낮을수록, 남은 진도가 많을수록 우선순위가 높아집니다.
        """
    )
    st.code(
        "우선순위 점수 = 긴급도×2.0 + 중요도×1.5 + 난이도×1.2 + 자신감부족×1.4 + 남은진도점수",
        language="text",
    )

left, right = st.columns([1, 1])

with left:
    st.subheader("1. 오늘 공부 조건")
    today = st.date_input("오늘 날짜", value=date.today())
    available_hours = st.number_input("오늘 공부 가능 시간(시간)", min_value=0.5, max_value=15.0, value=5.0, step=0.5)

with right:
    st.subheader("2. 과목 추가")
    with st.form("add_subject_form", clear_on_submit=False):
        name = st.text_input("과목명", value="")
        exam_date = st.date_input("시험 날짜", value=date(2026, 7, 4))
        topics = st.text_area("남은 진도", value="")
        needed_hours = st.number_input("총 필요 공부 시간(시간)", min_value=0.5, max_value=20.0, value=2.0, step=0.5)
        importance = st.slider("중요도", 1, 5, 4)
        difficulty = st.slider("난이도", 1, 5, 3)
        confidence = st.selectbox("자신감", ["낮음", "보통", "높음"], index=1)
        progress = st.slider("현재 진행률(%)", 0, 100, 30, step=5)
        submitted = st.form_submit_button("과목 추가")

    if submitted:
        if not name.strip() or not topics.strip():
            st.warning("과목명과 남은 진도를 모두 입력해야 합니다.")
        else:
            st.session_state.subjects.append(
                {
                    "과목": name.strip(),
                    "시험일": exam_date,
                    "남은진도": topics.strip(),
                    "필요시간": needed_hours,
                    "중요도": importance,
                    "난이도": difficulty,
                    "자신감": confidence,
                    "진행률": progress,
                }
            )
            st.success(f"'{name}' 과목이 추가되었습니다.")

st.divider()

st.subheader("3. 입력된 과목")
if not st.session_state.subjects:
    st.info("아직 입력된 과목이 없습니다.")
else:
    raw_df = pd.DataFrame(st.session_state.subjects)
    raw_df["시험일"] = raw_df["시험일"].astype(str)
    st.dataframe(raw_df, use_container_width=True, hide_index=True)

    col_a, col_b = st.columns([1, 1])
    with col_a:
        if st.button("마지막 과목 삭제"):
            st.session_state.subjects.pop()
            st.rerun()
    with col_b:
        if st.button("전체 초기화"):
            st.session_state.subjects = []
            st.session_state.completed = set()
            st.rerun()

st.divider()

st.subheader("4. 오늘의 생존 계획")

if st.button("계획 생성", type="primary"):
    if not st.session_state.subjects:
        st.warning("계획을 만들 과목이 없습니다.")
    else:
        calculated = [calculate_priority(item, today) for item in st.session_state.subjects]
        calculated.sort(key=lambda x: x["우선순위점수"], reverse=True)
        planned = distribute_time(calculated, available_hours)
        st.session_state.planned = planned

if "planned" in st.session_state and st.session_state.planned:
    planned = st.session_state.planned

    result_df = pd.DataFrame(
        [
            {
                "순위": idx + 1,
                "과목": item["과목"],
                "시험일": str(item["시험일"]),
                "남은 날짜": format_days_left(item["남은날짜"]),
                "우선순위 점수": item["우선순위점수"],
                "분류": item["분류"],
                "추천 시간": f"{item['추천공부시간']}분",
                "남은 진도": item["남은진도"],
            }
            for idx, item in enumerate(planned)
        ]
    )
    st.dataframe(result_df, use_container_width=True, hide_index=True)

    st.markdown("### 추천 공부 순서")
    for idx, item in enumerate(planned):
        key = f"{item['과목']}_{item['남은진도']}_{idx}"
        checked = st.checkbox(
            f"{idx + 1}. {make_action_plan(item)}",
            key=key,
        )
        if checked:
            st.session_state.completed.add(key)
        elif key in st.session_state.completed:
            st.session_state.completed.remove(key)

    unfinished = []
    for idx, item in enumerate(planned):
        key = f"{item['과목']}_{item['남은진도']}_{idx}"
        if key not in st.session_state.completed:
            unfinished.append(item)

    st.markdown("### 다음 계획에 반영할 항목")
    if unfinished:
        for item in unfinished:
            st.write(f"- {item['과목']}: {item['남은진도']}")
    else:
        st.success("오늘 계획을 모두 완료했습니다.")

st.divider()
st.caption("구현 과제용 예시 프로그램 · Python + Streamlit")
