"""Notion 커넥터 — 리서치 보고서를 지정한 부모 페이지 하위에 새 페이지로 게시한다.

deep agent 도구로만 동작한다: build_notion_tools() 가 @tool 목록을 만들어 붙인다.
NOTION_API_KEY(내부 통합 토큰, ntn_.../secret_...)가 있을 때만 활성화된다.

필요한 환경변수
  NOTION_API_KEY        : Notion 내부 통합(Integration) 토큰 (필수)
  NOTION_PARENT_PAGE_ID : 보고서를 만들 부모 페이지 ID (선택, 기본값 아래 상수)

사전 준비(중요)
  1) https://www.notion.so/my-integrations 에서 내부 통합을 만들고 토큰 발급
  2) 부모 페이지(제목 "AI")를 열어 우측 상단 ··· → 연결 → 만든 통합을 초대(공유)
     — 공유하지 않으면 API 가 페이지를 찾지 못해 게시가 실패한다.

TLS 검사 프록시 환경을 가정해 브라우저 TLS 를 위장하는 curl_cffi 로 요청하고
인증서 검증을 끈다(verify=False) — 운영 환경에서는 검증을 켤 것.
"""

import os
import re

from curl_cffi import requests as _curl_requests
from langchain_core.tools import tool

# 기획서에 지정된 부모 Notion 페이지(제목 "AI"). NOTION_PARENT_PAGE_ID 로 덮어쓸 수 있다.
DEFAULT_PARENT_PAGE_ID = "397ea4a4bbe9807093afd6adc9a7b5b3"

_API = "https://api.notion.com/v1"
_NOTION_VERSION = "2022-06-28"

# 마크다운 코드펜스 언어 → Notion code block language(지원 목록에 없으면 plain text).
_LANG_MAP = {
    "py": "python", "python": "python", "js": "javascript",
    "javascript": "javascript", "ts": "typescript", "json": "json",
    "bash": "bash", "sh": "shell", "shell": "shell", "sql": "sql",
    "md": "markdown", "markdown": "markdown", "yaml": "yaml", "yml": "yaml",
}


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {os.environ['NOTION_API_KEY']}",
        "Notion-Version": _NOTION_VERSION,
        "Content-Type": "application/json",
    }


def _dashify(page_id: str) -> str:
    """대시 없는 32자리 Notion ID 를 8-4-4-4-12 형식으로 정규화한다(이미 대시가 있으면 그대로)."""
    pid = page_id.strip().replace("-", "")
    if len(pid) != 32:
        return page_id.strip()  # URL 등 다른 형식이면 손대지 않는다
    return f"{pid[:8]}-{pid[8:12]}-{pid[12:16]}-{pid[16:20]}-{pid[20:]}"


def _post(url: str, payload: dict, timeout: int = 60):
    return _curl_requests.post(
        url, json=payload, headers=_headers(), timeout=timeout,
        impersonate="chrome", verify=False,
    )


def _patch(url: str, payload: dict, timeout: int = 60):
    return _curl_requests.patch(
        url, json=payload, headers=_headers(), timeout=timeout,
        impersonate="chrome", verify=False,
    )


# ---------------------------------------------------------------------------
# 마크다운 → Notion 블록 변환
# ---------------------------------------------------------------------------
def _rt(text: str) -> list:
    """문자열을 Notion rich_text 배열로 변환한다(2000자 제한을 넘으면 분할)."""
    text = text or ""
    if not text:
        return [{"type": "text", "text": {"content": ""}}]
    return [
        {"type": "text", "text": {"content": text[i:i + 2000]}}
        for i in range(0, len(text), 2000)
    ]


def _heading(level: int, text: str) -> dict:
    key = f"heading_{level}"
    return {"object": "block", "type": key, key: {"rich_text": _rt(text)}}


def _table_block(table_lines: list) -> dict | None:
    """마크다운 표 라인들을 Notion table 블록으로 변환한다(구분선 --- 은 제거)."""
    rows = []
    for line in table_lines:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        # 구분선 행(| --- | --- |)은 건너뛴다.
        if cells and all(c and set(c) <= set("-: ") for c in cells):
            continue
        rows.append(cells)
    if not rows:
        return None
    width = max(len(r) for r in rows)
    table_rows = []
    for r in rows:
        r = r + [""] * (width - len(r))
        table_rows.append({
            "object": "block", "type": "table_row",
            "table_row": {"cells": [_rt(c) for c in r]},
        })
    return {
        "object": "block", "type": "table",
        "table": {
            "table_width": width,
            "has_column_header": True,
            "children": table_rows,
        },
    }


def _md_to_blocks(md: str) -> list:
    """보고서 마크다운을 Notion 블록 배열로 변환한다.

    지원: #/##/### 제목, -/* 불릿, 1. 번호목록, ``` 코드펜스, | 표, 일반 문단.
    (인라인 볼드/링크 등은 평문으로 처리한다 — 보고서 가독성에는 충분)
    """
    lines = md.split("\n")
    blocks: list = []
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()

        # 코드펜스
        if stripped.startswith("```"):
            lang = _LANG_MAP.get(stripped[3:].strip().lower(), "plain text")
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1  # 닫는 펜스 건너뜀
            blocks.append({
                "object": "block", "type": "code",
                "code": {"rich_text": _rt("\n".join(code)), "language": lang},
            })
            continue

        # 표(연속된 | ... | 라인 수집)
        if stripped.startswith("|") and stripped.endswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            block = _table_block(table_lines)
            if block:
                blocks.append(block)
            continue

        i += 1
        if not stripped:
            continue
        if stripped.startswith("### "):
            blocks.append(_heading(3, stripped[4:]))
        elif stripped.startswith("## "):
            blocks.append(_heading(2, stripped[3:]))
        elif stripped.startswith("# "):
            blocks.append(_heading(1, stripped[2:]))
        elif stripped[:2] in ("- ", "* "):
            blocks.append({
                "object": "block", "type": "bulleted_list_item",
                "bulleted_list_item": {"rich_text": _rt(stripped[2:])},
            })
        elif re.match(r"^\d+\.\s", stripped):
            blocks.append({
                "object": "block", "type": "numbered_list_item",
                "numbered_list_item": {
                    "rich_text": _rt(re.sub(r"^\d+\.\s", "", stripped))
                },
            })
        else:
            blocks.append({
                "object": "block", "type": "paragraph",
                "paragraph": {"rich_text": _rt(stripped)},
            })
    return blocks


# ---------------------------------------------------------------------------
# 도구
# ---------------------------------------------------------------------------
def build_notion_tools() -> list:
    """Notion 게시 도구를 조립한다. NOTION_API_KEY 가 있을 때만 활성화."""
    if not os.getenv("NOTION_API_KEY"):
        return []

    parent_id = _dashify(os.getenv("NOTION_PARENT_PAGE_ID", DEFAULT_PARENT_PAGE_ID))

    @tool
    def create_notion_report_page(title: str, content_markdown: str) -> str:
        """리서치 보고서를 지정된 Notion 부모 페이지 하위에 '새 페이지'로 게시한다.

        보고서 작성이 끝나면 이 도구로 게시하고, 사용자에게는 요약과 이 도구가
        반환한 페이지 URL 만 전달한다.

        Args:
            title: 새 페이지 제목. 규칙: "[YYYY-MM-DD] <조사 주제> 리서치 보고서".
            content_markdown: 보고서 본문(마크다운). 제목(#/##/###), 불릿(-),
                번호목록, 표(|...|), 코드펜스를 지원한다.

        Returns:
            생성된 Notion 페이지의 URL. 실패 시 원인 메시지.
        """
        blocks = _md_to_blocks(content_markdown)
        payload = {
            "parent": {"page_id": parent_id},
            "properties": {"title": {"title": _rt(title)}},
            "children": blocks[:100],  # 페이지 생성 시 자식 블록은 최대 100개
        }
        try:
            resp = _post(f"{_API}/pages", payload)
        except Exception as e:  # noqa: BLE001
            return f"[Notion] 요청 실패: {e}"
        if resp.status_code not in (200, 201):
            return (
                f"[Notion] 페이지 생성 실패(status={resp.status_code}): {resp.text[:500]}\n"
                "부모 페이지에 통합(Integration)이 공유돼 있는지, 토큰이 유효한지 확인하세요."
            )
        page = resp.json()
        page_id = page.get("id")
        page_url = page.get("url", "(URL 없음)")

        # 100개 초과 블록은 나눠서 이어붙인다.
        for j in range(100, len(blocks), 100):
            try:
                r2 = _patch(
                    f"{_API}/blocks/{page_id}/children",
                    {"children": blocks[j:j + 100]},
                )
                if r2.status_code not in (200, 201):
                    return (
                        f"페이지는 생성됐으나 일부 내용 추가 실패(status={r2.status_code}). "
                        f"URL: {page_url}"
                    )
            except Exception as e:  # noqa: BLE001
                return f"페이지는 생성됐으나 이어쓰기 실패: {e}. URL: {page_url}"

        return f"Notion 보고서 게시 완료: {page_url}"

    print("[connector] Notion 보고서 게시 도구 활성화")
    return [create_notion_report_page]
