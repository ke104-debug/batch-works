#!/usr/bin/env python3
"""Pre-render staging gate for Why In 60 scene.json files.

This gate exists because video/011-013 rendered successfully while still
looking like stacked primitives.  A successful render is not evidence of a
watchable video, so staging must prove, before rendering, that every beat has
real assets/textures, a moving camera, character action, environment, and a
visible physical event.  Missing proof is a return-to-staging failure.
  2026-12-15 additions (SYSTEM.md sec.4 / queue 002): every beat after the
  first must declare "scene_transition" (how place/framing/subject changes
  from the previous beat; adding props to the same set does not count), and
  the scene must declare top-level "escalation" (how scale or detail grows
  toward the second half).  Missing either is an automatic return.

Expected staging fields (in addition to the existing ep_gen fields):

  {
    "environment": {
      "ground_texture": "aerial_sand",
      "background": "hdri:..." or a described set,
      "scatter": ["fern_02", "rock_07", ...]
    },
    "beats": {
      "f1": {
        "camera": {"move": "push_in", "from": "...", "to": "..."},
        "character_action": "hero drags the barrel and falls back",
        "environment": ["riverbank", "reeds", "wet stones"],
        "failure_visual": "flood water lifts and tips the crate",
        "add": [...], "temp": [...], "events": [...]
      }
    }
  }

Usage:
  python3 validate_scene.py video/011/scene.json [more scene.json ...]
  python3 validate_scene.py --json video/011/scene.json

Exit code is 0 only when every scene passes.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

PRIMITIVE_KINDS = {"box", "cyl", "sphere", "cone", "plane"}
MAX_PRIMITIVE_SHARE = 0.40
MAX_SAME_ASSET_SHARE = 0.50
MIN_CHARACTER_ACTIONS = 3
MIN_ENVIRONMENT_ITEMS_PER_BEAT = 2
MIN_SCATTER_ITEMS = 3


def _props(beat: dict[str, Any]) -> list[dict[str, Any]]:
    props: list[dict[str, Any]] = []
    for key in ("add", "temp"):
        value = beat.get(key) or []
        if isinstance(value, list):
            props.extend(p for p in value if isinstance(p, dict))
    return props


def _is_failure_beat(name: str) -> bool:
    return name.startswith("f") and name[1:].isdigit()


def validate_scene(scene: dict[str, Any]) -> dict[str, Any]:
    """Return a machine-readable pass/return decision for one scene."""
    failures: list[dict[str, str]] = []
    warnings: list[str] = []

    def fail(code: str, where: str, message: str, return_to: str = "staging") -> None:
        failures.append(
            {"code": code, "where": where, "message": message, "return_to": return_to}
        )

    beats = scene.get("beats")
    if not isinstance(beats, dict) or not beats:
        fail("no_beats", "scene", "beats がない、または空")
        beats = {}

    # --- Whole-scene environment: a flat colour is not an environment. ---
    environment = scene.get("environment")
    if not isinstance(environment, dict):
        fail(
            "environment_missing",
            "scene.environment",
            "環境定義がない（ground の単色指定だけでは環境にならない）",
        )
    else:
        if not environment.get("ground_texture"):
            fail("ground_texture_missing", "scene.environment", "地面テクスチャ指定がない")
        if not environment.get("background"):
            fail("background_missing", "scene.environment", "背景（HDRI/セット）指定がない")
        scatter = environment.get("scatter") or []
        if not isinstance(scatter, list) or len(scatter) < MIN_SCATTER_ITEMS:
            fail(
                "scatter_too_sparse",
                "scene.environment.scatter",
                f"散布物が {MIN_SCATTER_ITEMS} 種未満",
            )

    # --- Escalation: scale/detail must grow toward the second half. ---
    escalation = scene.get("escalation")
    esc_text = ""
    if isinstance(escalation, str):
        esc_text = escalation.strip()
    elif isinstance(escalation, (list, dict)):
        esc_text = json.dumps(escalation, ensure_ascii=False).strip(" []{}")
    if not esc_text:
        fail(
            "escalation_missing",
            "scene.escalation",
            "エスカレーション（後半に向けたスケール拡大／詳細化）の明記がない",
            return_to="planning",
        )

    all_props: list[dict[str, Any]] = []
    character_actions: list[str] = []
    camera_moves: list[str] = []

    for beat_index, (name, raw_beat) in enumerate(beats.items()):
        beat = raw_beat if isinstance(raw_beat, dict) else {}
        props = _props(beat)
        all_props.extend(props)
        where = f"beats.{name}"

        # Camera must be designed per beat, not left to a default wide shot.
        camera = beat.get("camera") or beat.get("shot")
        if not camera:
            fail("camera_missing", where, "カメラ指定がない（既定のワイド移動に任せている）")
        elif isinstance(camera, dict):
            move = str(camera.get("move") or "").strip()
            if not move or move in {"static", "fixed", "none"}:
                fail("camera_static", where, "カメラが固定、または動きの指定がない")
            else:
                camera_moves.append(move)
        else:
            camera_moves.append(str(camera))

        # Scene must actually change every 2-3 seconds (i.e. every beat):
        # same set + more props is the 011-013 failure mode.
        if beat_index > 0:
            transition = beat.get("scene_transition") or beat.get("transition")
            trans_text = ""
            if isinstance(transition, str):
                trans_text = transition.strip()
            elif isinstance(transition, dict):
                trans_text = str(
                    transition.get("change") or transition.get("to") or ""
                ).strip()
            if not trans_text:
                fail(
                    "scene_transition_missing",
                    where,
                    "場面転換の指定がない（同一セットへの小道具追加だけでは転換にならない）",
                )

        # A facial expression is not acting.  The hero must do something.
        action = str(beat.get("character_action") or "").strip()
        if not action:
            fail(
                "character_action_missing",
                where,
                "キャラ動作の指定がない（face だけでは棒立ちになる）",
            )
        else:
            character_actions.append(action)

        beat_environment = beat.get("environment")
        if (
            not isinstance(beat_environment, list)
            or len([x for x in beat_environment if str(x).strip()])
            < MIN_ENVIRONMENT_ITEMS_PER_BEAT
        ):
            fail(
                "beat_environment_missing",
                where,
                f"その beat の環境要素が {MIN_ENVIRONMENT_ITEMS_PER_BEAT} 件未満",
            )

        if _is_failure_beat(name):
            if not str(beat.get("failure_visual") or "").strip():
                fail(
                    "failure_visual_missing",
                    where,
                    "失敗が画面でどう見えるかの指定がない",
                    return_to="planning",
                )
            events = beat.get("events") or []
            if not events:
                fail("failure_event_missing", where, "失敗を起こすイベントがない")

        # A beat built only from primitives is the 011-013 failure mode.
        if props and all(p.get("kind") in PRIMITIVE_KINDS for p in props):
            fail(
                "primitive_only_beat",
                where,
                "その beat の新規部品が単色プリミティブだけ",
                return_to="planning",
            )

        # Textured primitives are acceptable; flat-colour ones must say why.
        for prop in props:
            if prop.get("kind") in PRIMITIVE_KINDS and not (
                prop.get("texture") or prop.get("material")
            ):
                warnings.append(
                    f"{where}: {prop.get('name', '?')} はテクスチャ/マテリアル指定なし"
                )

    if all_props:
        primitive_count = sum(1 for p in all_props if p.get("kind") in PRIMITIVE_KINDS)
        share = primitive_count / len(all_props)
        if share > MAX_PRIMITIVE_SHARE:
            fail(
                "primitive_share_too_high",
                "scene",
                f"プリミティブ比率 {share:.0%}（上限 {MAX_PRIMITIVE_SHARE:.0%}、"
                f"{primitive_count}/{len(all_props)} 個）",
                return_to="planning",
            )

        asset_slugs = [str(p.get("slug")) for p in all_props if p.get("kind") == "asset"]
        if asset_slugs:
            slug, count = Counter(asset_slugs).most_common(1)[0]
            if count / len(asset_slugs) > MAX_SAME_ASSET_SHARE:
                fail(
                    "asset_repetition",
                    "scene",
                    f"実アセットの過半が同一素材 {slug}（{count}/{len(asset_slugs)} 個）",
                    return_to="planning",
                )
        else:
            fail("no_real_assets", "scene", "実アセットが1つもない", return_to="planning")

    if beats and len(set(character_actions)) < MIN_CHARACTER_ACTIONS:
        fail(
            "character_actions_too_few",
            "scene",
            f"異なるキャラ動作が {len(set(character_actions))} 種"
            f"（最低 {MIN_CHARACTER_ACTIONS} 種）",
        )
    if beats and camera_moves and len(set(camera_moves)) < 2:
        fail("camera_moves_too_few", "scene", "カメラの動きが全 beat 同じ")

    return {
        "passed": not failures,
        "decision": "proceed_to_render" if not failures else "return",
        "return_to": sorted({f["return_to"] for f in failures}),
        "failures": failures,
        "warnings": warnings,
        "stats": {
            "beats": len(beats),
            "props": len(all_props),
            "primitive_props": sum(
                1 for p in all_props if p.get("kind") in PRIMITIVE_KINDS
            ),
            "asset_props": sum(1 for p in all_props if p.get("kind") == "asset"),
            "distinct_character_actions": len(set(character_actions)),
            "distinct_camera_moves": len(set(camera_moves)),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenes", nargs="+", help="scene.json paths")
    parser.add_argument("--json", action="store_true", help="emit JSON")
    args = parser.parse_args(argv)

    results = []
    for path_text in args.scenes:
        path = Path(path_text)
        try:
            scene = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # unreadable input is also a return
            result = {
                "passed": False,
                "decision": "return",
                "return_to": ["staging"],
                "failures": [
                    {
                        "code": "unreadable",
                        "where": str(path),
                        "message": str(exc),
                        "return_to": "staging",
                    }
                ],
                "warnings": [],
                "stats": {},
            }
        else:
            result = validate_scene(scene)
        results.append({"path": str(path), **result})

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for result in results:
            verdict = "PASS" if result["passed"] else "RETURN"
            print(f"[{verdict}] {result['path']}  stats={result['stats']}")
            for failure in result["failures"]:
                print(
                    f"  - {failure['where']}: {failure['message']}"
                    f"（差戻し先: {failure['return_to']}）"
                )
            for warning in result["warnings"]:
                print(f"  ! {warning}")

    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
