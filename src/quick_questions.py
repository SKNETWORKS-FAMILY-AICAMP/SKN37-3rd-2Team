import streamlit as st


def _submit(question, label, *, gender=None, body=None):
    if question:
        st.info(question)
    if st.button(label, type="primary", width="stretch", disabled=not question):
        st.session_state["guided_request"] = (question, gender, body)
        st.rerun()


def _choice(label, options, **kwargs):
    return st.pills(label, options.split("|"), **kwargs)


def _custom(label, options):
    value = _choice(label, options + "|직접 입력")
    return st.text_input("직접 입력").strip() if value == "직접 입력" else value


@st.dialog("상황·체형별 코디", width="large")
def outfit_dialog(gender):
    occasion = _custom("어떤 상황에 입을 옷인가요?", "면접|출근|결혼식 하객|데이트|여행")
    season = _choice("계절", "오늘 날씨 기준|봄|여름|가을|겨울", default="오늘 날씨 기준")
    concerns = _choice("체형 고민 (여러 개 선택 가능)", "키 작음|키 큼|마른 체형|통통한 체형|상체 통통|하체 통통|어깨 좁음|어깨 넓음|배 나옴|다리 짧음", selection_mode="multi")
    gender = _choice("성별", "여성|남성", default=gender)
    parts = [gender, ", ".join(concerns), season, occasion]
    question = " / ".join(filter(None, parts)) + " 조건에 맞는 코디를 추천해 주세요."
    _submit(question if occasion else "", "코디 추천받기", gender=gender)


@st.dialog("사이즈 추천", width="large")
def size_dialog(gender, profile, brands):
    gender = _choice("성별", "여성|남성", default=gender)
    garment = _choice("어떤 옷의 사이즈가 궁금하세요?", "상의|하의|상·하의 모두", default="상·하의 모두")
    body = {}
    details = []
    columns = st.columns(2)
    for column, key, label, unit, values in [
        (columns[0], "height", "키", "cm", range(140, 201)),
        (columns[1], "weight", "몸무게", "kg", range(30, 151)),
    ]:
        options = [None, *values]
        value = column.selectbox(f"{label} ({unit})", options, index=options.index(profile.get(key)), format_func=lambda x: "선택 안 함" if x is None else str(x), key=f"quick_{key}")
        if value:
            body[key] = value
            details.append(f"{label} {value}{unit}")
    for key, label in [("chest", "가슴둘레"), ("waist", "허리둘레"), ("hip", "엉덩이둘레")]:
        value = st.number_input(f"{label} (cm)", min_value=0, value=profile.get(key, 0), key=f"quick_{key}")
        if value:
            body[key] = value
            details.append(f"{label} {value}cm")
    brand = st.selectbox("브랜드 (선택)", ["브랜드 무관", *brands])
    parts = [gender, *details, brand if brand != "브랜드 무관" else None]
    target = "상의와 하의" if garment == "상·하의 모두" else garment
    question = ", ".join(filter(None, parts)) + f" 기준으로 {target} 사이즈를 추천해 주세요."
    _submit(question if gender and garment and body else "", "사이즈 추천받기", gender=gender, body=body)


@st.dialog("소재별 세탁·보관법", width="large")
def care_dialog():
    item = _custom("어떤 옷인가요?", "니트·스웨터|패딩|코트|청바지|셔츠·블라우스|티셔츠|원피스|정장·슬랙스|가죽 재킷")
    material = _choice("소재는 무엇인가요?", "모르겠어요|면|울|캐시미어|린넨|실크|폴리에스터|나일론|레이온|데님|구스·덕다운|가죽|스웨이드", default="모르겠어요")
    topics = _choice("무엇이 궁금하세요?", "세탁 방법|건조 방법|보관 방법|얼룩 제거 방법", selection_mode="multi", default=["세탁 방법", "보관 방법"])
    concern = _choice("옷 상태나 고민이 있나요? (선택)", "물빠짐 걱정|줄어듦 걱정|보풀·늘어남|계절 보관 예정|세탁기로 빨고 싶음")
    details = [item, f"소재 {material}" if material else None, concern]
    question = " / ".join(filter(None, details)) + f". {', '.join(topics)}을 알려주세요."
    _submit(question if item and topics else "", "세탁·보관법 알아보기")


@st.dialog("교환·환불 정책", width="large")
def returns_dialog():
    action = _choice("교환과 환불 중 무엇을 원하세요?", "교환|환불(반품)")
    reason = _choice("왜 교환·환불하려고 하세요?", "단순 변심|사이즈가 안 맞음|불량·하자|상품 설명과 다름|오배송|배송 중 파손")
    shop = _choice("어디서 구매하셨나요?", "온라인 쇼핑몰·앱|오프라인 매장|잘 모르겠어요")
    elapsed = _choice("상품을 받은 지 얼마나 됐나요? (선택)", "7일 이내|7일~30일|30일~3개월|3개월 이상")
    state = _choice("상품 상태는 어떤가요? (선택)", "택 그대로·미착용|한 번 입어 봄|택 제거·착용|세탁함|포장 훼손")
    topics = _choice("무엇이 궁금하세요?", "가능 여부|배송비 부담|신청 기한|환불 시점", selection_mode="multi", default=["가능 여부", "배송비 부담"])
    missing = [name for name, value in [("교환/환불", action), ("사유", reason), ("구매 경로", shop), ("궁금한 점", topics)] if not value]
    if missing:
        st.caption("선택해 주세요 — " + ", ".join(missing))
    details = [f"구매 경로 {shop}", f"사유 {reason}", f"수령 후 {elapsed}" if elapsed else None, state]
    question = " / ".join(filter(None, details)) + f". {action} 정책 중 {', '.join(topics)}에 대해 알려주세요."
    _submit(question if not missing else "", "교환·환불 안내 받기")
