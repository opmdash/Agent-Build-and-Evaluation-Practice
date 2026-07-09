"""수집한 출처 목록을 보고서용 마크다운 표로 변환한다.

execute 도구로 workspace 에서 실행한다. 입력은 JSON(파일 경로 또는 stdin),
출력은 참고문헌 마크다운 표.

사용 예:
    python3 skills/ai_research_report/scripts/make_report_table.py sources.json
    echo '[{"title":"...", ...}]' | python3 .../make_report_table.py -

JSON 항목 필드: title, org, date, kind, summary, url (없으면 빈칸)
"""

import json
import sys


COLUMNS = [
    ("title", "제목"),
    ("org", "발행기관"),
    ("date", "발행일"),
    ("kind", "유형"),
    ("summary", "핵심내용"),
    ("url", "URL"),
]


def to_markdown_table(items: list) -> str:
    headers = ["번호"] + [label for _, label in COLUMNS]
    rows = ["| " + " | ".join(headers) + " |",
            "| " + " | ".join(["---"] * len(headers)) + " |"]
    for i, item in enumerate(items, start=1):
        cells = [str(i)] + [
            str(item.get(key, "")).replace("|", "\\|").replace("\n", " ")
            for key, _ in COLUMNS
        ]
        rows.append("| " + " | ".join(cells) + " |")
    return "\n".join(rows)


def main() -> None:
    if len(sys.argv) < 2:
        print("사용법: make_report_table.py <sources.json | ->", file=sys.stderr)
        sys.exit(1)
    src = sys.argv[1]
    raw = sys.stdin.read() if src == "-" else open(src, encoding="utf-8").read()
    items = json.loads(raw)
    if not isinstance(items, list):
        print("입력 JSON 은 출처 객체의 배열이어야 합니다.", file=sys.stderr)
        sys.exit(1)
    print(to_markdown_table(items))


if __name__ == "__main__":
    main()
