#!/usr/bin/env python3
"""Apply lightweight presentation fixes to a generated DocC site."""

from __future__ import annotations

import json
import hashlib
import shutil
import sys
from pathlib import Path


CODE_GUIDES = {
    "01-ProjectSetup-01.swift": (
        "📌 코드 확인: 약 1번째 줄부터, 약 6번째 줄부터",
        "📍 위치: GraspApp App 선언 전체와 GraspApp.body 내부의 WindowGroup",
    ),
    "01-ProjectSetup-02.swift": (
        "📌 코드 확인: 약 1번째 줄부터",
        "📍 위치: ContentView 구조체 전체",
    ),
    "01-ProjectSetup-03.swift": (
        "📌 코드 확인: 약 1번째 줄부터",
        "📍 위치: ImmersiveView 구조체 전체",
    ),
    "02-HandTracking-01.swift": (
        "📄 새 파일 생성: 약 1번째 줄부터",
        "📍 위치: Grasp 앱 Target 내부",
    ),
    "02-HandTracking-02.swift": (
        "✅ 코드 추가: 약 10번째 줄부터",
        "📍 위치: HandTrackingManager 클래스 내부, session과 handTracking 프로퍼티 아래",
    ),
    "02-HandTracking-03.swift": (
        "✅ 코드 추가: 약 18번째 줄과 약 25번째 줄부터",
        "📍 위치: startTracking() 내부와 HandTrackingManager 클래스 내부",
    ),
    "02-HandTracking-04.swift": (
        "✏️ 코드 수정: 약 6번째 줄과 약 12번째 줄부터",
        "📍 위치: ImmersiveView 구조체의 프로퍼티 영역과 RealityView 뒤",
    ),
    "03-HandJoints-01.swift": (
        "✅ 코드 추가: 약 33번째 줄부터",
        "📍 위치: processHandUpdates() 내부, isTracked guard 바로 아래",
    ),
    "03-HandJoints-02.swift": (
        "✅ 코드 추가: 약 37번째 줄부터",
        "📍 위치: processHandUpdates() 내부, skeleton guard 아래",
    ),
    "03-HandJoints-03.swift": (
        "✅ 코드 추가: 약 44번째 줄과 약 76번째 줄부터",
        "📍 위치: processHandUpdates() 내부 Joint 선택 아래와 HandTrackingManager 클래스 하단",
    ),
    "04-FingerDistance-01.swift": (
        "📄 새 파일 생성: 약 1번째 줄부터",
        "📍 위치: Grasp 앱 Target 내부",
    ),
    "04-FingerDistance-02.swift": (
        "✅ 코드 추가: 약 10번째 줄과 약 76번째 줄부터",
        "📍 위치: HandTrackingManager 프로퍼티 영역과 processHandUpdates()의 wristPosition 계산 아래",
    ),
    "04-FingerDistance-03.swift": (
        "🔄 코드 교체: 약 76번째 줄부터",
        "📍 위치: processHandUpdates() 내부의 기존 indexDistance 계산과 출력 부분",
    ),
    "05-GraspProgress-01.swift": (
        "✅ 코드 추가: 약 11번째 줄부터",
        "📍 위치: GraspDetector 구조체 내부, fingerDistance(from:to:) 메서드 아래",
    ),
    "05-GraspProgress-02.swift": (
        "✅ 코드 추가: 약 22번째 줄부터",
        "📍 위치: GraspDetector 구조체 내부, closureProgress(distance:) 메서드 아래",
    ),
    "05-GraspProgress-03.swift": (
        "✅ 코드 추가: 약 109번째 줄부터",
        "📍 위치: processHandUpdates() 내부, 다섯 손가락 거리값을 출력하는 print 바로 아래",
    ),
    "06-SphereVisibility-01.swift": (
        "📄 새 파일 생성: 약 1번째 줄부터",
        "📍 위치: Grasp 앱 Target 내부",
    ),
    "06-SphereVisibility-02.swift": (
        "✏️ 코드 수정: 약 9번째 줄부터",
        "📍 위치: ImmersiveView.body 내부의 RealityView content 클로저",
    ),
    "06-SphereVisibility-03.swift": (
        "✅ 코드 추가: 약 9번째 줄, 약 120번째 줄, 약 146번째 줄부터",
        "📍 위치: HandTrackingManager 프로퍼티 영역, processHandUpdates()의 graspProgress 계산 아래, 클래스 하단",
    ),
    "06-SphereVisibility-04.swift": (
        "✏️ 코드 수정: 약 36번째 줄과 약 42번째 줄",
        "📍 위치: processHandUpdates() 내부의 isTracked guard와 skeleton guard",
    ),
}

# One entry per teaching step that displays this snapshot, in reading order.
# Numbers refer to the displayed excerpt, which can be shorter than the app file.
STEP_FOCUS = {
    "01-ProjectSetup-01.swift": ["3-4", "6-9"],
    "01-ProjectSetup-02.swift": ["3 5-8"],
    "01-ProjectSetup-03.swift": ["4 7"],
    "01-ProjectSetup-04.swift": ["6 10"],
    "01-ProjectSetup-05.swift": ["4-5 7-8", "11-15", "17-19"],
    "02-HandTracking-01.swift": ["1-2 4-5", "7-8"],
    "02-HandTracking-02.swift": ["10 12-14", "11 16 18-20"],
    "02-HandTracking-03.swift": ["18 25 27 29", "31-33", "35-41", "37 40"],
    "02-HandTracking-04.swift": ["6", "12-14"],
    "03-HandJoints-01.swift": ["33-35"],
    "03-HandJoints-02.swift": ["37-42", "37", "38-41", "42"],
    "03-HandJoints-03.swift": ["81-83", "85-89", "44-72", "44 49 54 59 64 69"],
    "04-FingerDistance-01.swift": ["1 3-9"],
    "04-FingerDistance-02.swift": ["10 76-81"],
    "04-FingerDistance-03.swift": ["76-79 86-107"],
    "05-GraspProgress-01.swift": ["11-19"],
    "05-GraspProgress-02.swift": ["22-56"],
    "05-GraspProgress-03.swift": ["109-118"],
    "06-SphereVisibility-01.swift": ["1 4-6 8-10 13-15"],
    "06-SphereVisibility-02.swift": ["10-21", "23-24"],
    "06-SphereVisibility-03.swift": ["12-15", "125-126 130-153"],
    "06-SphereVisibility-04.swift": ["36-38 42-44"],
    "Final-GraspApp.swift": ["6 10"],
    "Final-ContentView.swift": ["12-15 17-18"],
    "Final-ImmersiveView.swift": ["9-11 21 23-24 26-27"],
    "Final-HandTrackingManager.swift": ["69-72 111-118 122-127 166-168"],
    "Final-GraspDetector.swift": ["8 11-19"],
    "Final-GraspController.swift": ["5 14-15"],
}


# These snapshots cover edits at different insertion points in the same file.
# Use the start of each highlighted range as a landmark in the displayed file.
STEP_LOCATIONS = {
    "02-HandTracking-04.swift": [
        ("✅ 코드 추가", "ImmersiveView의 body 선언 위, 구조체 프로퍼티 영역"),
        ("✅ 코드 추가", "body 안에서 RealityView의 닫는 중괄호 바로 뒤"),
    ],
    "06-SphereVisibility-02.swift": [
        ("✅ 코드 추가", "RealityView의 content 클로저 안, 기존 콘텐츠 주석 자리"),
        ("✅ 코드 추가", "같은 클로저의 sphere.position 아래, .task 앞"),
    ],
    "06-SphereVisibility-03.swift": [
        ("✅ 코드 추가", "graspDetector 아래, startTracking() 위의 프로퍼티 영역"),
        ("✅ 코드 추가", "processHandUpdates()의 graspProgress 출력 아래와 메서드 밖 getJointPosition() 위"),
    ],
}


def focus_steps(data: dict) -> None:
    references = data.get("references", {})
    uses: dict[str, int] = {}
    for section in data.get("sections", []):
        for task in section.get("tasks", []):
            for step in task["stepsSection"]:
                source = step.get("code")
                if source not in STEP_FOCUS:
                    continue
                index = uses.get(source, 0)
                uses[source] = index + 1
                file = references[source]
                lines = file["content"]
                highlights = []
                for span in STEP_FOCUS[source][index].split():
                    bounds = span.split("-")
                    first, last = int(bounds[0]), int(bounds[-1])
                    if not 1 <= first <= last <= len(lines):
                        raise ValueError(f"Invalid focus {span} in {source}")
                    highlights.extend({"line": n} for n in range(first, last + 1)
                                      if lines[n - 1].strip())

                # DocC stores highlights on a file reference. Give each use its
                # own reference while keeping the visible filename and full code.
                key = f"{Path(source).stem}-focus-{index + 1}.swift"
                references[key] = dict(file, identifier=key, highlights=highlights)
                step["code"] = key
                if source in STEP_LOCATIONS:
                    action, location = STEP_LOCATIONS[source][index]
                    starts = [span.split("-")[0] for span in STEP_FOCUS[source][index].split()]
                    position = "과 ".join(f"약 {line}번째 줄" for line in starts)
                    step["caption"] = guide_caption((
                        f"{action}: {position}부터", f"📍 위치: {location}"
                    ))

    for source, count in uses.items():
        if count != len(STEP_FOCUS[source]):
            raise ValueError(f"Expected {len(STEP_FOCUS[source])} steps for {source}, got {count}")


def inline_content_from_text(text: str) -> list[dict[str, str]]:
    """Convert lightweight backtick spans into DocC inline code nodes."""
    inline_content: list[dict[str, str]] = []
    parts = text.split("`")

    for index, part in enumerate(parts):
        if not part:
            continue

        if index % 2:
            inline_content.append({"type": "codeVoice", "code": part})
        else:
            inline_content.append({"type": "text", "text": part})

    return inline_content


def guide_caption(guide: tuple[str, str]) -> list[dict[str, object]]:
    title, location = guide
    return [
        {
            "type": "paragraph",
            "inlineContent": inline_content_from_text(f"{title}\n{location}"),
        }
    ]


def normalized_base_path(value: str) -> str:
    base_path = value.strip() or "/"
    if not base_path.startswith("/"):
        base_path = f"/{base_path}"
    if not base_path.endswith("/"):
        base_path = f"{base_path}/"
    return base_path


def inject_asset_tags(
    html_path: Path,
    base_path: str,
    css_version: str,
    js_version: str,
) -> None:
    html = html_path.read_text(encoding="utf-8")
    stylesheet = (
        f'<link href="{base_path}css/grasp-tutorial.css?v={css_version}" rel="stylesheet">'
    )
    script = (
        f'<script defer src="{base_path}js/grasp-tutorial.js?v={js_version}"></script>'
    )

    if "grasp-tutorial.css" not in html:
        html = html.replace("</head>", f"{stylesheet}</head>")

    if "grasp-tutorial.js" not in html:
        html = html.replace("</body>", f"{script}</body>")

    html_path.write_text(html, encoding="utf-8")


def mark_swift_code(node: object) -> None:
    if isinstance(node, dict):
        code_file = node.get("code")
        if node.get("type") == "step" and code_file in CODE_GUIDES:
            node["caption"] = guide_caption(CODE_GUIDES[str(code_file)])

        identifier = str(node.get("identifier", ""))
        file_name = str(node.get("fileName", ""))
        is_swift_file = identifier.endswith(".swift") or file_name.endswith(".swift")

        if node.get("type") == "file" and is_swift_file:
            node["syntax"] = "swift"
            node["fileType"] = "swift"

        for value in node.values():
            mark_swift_code(value)

    elif isinstance(node, list):
        for item in node:
            mark_swift_code(item)


def update_json_file(json_path: Path) -> None:
    try:
        data = json.loads(json_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return

    mark_swift_code(data)
    focus_steps(data)
    json_path.write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: enhance-docc-site.py <site-dir> [base-path]", file=sys.stderr)
        return 2

    site_dir = Path(sys.argv[1]).resolve()
    base_path = normalized_base_path(sys.argv[2] if len(sys.argv) > 2 else "/")

    if not site_dir.is_dir():
        print(f"Site directory not found: {site_dir}", file=sys.stderr)
        return 1

    css_dir = site_dir / "css"
    js_dir = site_dir / "js"
    css_dir.mkdir(parents=True, exist_ok=True)
    js_dir.mkdir(parents=True, exist_ok=True)

    source_dir = Path(__file__).resolve().parent
    stylesheet_source = source_dir / "grasp-tutorial.css"
    script_source = source_dir / "grasp-tutorial.js"
    css_version = hashlib.sha256(stylesheet_source.read_bytes()).hexdigest()[:12]
    js_version = hashlib.sha256(script_source.read_bytes()).hexdigest()[:12]
    shutil.copy2(stylesheet_source, css_dir / "grasp-tutorial.css")
    shutil.copy2(script_source, js_dir / "grasp-tutorial.js")
    (site_dir / "theme-settings.json").write_text("{}\n", encoding="utf-8")

    for html_path in site_dir.rglob("*.html"):
        inject_asset_tags(html_path, base_path, css_version, js_version)

    data_dir = site_dir / "data"
    if data_dir.exists():
        for json_path in data_dir.rglob("*.json"):
            update_json_file(json_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
