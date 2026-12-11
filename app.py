# -*- coding: utf-8 -*-
"""
오늘의 코디 - Streamlit 화면

src/rag.py 의 answer_question(question, lat=37.57, lon=126.98) -> dict 를 호출합니다.
아직 import 할 수 없거나 호출 중 예외가 나면, 같은 형식의 가짜(mock) 함수로 자동 전환되어
화면은 항상 정상적으로 동작합니다.
"""

import inspect
import json
import os
import random
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from typing import Optional

import streamlit as st

# ----------------------------------------------------------------------
# 쇼핑몰 검색 링크 / TPO -> 아이템별 검색어 매핑 (화면 로직과 분리해서 맨 위에 모아둠)
# ----------------------------------------------------------------------
SHOP_URLS = {
    "무신사": "https://www.musinsa.com/search/goods?keyword={q}",
    "하이버": "https://www.hiver.co.kr/search?q={q}",
    "에이블리": "https://mobile.a-bly.com/search/search-result?query={q}&search_type=DIRECT",
}

SHOP_KEYWORDS = {
    "interview": ["정장 재킷", "셔츠", "슬랙스", "구두"],
    "office": ["셔츠", "슬랙스", "가디건", "로퍼"],
    "wedding": ["하객룩 원피스", "블라우스", "정장 재킷", "구두"],
    "date": ["니트", "청바지", "스니커즈"],
    "travel": ["가디건", "청바지", "운동화", "백팩"],
}

# 성별 접두어를 붙이지 않는 검색어(이미 성별이 명확한 아이템)
_NO_GENDER_PREFIX_ITEMS = {"하객룩 원피스"}

GENDER_OPTIONS = {"여성": "f", "남성": "m"}

CITY_COORDS = {
    "서울": (37.57, 126.98),
    "부산": (35.18, 129.08),
    "대구": (35.87, 128.60),
    "인천": (37.46, 126.70),
    "광주": (35.16, 126.85),
    "대전": (36.35, 127.38),
    "제주": (33.50, 126.53),
}

# history 로 전달할 최근 메시지 개수 (현재 질문 제외)
MAX_HISTORY_MESSAGES = 12

# size_missing 안내 문구용: 1팀이 돌려줄 수 있는 신체 정보 키 -> 한글 라벨.
# 모르는 키가 와도(1팀이 새 키를 추가해도) 그 값 그대로 보여주므로 앱이 깨지지 않습니다.
_SIZE_MISSING_LABELS = {
    "gender": "성별", "height": "키", "weight": "몸무게",
    "chest": "가슴둘레", "waist": "허리둘레", "hip": "엉덩이둘레",
}


def _mask_secrets(text: Optional[str]) -> str:
    """오류 메시지에 sk-... 같은 API 키 형태 문자열이 섞여 있으면 마스킹합니다."""
    if not text:
        return ""
    return re.sub(r"sk-[A-Za-z0-9_-]{8,}", "sk-****(마스킹됨)", str(text))


# ----------------------------------------------------------------------
# src/ 아래 모듈(rag.py, config.py)은 내부에서 "import config" 처럼 src 폴더를
# 기준으로 절대 임포트를 하고 있어서, src 폴더 자체가 sys.path 에 있어야
# 정상적으로 불러올 수 있습니다. (src 파일은 건드리지 않습니다.)
# ----------------------------------------------------------------------
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
IMAGES_DIR = os.path.join(PROJECT_ROOT, "data", "images")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

try:
    from src.rag import answer_question as _real_answer_question

    _RAG_IMPORT_ERROR: Optional[str] = None
except Exception as _exc:  # 다른 팀 작업이 아직 끝나지 않았거나 의존 라이브러리가 없는 경우
    _real_answer_question = None
    _RAG_IMPORT_ERROR = f"{type(_exc).__name__}: {_exc}"

try:
    # answer_question_stream 은 나중에(1팀 작업) 추가될 수 있는 함수라서 따로 시도합니다.
    # 아직 없어도 에러 없이 None 으로 두고, 기존 answer_question 방식으로 동작합니다.
    from src.rag import answer_question_stream as _real_answer_question_stream
except Exception:
    _real_answer_question_stream = None

try:
    import config as _rag_config

    _VECTOR_DB_LABEL = getattr(_rag_config, "VECTOR_DB", "알 수 없음")
except Exception:
    _VECTOR_DB_LABEL = "알 수 없음"

try:
    from streamlit_js_eval import get_geolocation as _get_geolocation

    _GEO_AVAILABLE = True
except Exception:
    _get_geolocation = None
    _GEO_AVAILABLE = False

# ----------------------------------------------------------------------
# 코디 결과 카드 화면 조각(2팀 자체 신규 파일). 항상 성공해야 하지만, 만약을 위해
# 실패해도 앱이 죽지 않고 카드만 안내문구로 대체되게 try/except 로 감쌉니다.
# ----------------------------------------------------------------------
try:
    from src.ui_outfit import render_outfit_card as _render_outfit_card
    from src.ui_outfit import render_size_info as _render_size_info
except Exception as _ui_outfit_exc:
    _render_outfit_card = None
    _render_size_info = None
    _UI_OUTFIT_IMPORT_ERROR: Optional[str] = f"{type(_ui_outfit_exc).__name__}: {_ui_outfit_exc}"
else:
    _UI_OUTFIT_IMPORT_ERROR = None

# 색상 고정용 팔레트 이름 (1팀 colors.py). 아직 없거나 형식이 다르면 기본 팔레트로 대체합니다.
try:
    import colors as _colors_mod

    _PALETTE_RAW = (
        getattr(_colors_mod, "PALETTE_NAMES", None)
        or getattr(_colors_mod, "PALETTE", None)
        or getattr(_colors_mod, "COLORS", None)
        or getattr(_colors_mod, "COLOR_NAMES", None)
    )
    if isinstance(_PALETTE_RAW, dict):
        _PALETTE_RAW = list(_PALETTE_RAW.keys())
    PALETTE_NAMES = list(_PALETTE_RAW) if isinstance(_PALETTE_RAW, (list, tuple)) and _PALETTE_RAW else None
except Exception:
    PALETTE_NAMES = None

if not PALETTE_NAMES:
    PALETTE_NAMES = [
        "차콜", "네이비", "블랙", "화이트", "그레이", "베이지",
        "브라운", "카키", "아이보리", "레드", "블루", "그린",
    ]


# ----------------------------------------------------------------------
# mock 용 날씨 조회 (Open-Meteo, API 키 불필요). 실패해도 예외를 던지지 않습니다.
# ----------------------------------------------------------------------
def _mock_fetch_weather(lat: float, lon: float) -> Optional[dict]:
    try:
        url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat}&longitude={lon}&current=temperature_2m&timezone=Asia%2FSeoul"
        )
        with urllib.request.urlopen(url, timeout=3) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        temp = data["current"]["temperature_2m"]
        return {"temp": temp, "desc": "", "source": "Open-Meteo"}
    except Exception:
        return None


_MOCK_ANSWERS = {
    "교환·환불": "온라인 주문은 상품 수령 후 7일 이내에 마이페이지 > 주문내역에서 교환/환불 신청을 하실 수 있습니다. (mock 답변)",
    "세탁·보관": "울/니트 소재는 찬물 손세탁 또는 울코스로 세탁하고, 평평하게 펴서 건조하는 것을 권장합니다. (mock 답변)",
    "사이즈가이드": "선택하신 브랜드의 사이즈표를 기준으로, 평소 입는 사이즈보다 한 치수 크게 선택하는 것을 추천드립니다. (mock 답변)",
    "체형별코디": "어깨가 넓은 체형에는 브이넥이나 세로 라인이 강조된 상의가 전체적인 비율을 잡아주는 데 도움이 됩니다. (mock 답변)",
}

# "코디 결과 카드"(이미지+아이템+세탁/구매/정책) mock 데모용 outfit 데이터.
# 1팀이 answer_question 의 반환값에 실제 outfit 을 넣어주기 전까지,
# 상황별코디/체형별코디 응답에서 이 값으로 카드 전체를 미리 만들고 확인할 수 있게 합니다.
# 1팀이 실제 outfit 을 반환하기 시작하면 _fill_missing_outfit() 이 자동으로 더 이상 쓰지 않습니다.
_MOCK_OUTFIT_ITEMS = {
    "interview": [
        {"part": "outer", "name": "코트", "color": "차콜", "reason": "단정하고 중후한 인상을 줍니다.",
         "care": ["드라이클리닝을 권장합니다."], "shop_keyword": "차콜 코트"},
        {"part": "top", "name": "셔츠", "color": "화이트", "reason": "깔끔한 이미지를 더해줍니다.",
         "care": [], "shop_keyword": "화이트 셔츠"},
        {"part": "bottom", "name": "슬랙스", "color": "차콜", "reason": "코트와 통일감 있게 포멀한 분위기를 만듭니다.",
         "care": [], "shop_keyword": "차콜 슬랙스"},
        {"part": "shoes", "name": "구두", "color": "블랙", "reason": "면접 복장의 격식을 완성합니다.",
         "care": ["가죽 전용 크림으로 관리해 주세요."], "shop_keyword": "블랙 구두"},
    ],
    "office": [
        {"part": "top", "name": "셔츠", "color": "화이트", "reason": "사무실에서 단정하게 보입니다.",
         "care": [], "shop_keyword": "화이트 셔츠"},
        {"part": "outer", "name": "가디건", "color": "베이지", "reason": "포근하면서도 깔끔한 느낌을 줍니다.",
         "care": ["손세탁 또는 울코스를 권장합니다."], "shop_keyword": "베이지 가디건"},
        {"part": "bottom", "name": "슬랙스", "color": "네이비", "reason": "상의와 차분하게 어울립니다.",
         "care": [], "shop_keyword": "네이비 슬랙스"},
        {"part": "shoes", "name": "로퍼", "color": "브라운", "reason": "캐주얼하면서도 단정한 마무리를 해줍니다.",
         "care": [], "shop_keyword": "브라운 로퍼"},
    ],
    "wedding": [
        {"part": "dress", "name": "하객룩 원피스", "color": "아이보리", "reason": "하객룩으로 단정하고 화사한 느낌을 줍니다.",
         "care": ["드라이클리닝을 권장합니다."], "shop_keyword": "아이보리 원피스"},
        {"part": "outer", "name": "재킷", "color": "베이지", "reason": "격식 있는 자리에 어울리는 포인트가 됩니다.",
         "care": [], "shop_keyword": "베이지 재킷"},
        {"part": "shoes", "name": "구두", "color": "블랙", "reason": "하객룩을 깔끔하게 마무리합니다.",
         "care": [], "shop_keyword": "블랙 구두"},
    ],
    "date": [
        {"part": "top", "name": "니트", "color": "아이보리", "reason": "부드럽고 다정한 분위기를 줍니다.",
         "care": ["찬물 손세탁을 권장합니다."], "shop_keyword": "아이보리 니트"},
        {"part": "bottom", "name": "청바지", "color": "블루", "reason": "캐주얼하면서 편안한 느낌을 더합니다.",
         "care": [], "shop_keyword": "블루 청바지"},
        {"part": "shoes", "name": "스니커즈", "color": "화이트", "reason": "전체적으로 산뜻한 느낌을 완성합니다.",
         "care": [], "shop_keyword": "화이트 스니커즈"},
    ],
    "travel": [
        {"part": "outer", "name": "가디건", "color": "카키", "reason": "활동하기 편하면서 보온성도 챙겨줍니다.",
         "care": [], "shop_keyword": "카키 가디건"},
        {"part": "bottom", "name": "청바지", "color": "블루", "reason": "이동이 많은 여행에 편안합니다.",
         "care": [], "shop_keyword": "블루 청바지"},
        {"part": "shoes", "name": "운동화", "color": "화이트", "reason": "장시간 걷기에 편한 선택입니다.",
         "care": [], "shop_keyword": "화이트 운동화"},
    ],
    "default": [
        {"part": "top", "name": "니트", "color": "네이비", "reason": "체형을 보완하면서 무난하게 어울립니다.",
         "care": ["찬물 손세탁을 권장합니다."], "shop_keyword": "네이비 니트"},
        {"part": "bottom", "name": "청바지", "color": "블루", "reason": "활동성과 스타일을 함께 살려줍니다.",
         "care": [], "shop_keyword": "블루 청바지"},
        {"part": "shoes", "name": "스니커즈", "color": "화이트", "reason": "캐주얼한 코디를 깔끔하게 완성합니다.",
         "care": [], "shop_keyword": "화이트 스니커즈"},
    ],
}

_MOCK_OUTFIT_STYLE_BY_BASE = {
    "interview": "포멀", "office": "포멀", "wedding": "포멀", "date": "캐주얼", "travel": "캐주얼",
}


def _mock_outfit(tpo_id: Optional[str], category_list: list) -> Optional[dict]:
    """outfit 이 아직 없을 때(1팀 수정 전) 보여줄 가짜 outfit. 매칭되는 것이 없으면 None."""
    base = (tpo_id or "").split("-")[0] if tpo_id else None
    items = _MOCK_OUTFIT_ITEMS.get(base) if base else None
    if not items and "체형별코디" in category_list:
        base = "default"
        items = _MOCK_OUTFIT_ITEMS.get(base)
    if not items:
        return None
    style = _MOCK_OUTFIT_STYLE_BY_BASE.get(base, "캐주얼")
    return {
        "style": style,
        "reason": f"{style} 스타일로 상황에 맞는 코디를 추천드립니다. (mock)",
        "items": [dict(item) for item in items],
    }


_MOCK_KEYWORDS = {
    "교환·환불": ["환불", "교환", "반품"],
    "세탁·보관": ["세탁", "보관", "드라이클리닝"],
    "사이즈가이드": ["사이즈", "치수"],
    "체형별코디": ["체형", "어깨", "다리", "키가"],
    "상황별코디": ["결혼식", "하객", "면접", "출근", "등산", "데이트", "여행"],
}

# 상황별코디 질문에서 어떤 상황(TPO)인지 추정하기 위한 키워드 -> tpo_id 베이스값
_MOCK_SITUATION_TPO = [
    ("면접", "interview"),
    ("출근", "office"),
    ("결혼식", "wedding"),
    ("하객", "wedding"),
    ("데이트", "date"),
    ("여행", "travel"),
]
_MOCK_COLD_KEYWORDS = ["겨울", "추운", "추워", "눈"]
_MOCK_HOT_KEYWORDS = ["여름", "더운", "더워", "무더위"]


def _mock_classify(question: str) -> str:
    for category, keywords in _MOCK_KEYWORDS.items():
        if any(keyword in question for keyword in keywords):
            return category
    return "기타"


def _mock_tpo_id(question: str) -> Optional[str]:
    base = None
    for keyword, tpo in _MOCK_SITUATION_TPO:
        if keyword in question:
            base = tpo
            break
    if base is None:
        return None
    if any(keyword in question for keyword in _MOCK_COLD_KEYWORDS):
        return f"{base}-cold"
    if any(keyword in question for keyword in _MOCK_HOT_KEYWORDS):
        return f"{base}-hot"
    return base


def _mock_answer_question(question: str, lat: float = 37.57, lon: float = 126.98) -> dict:
    """rag.py 를 아직 쓸 수 없을 때(import 실패 시) 화면을 확인할 수 있는 가짜 응답."""
    category = _mock_classify(question)

    if category == "기타":
        return {
            "answer": "자료에 없습니다. 고객센터에 문의해 주세요. (mock 답변)",
            "sources": [],
            "category": "기타",
            "tpo_id": None,
            "weather": None,
        }

    if category == "상황별코디":
        tpo_id = _mock_tpo_id(question)
        items = SHOP_KEYWORDS.get(tpo_id) or SHOP_KEYWORDS.get((tpo_id or "").split("-")[0]) or []
        keyword_text = ", ".join(items) if items else "상황에 맞는"
        answer = f"{keyword_text} 스타일을 추천드립니다. (mock 답변)"
    else:
        tpo_id = None
        answer = _MOCK_ANSWERS[category]

    return {
        "answer": answer,
        "sources": [
            {
                "title": f"{category} 안내 (mock)",
                "source": "https://example.com/cs/guide",
                "category": category,
                "text": "",
            },
            {
                "title": f"{category} FAQ (mock)",
                "source": "https://example.com/cs/faq",
                "category": category,
            },
        ],
        "category": category,
        "tpo_id": tpo_id,
        "weather": _mock_fetch_weather(lat, lon),
    }


_USE_MOCK = _real_answer_question is None
_ANSWER_FUNC = _real_answer_question if not _USE_MOCK else _mock_answer_question
# answer_question_stream 은 mock 모드에서는 쓰지 않습니다 (mock 은 스트리밍 버전이 없음).
_STREAM_FUNC = _real_answer_question_stream if not _USE_MOCK else None


def _build_call_kwargs(
    func,
    lat: float,
    lon: float,
    history: Optional[list],
    style: Optional[str] = None,
    exclude: Optional[list] = None,
    locked_colors: Optional[dict] = None,
    body: Optional[dict] = None,
    allow_general: Optional[bool] = None,
    gender: Optional[str] = None,
) -> dict:
    """func 가 실제로 지원하는 인자(lat/lon/history/style/exclude/locked_colors/body/gender)만
    골라서 kwargs 로 돌려줍니다.

    inspect.signature 로 확인하므로, 해당 인자를 아직 지원하지 않는(1팀 수정 전) 함수를
    호출해도 TypeError 없이 그냥 그 인자를 빼고 호출하게 됩니다. 값이 None인 인자는
    (지원하더라도) 보내지 않습니다 - 예: body 를 비워두면 전달하지 않고, 성별을 선택하지
    않았으면(gender=None) 임의로 남성/여성을 골라 보내지 않습니다.
    """
    params = inspect.signature(func).parameters
    kwargs = {}
    if "lat" in params:
        kwargs["lat"] = lat
    if "lon" in params:
        kwargs["lon"] = lon
    if "history" in params:
        kwargs["history"] = history
    if "style" in params and style is not None:
        kwargs["style"] = style
    if "exclude" in params and exclude is not None:
        kwargs["exclude"] = exclude
    if "locked_colors" in params and locked_colors is not None:
        kwargs["locked_colors"] = locked_colors
    if "body" in params and body is not None:
        kwargs["body"] = body
    if "allow_general" in params and allow_general is not None:
        kwargs["allow_general"] = allow_general
    if "gender" in params and gender is not None:
        kwargs["gender"] = gender
    return kwargs


def _error_result(error: str) -> dict:
    return {
        "answer": "답변을 만드는 중 문제가 발생했습니다. 잠시 후 다시 시도해 주세요.",
        "sources": [],
        "category": None,
        "tpo_id": None,
        "weather": None,
        "error": error,
    }


def _fill_missing_outfit(result: dict) -> dict:
    """outfit/policy/size 키를 보장합니다. outfit 이 아직 없는데(1팀 수정 전)
    상황별코디/체형별코디 응답이면, 카드를 미리 만들고 확인할 수 있도록 mock outfit 으로 채웁니다.
    1팀이 실제 outfit 을 반환하기 시작하면(= result["outfit"]이 이미 있음) 그대로 둡니다."""
    result.setdefault("policy", None)
    result.setdefault("size", None)
    if result.get("outfit"):
        return result
    category_list = _category_list(result.get("category"))
    if not (("상황별코디" in category_list) or ("체형별코디" in category_list)):
        result.setdefault("outfit", None)
        return result
    result["outfit"] = _mock_outfit(result.get("tpo_id"), category_list)
    return result


def _track_outfit(result: dict) -> None:
    """이번 응답에 outfit 이 있었으면 "다른 코디 보기"의 exclude 누적용으로 기록합니다."""
    outfit = result.get("outfit")
    if outfit:
        st.session_state.setdefault("shown_outfits", []).append(outfit)


def _call_answer_question(
    question: str,
    lat: float,
    lon: float,
    history: Optional[list] = None,
    style: Optional[str] = None,
    exclude: Optional[list] = None,
    locked_colors: Optional[dict] = None,
    body: Optional[dict] = None,
    allow_general: Optional[bool] = None,
    gender: Optional[str] = None,
) -> dict:
    """
    _ANSWER_FUNC(실제 rag.py 또는 mock)를 안전하게 호출합니다.
    - 함수가 lat/lon/history/style/exclude/locked_colors/body/allow_general/gender 를
      받지 않는 버전이어도 동작하도록 시그니처를 확인합니다.
    - 어떤 예외가 나더라도 앱이 멈추지 않고 친절한 안내 메시지 + 오류 상세를 반환합니다.
    """
    try:
        kwargs = _build_call_kwargs(
            _ANSWER_FUNC, lat, lon, history, style=style, exclude=exclude,
            locked_colors=locked_colors, body=body, allow_general=allow_general,
            gender=gender,
        )
        result = _ANSWER_FUNC(question, **kwargs)
    except Exception as exc:
        return _error_result(f"{type(exc).__name__}: {exc}")

    if not isinstance(result, dict):
        return _error_result("answer_question() 이 dict 를 반환하지 않았습니다.")

    result.setdefault("answer", "")
    result.setdefault("sources", [])
    result.setdefault("category", None)
    result.setdefault("tpo_id", None)
    result.setdefault("weather", None)
    result = _fill_missing_outfit(result)
    return result


def _build_history(messages: list) -> list:
    """이번 질문 이전의 메시지들에서 role/content(assistant 는 answer 텍스트)만 뽑아,
    최근 MAX_HISTORY_MESSAGES 개까지만 history 로 돌려줍니다."""
    history = []
    for message in messages:
        role = message.get("role")
        if role == "assistant":
            content = message.get("answer", message.get("content", ""))
        else:
            content = message.get("content", "")
        history.append({"role": role, "content": content})
    return history[-MAX_HISTORY_MESSAGES:]


def _category_list(category) -> list:
    if isinstance(category, list):
        return category
    if category:
        return [category]
    return []


def _shopping_items_for(tpo_id: Optional[str]) -> Optional[list]:
    if not tpo_id:
        return None
    if tpo_id in SHOP_KEYWORDS:
        return SHOP_KEYWORDS[tpo_id]
    base = tpo_id.split("-")[0]
    return SHOP_KEYWORDS.get(base)


def _pick_image_path(tpo_id: Optional[str], gender_code: str) -> Optional[str]:
    """tpo_id/성별에 맞는 그림 후보({tpo_id}_{성별}.png, _1/_2/_3) 중 하나를 무작위로 고릅니다."""
    if not tpo_id:
        return None
    candidates = []
    base_path = os.path.join(IMAGES_DIR, f"{tpo_id}_{gender_code}.png")
    if os.path.isfile(base_path):
        candidates.append(base_path)
    for i in (1, 2, 3):
        numbered_path = os.path.join(IMAGES_DIR, f"{tpo_id}_{gender_code}_{i}.png")
        if os.path.isfile(numbered_path):
            candidates.append(numbered_path)
    if not candidates:
        return None
    return random.choice(candidates)


# ----------------------------------------------------------------------
# 화면 구성
# ----------------------------------------------------------------------
st.set_page_config(page_title="오늘의 코디", page_icon="👕")
st.markdown("""
<style>
@media (max-width: 640px) {
    div[data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 0.35rem; }
    div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] {
        min-width: 0 !important; width: 0 !important; flex: 1 1 0 !important;
    }
}
</style>
""", unsafe_allow_html=True)
st.title("👕 오늘의 코디")
st.caption("코디 추천부터 교환·환불, 세탁, 사이즈까지 물어보세요")

if _USE_MOCK:
    st.warning(f"현재 가짜(mock) 답변 모드입니다. (원인: {_mask_secrets(_RAG_IMPORT_ERROR)})")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "shown_outfits" not in st.session_state:
    st.session_state["shown_outfits"] = []

lat, lon = CITY_COORDS["서울"]
if _GEO_AVAILABLE:
    try:
        _loc = _get_geolocation()
        _coords = _loc.get("coords", {}) if isinstance(_loc, dict) else {}
        if _coords.get("latitude") is not None and _coords.get("longitude") is not None:
            lat, lon = _coords["latitude"], _coords["longitude"]
    except Exception:
        pass

with st.sidebar:
    st.title("오늘의 코디")
    st.subheader("내 옷장")
    wardrobe = list(st.session_state.setdefault("wardrobe", []))
    for row_start in range(0, len(wardrobe), 2):
        columns = st.columns(2, gap="small")
        for column, saved in zip(columns, wardrobe[row_start:row_start + 2]):
            with column:
                if saved.get("image_path") and os.path.isfile(saved["image_path"]):
                    st.image(saved["image_path"], width="stretch")
                if st.button("삭제", key=f"delete_{saved['id']}"):
                    st.session_state.wardrobe.remove(saved)
                    st.rerun()
    st.divider()
    st.subheader("체형 정보")
    # 사용자가 직접 고르기 전까지는 아무 것도 선택되지 않은 상태(None)로 둡니다.
    # (성별을 밝히지 않은 질문에 임의로 남성/여성을 추정해 rag.py 에 보내지 않기 위함.
    #  이미지 생성/쇼핑 검색어처럼 "표시용"으로만 쓰는 gender_label 은 기존과 동일하게
    #  선택 전에는 "여성"을 기본값으로 둬 기존 동작을 그대로 유지합니다.)
    gender_selected = st.radio("성별", list(GENDER_OPTIONS), index=None, horizontal=True)
    gender_label = gender_selected or "여성"
    gender_code = GENDER_OPTIONS[gender_label]
    selected_height = st.selectbox("키 (cm)", ["선택 안 함"] + list(range(140, 201)))
    selected_weight = st.selectbox("몸무게 (kg)", ["선택 안 함"] + list(range(30, 151)))
    chest_input = st.number_input("가슴둘레 (cm)", min_value=0, value=0, step=1)
    waist_input = st.number_input("허리둘레 (cm)", min_value=0, value=0, step=1)
    hip_input = st.number_input("엉덩이둘레 (cm)", min_value=0, value=0, step=1)
    st.caption("사이즈 추천은 성별과 가슴·허리·엉덩이 둘레를 기준으로 합니다.")
    body = {}
    if selected_height != "선택 안 함":
        body["height"] = selected_height
    if selected_weight != "선택 안 함":
        body["weight"] = selected_weight
    # 0(또는 미입력)은 "입력 안 함"으로 보고, 임의로 기본 치수를 채우지 않습니다.
    if chest_input:
        body["chest"] = chest_input
    if waist_input:
        body["waist"] = waist_input
    if hip_input:
        body["hip"] = hip_input
    body = body or None
    selected_style = st.pills("선호 스타일", ["캐주얼", "미니멀", "포멀", "스트릿"], key="preferred_style")
    st.divider()
    st.subheader("설정")
    allow_general = st.toggle("AI 일반 지식 허용", value=True, help="켜면 자료에 없는 코디·세탁 질문을 AI 일반 지식으로 답합니다. 교환·환불, 사이즈 수치는 항상 자료 기반입니다.")
    st.toggle("코디 사진 생성", value=True, key="allow_images")
    if st.button("대화 초기화", width="stretch"):
        st.session_state.messages = []
        st.session_state["shown_outfits"] = []
        st.rerun()


def _render_shopping_items(items: list, gender_label: str) -> None:
    st.markdown("**구매하러 가기**")
    for item in items:
        st.markdown(f"**{item}**")
        search_term = item if item in _NO_GENDER_PREFIX_ITEMS else f"{gender_label} {item}"
        for col, (shop, template) in zip(st.columns(len(SHOP_URLS)), SHOP_URLS.items()):
            with col:
                st.link_button(shop, template.format(q=urllib.parse.quote(search_term)), width="stretch")


def _render_error_expander(payload: dict) -> None:
    if payload.get("error"):
        with st.expander("오류 상세 (개발자용)"):
            st.code(_mask_secrets(payload["error"]))


def _render_assistant_extra(payload: dict, gender_code: str, gender_label: str, msg_idx: int) -> Optional[dict]:
    """답변 텍스트 아래의 나머지 영역(참고 자료/원본 문서/사이즈/코디 카드/기온 캡션/쇼핑/그림)을 그립니다.

    "자료에 없습니다"로 시작하는 거절 답변이면 아무것도 그리지 않습니다 (기존과 동일).
    outfit 카드에서 사용자가 재추천/스타일변경/다른코디 버튼을 눌렀으면 그 action dict 를
    반환합니다(없으면 None). app.py 쪽에서 이 action 을 보고 후속 질문을 다시 호출합니다.
    """
    answer_text = payload.get("answer") or ""
    question = payload.get("question") or ""
    category = payload.get("category") or []
    if question and ("사이즈" not in question or "교환·환불" in category):
        answer_text = answer_text.rstrip().removesuffix(
            "\n\n자료에 없습니다. 브랜드 사이즈표를 확인해 주세요."
        )
    if answer_text.startswith("자료에 없습니다"):
        return None

    category = payload.get("category")
    sources = payload.get("sources") or []
    weather = payload.get("weather")
    tpo_id = payload.get("tpo_id")
    outfit = payload.get("outfit")
    policy = payload.get("policy")
    size = payload.get("size")
    category_list = _category_list(category)
    is_weather_category = "날씨" in category_list

    if _render_size_info is not None and ("사이즈가이드" not in category_list or outfit):
        _render_size_info(size)

    # size_missing: 1팀이 아직 반환하지 않으면 None/빈 리스트이므로 자동으로 표시되지 않습니다.
    size_missing = payload.get("size_missing")
    if size_missing:
        missing_labels = [_SIZE_MISSING_LABELS.get(str(item), str(item)) for item in size_missing]
        st.caption(f"사이드바에서 {', '.join(missing_labels)} 정보를 입력하면 더 정확한 사이즈 추천을 받을 수 있어요.")

    # 날씨 전용 답변(category "날씨")은 답변 문장 안에 기온이 이미 들어있으므로
    # 아래 "오늘 기온 N도" 캡션은 중복 표시되지 않게 숨깁니다.
    if weather and weather.get("temp") is not None and not is_weather_category:
        st.caption(f"오늘 기온 {weather['temp']}도 (출처: {weather.get('source', 'Open-Meteo')})")

    # outfit 이 있으면(실제 또는 mock) 코디 결과 카드(사진+아이템+세탁/구매/정책 expander +
    # 색상고정/스타일변경/다른코디)를 그립니다. 그 외(outfit 없는 환불/날씨 등)에는 뜨지 않습니다.
    if outfit:
        if _render_outfit_card is not None:
            return _render_outfit_card(outfit, policy, gender_code, gender_label, msg_idx, SHOP_URLS, PALETTE_NAMES)
        st.info(f"코디 결과 카드를 표시할 수 없습니다. ({_mask_secrets(_UI_OUTFIT_IMPORT_ERROR)})")
        return None

    # outfit 이 없을 때(해당 카테고리가 아니거나 mock 매칭 실패) 상황별코디는 기존 방식(간단한
    # 쇼핑 표 + 정적 이미지)으로 보여줍니다.
    is_situation = "상황별코디" in category_list
    if not is_situation:
        return None

    items = _shopping_items_for(tpo_id)
    if items:
        _render_shopping_items(items, gender_label)

    image_path = payload.get("image_path")
    if image_path and os.path.isfile(image_path):
        st.image(image_path, width="stretch")
        st.caption("AI로 생성한 예시 이미지입니다")
    return None


def _render_assistant_payload(payload: dict, gender_code: str, gender_label: str, msg_idx: int) -> Optional[dict]:
    """답변 텍스트 + 나머지 영역을 한 번에 그립니다. (대화 기록을 다시 그릴 때,
    그리고 스트리밍을 지원하지 않을 때 사용합니다.) 코디 카드의 후속 action(있으면)을 그대로
    반환합니다."""
    answer_text = payload.get("answer") or ""
    if payload.get("general_knowledge"):
        st.warning("자료에 없어 AI 일반 지식으로 답변했습니다. 정확하지 않을 수 있습니다")
    st.markdown(answer_text)
    _render_error_expander(payload)
    return _render_assistant_extra(payload, gender_code, gender_label, msg_idx)


def _ask_followup(
    question: str,
    style: Optional[str] = None,
    exclude: Optional[list] = None,
    locked_colors: Optional[dict] = None,
) -> None:
    """코디 카드의 "색 고정 후 재추천"/스타일 버튼/"다른 코디 보기"에서 쓰는 후속 질문.

    기존 대화는 그대로 두고, 같은 질문을 style/exclude/locked_colors 를 바꿔 다시 물어본
    뒤 새 답변을 대화 끝에 추가하고 화면을 다시 그립니다 (st.rerun).
    """
    history = _build_history(st.session_state.messages)
    with st.spinner("코디를 찾는 중…"):
        result = _call_answer_question(
            question, lat, lon, history=history, style=style or selected_style, exclude=exclude,
            locked_colors=locked_colors, body=body, allow_general=allow_general, gender=gender_selected,
        )
    _track_outfit(result)
    result["image_path"] = None
    assistant_message = {"role": "assistant", "content": result.get("answer", "")}
    assistant_message.update(result)
    assistant_message["question"] = question
    st.session_state.messages.append(assistant_message)
    st.rerun()


def _dispatch_outfit_action(message: dict, action: dict) -> None:
    question = message.get("question") or message.get("content") or ""
    if not question:
        return
    if "style" in action:
        _ask_followup(question, style=action["style"])
    elif action.get("exclude_add"):
        _ask_followup(question, exclude=list(st.session_state.get("shown_outfits", [])))


if not st.session_state.messages:
    st.info("궁금한 코디나 의류 관리에 대해 물어보세요.")

# 기존 대화 기록 표시 (항상 한 번에 표시, 스트리밍 없음)
for msg_idx, message in enumerate(st.session_state.messages):
    with st.chat_message(message["role"]):
        if message["role"] == "assistant":
            saved_gender = message.get("display_gender", gender_label)
            action = _render_assistant_payload(message, GENDER_OPTIONS[saved_gender], saved_gender, msg_idx)
            if action:
                _dispatch_outfit_action(message, action)
        else:
            st.markdown(message["content"])

from src.quick_questions import care_dialog, outfit_dialog, returns_dialog, size_dialog

with st.bottom:
    with st.container():
        prompt = st.chat_input("예) 겨울 면접 뭐 입지? / 니트 세탁법 알려줘")
        with st.container(horizontal=True, horizontal_alignment="center"):
            if st.button("상황·체형별 코디"):
                outfit_dialog(gender_selected)
            if st.button("사이즈 추천"):
                from src.rag import BRAND_ALIASES
                size_dialog(gender_selected, body or {}, list(BRAND_ALIASES))
            if st.button("소재별 세탁·보관법"):
                care_dialog()
            if st.button("교환·환불 정책"):
                returns_dialog()

guided = st.session_state.pop("guided_request", None)
if guided:
    prompt, request_gender, request_body = guided
    if request_gender:
        gender_selected = gender_label = request_gender
        gender_code = GENDER_OPTIONS[gender_label]
    if request_body is not None:
        body = request_body

if prompt:
    # 이번 질문을 메시지 목록에 추가하기 "전"에 history 를 뽑아야 현재 질문이 섞이지 않습니다.
    history = _build_history(st.session_state.messages)
    # 유저 메시지 다음에 들어갈 이번 답변 메시지의 최종 인덱스 (원본 문서 위젯 key 용)
    new_msg_idx = len(st.session_state.messages) + 1

    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        if _STREAM_FUNC is not None:
            # answer_question_stream 이 있으면 글자가 이어서 나타나도록 표시합니다.
            try:
                stream_kwargs = _build_call_kwargs(_STREAM_FUNC, lat, lon, history, body=body, style=selected_style, allow_general=allow_general, gender=gender_selected)
                warning_placeholder = st.empty()
                with st.spinner("코디를 찾는 중…"):
                    token_iterator, get_result = _STREAM_FUNC(prompt, **stream_kwargs)
                    answer_text = st.write_stream(token_iterator)

                result = get_result()
                if isinstance(result, dict) and result.get("general_knowledge"):
                    warning_placeholder.warning("자료에 없어 AI 일반 지식으로 답변했습니다. 정확하지 않을 수 있습니다")
                if not isinstance(result, dict):
                    result = _error_result("get_result() 가 dict 를 반환하지 않았습니다.")
                result.setdefault("answer", answer_text or "")
                result.setdefault("sources", [])
                result.setdefault("category", None)
                result.setdefault("tpo_id", None)
                result.setdefault("weather", None)
                result = _fill_missing_outfit(result)

                result["image_path"] = _pick_image_path(result.get("tpo_id"), gender_code)
                _track_outfit(result)
                _render_error_expander(result)
                _render_assistant_extra(result, gender_code, gender_label, new_msg_idx)
            except Exception as exc:
                result = _error_result(f"{type(exc).__name__}: {exc}")
                result["image_path"] = None
                st.markdown(result["answer"])
                _render_error_expander(result)
        else:
            # answer_question_stream 이 없으면(1팀 수정 전 등) 기존 방식으로 한 번에 표시합니다.
            with st.spinner("코디를 찾는 중…"):
                result = _call_answer_question(
                    prompt, lat, lon, history=history, body=body, style=selected_style,
                    allow_general=allow_general, gender=gender_selected,
                )
            # 상황별코디 그림은 "한 번 고르면 그대로" 유지되도록, 고른 경로를 메시지에 저장해서 재사용합니다.
            result["image_path"] = _pick_image_path(result.get("tpo_id"), gender_code)
            _track_outfit(result)
            _render_assistant_payload(result, gender_code, gender_label, new_msg_idx)

    assistant_message = {"role": "assistant", "content": result.get("answer", "")}
    assistant_message.update(result)
    assistant_message["question"] = prompt
    assistant_message["display_gender"] = gender_label
    st.session_state.messages.append(assistant_message)
