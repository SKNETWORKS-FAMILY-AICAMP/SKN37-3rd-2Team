# -*- coding: utf-8 -*-
"""
오늘의 코디 - 코디 결과 카드 화면 조각 (2팀 담당)

app.py 에서 상황별코디/체형별코디 응답(outfit 있음)일 때 호출합니다.
이 파일은 "그리기"만 담당하고, 실제로 answer_question 을 다시 호출하는 것은 app.py 가
render_outfit_card() 의 반환값(action)을 보고 처리합니다. (session_state/히스토리 관리는 app.py 책임)
"""

from __future__ import annotations

import html
import os
import re
import urllib.parse
from typing import Optional

import streamlit as st
from colors import COLOR_PALETTE

from outfit_image import generate_outfit_image

STYLE_OPTIONS = ["캐주얼", "미니멀", "포멀", "스트릿"]

_URL_PATTERN = re.compile(r"https?://\S+")
_URL_TRAILING_PUNCT = ".,;:)]}'\">"


def _extract_url(raw: Optional[str]) -> Optional[str]:
    if not raw:
        return None
    match = _URL_PATTERN.search(str(raw))
    if not match:
        return None
    url = match.group(0)
    while url and url[-1] in _URL_TRAILING_PUNCT:
        url = url[:-1]
    return url or None


def _item_label(item: dict) -> str:
    label = f"{item.get('color', '')} {item.get('name', '')}".strip()
    return label or "아이템"


def _render_care_expander(items: list) -> None:
    care_entries = [(item, item.get("care")) for item in items if item.get("care")]
    if not care_entries:
        return
    with st.expander("세탁·관리"):
        for item, care in care_entries:
            st.markdown(f"**{_item_label(item)}**")
            for tip in care:
                st.markdown(f"- {tip}")


def _render_shop_expander(items: list, gender_label: str, shop_urls: dict) -> None:
    if not items:
        return
    st.markdown("**구매하러 가기**")
    for item in items:
        st.markdown(f"**{_item_label(item)}**")
        keyword = item.get("shop_keyword") or item.get("name") or ""
        search_term = f"{gender_label} {keyword}".strip()
        cols = st.columns(len(shop_urls))
        for col, (shop, template) in zip(cols, shop_urls.items()):
            with col:
                st.link_button(shop, template.format(q=urllib.parse.quote(search_term)), width="stretch")


def _render_policy_expander(policy: Optional[dict]) -> None:
    if not policy:
        return
    with st.expander("교환·환불 안내"):
        st.markdown(policy.get("summary", ""))
        st.markdown("자세한 내용은 고객센터에 문의해 주세요.")


def render_size_info(size: Optional[dict]) -> None:
    """size 가 있으면 추천 사이즈+근거+출처를 보여줍니다. None 이면 아무것도 추가하지 않습니다
    (이미 답변 문장 안에 안내가 있다고 가정).

    1팀이 size.top/size.bottom(상의/하의 개별 사이즈)을 추가하면 우선 사용하고,
    없으면(아직 미구현 포함) 기존 size.recommend 로 폴백합니다. top/bottom 중 하나만 있어도
    확인된 쪽만 정상 표시합니다."""
    if not size:
        return
    top = size.get("top")
    bottom = size.get("bottom")
    recommend = size.get("recommend", "")
    basis = size.get("basis", "")

    if top and bottom:
        headline = f"상의 {top} · 하의 {bottom}"
    elif top:
        headline = f"상의 {top}"
    elif bottom:
        headline = f"하의 {bottom}"
    elif recommend:
        headline = f"추천 사이즈 {recommend}"
    else:
        headline = None

    if headline:
        st.markdown(f"**{headline}**" + (f" (근거: {basis})" if basis else ""))
    elif basis:
        st.markdown(f"**사이즈 추천** (근거: {basis})")
    else:
        st.markdown("**사이즈 추천**")

    source = size.get("source")
    if source:
        url = _extract_url(source)
        if url:
            st.markdown(f"[출처]({url})")
        else:
            st.caption(f"출처: {source}")


def render_outfit_card(
    outfit: dict,
    policy: Optional[dict],
    gender_code: str,
    gender_label: str,
    msg_idx: int,
    shop_urls: dict,
    palette_names: list,
) -> Optional[dict]:
    """코디 결과 카드를 그립니다.

    반환값(action)은 app.py 가 처리할 다음 액션입니다:
      {"style": "캐주얼"} / {"exclude_add": True} / None(액션 없음)
    (색상 고정 UI는 제거되어 "locked_colors" action은 더 이상 발생하지 않습니다.)
    """
    items = outfit.get("items") or []
    action = None
    reason = outfit.get("reason")
    if reason:
        st.markdown(reason)
    st.subheader("추천 조합")
    image_path = None
    if items:
        with st.spinner("코디 사진을 준비하는 중…"):
            try:
                image_path = generate_outfit_image(items, gender_label, allow_generate=st.session_state.get("allow_images", True), style=outfit.get("style"))
            except Exception:
                image_path = None
    if image_path and os.path.isfile(image_path):
        st.image(image_path, width="stretch")
    elif not st.session_state.get("allow_images", True):
        st.caption("사진 생성이 꺼져 있습니다")
    else:
        st.caption("사진을 불러오지 못했습니다.")
    for item in items:
        color = str(item.get("hex") or COLOR_PALETTE.get(item.get("color"), ""))
        chip = f'<span style="display:inline-block;width:0.8em;height:0.8em;border-radius:50%;background:{color};border:1px solid #aaa;margin-right:0.4em"></span>' if re.fullmatch(r"#[0-9a-fA-F]{6}", color) else ""
        st.markdown(f"{chip}{html.escape(_item_label(item))}", unsafe_allow_html=True)
    if items:
        st.markdown("**아이템별 추천 이유**")
        for item in items:
            if item.get("reason"):
                st.markdown(f"- **{_item_label(item)}**: {item['reason']}")
    _render_shop_expander(items, gender_label, shop_urls)
    _render_care_expander(items)
    _render_policy_expander(policy)
    if items and st.button("옷장에 저장", key=f"save_{msg_idx}"):
        from datetime import date
        from uuid import uuid4
        st.session_state.setdefault("wardrobe", []).append({"id": uuid4().hex, "image_path": image_path, "items": [dict(item) for item in items], "style": outfit.get("style") or st.session_state.get("preferred_style"), "date": date.today().isoformat()})
        st.rerun()
    st.markdown("**다른 스타일로 보기**")
    style_cols = st.columns(len(STYLE_OPTIONS))
    for style_label, col in zip(STYLE_OPTIONS, style_cols):
        with col:
            if st.button(style_label, key=f"style_{msg_idx}_{style_label}", width="stretch"):
                action = {"style": style_label}
    if st.button("다른 코디 보기", key=f"another_{msg_idx}", width="stretch"):
        action = {"exclude_add": True}
    return action
