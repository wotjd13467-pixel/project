#!/usr/bin/env python3
"""
Nexon Open API MapleStory Character Roster Sync Script.
Fetches basic info, stats, equipment, beauty, symbols, HEXA matrix, HEXA stat,
union, and dojang data for configured characters, writes maple/roster.json,
and injects the serialized payload into index.html if present.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

BASE_URL = "https://open.api.nexon.com/maplestory/v1"
CHARACTERS = ["설아델루", "레테의잔", "큔랄", "른웽"]

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
ROSTER_PATH = REPO_ROOT / "maple" / "roster.json"
INDEX_HTML_PATH = REPO_ROOT / "index.html"

START_MARKER = "/* __ROSTER_DATA_START__ */"
END_MARKER = "/* __ROSTER_DATA_END__ */"


def api_get(path: str, params: dict[str, str], api_key: str, retries: int = 3) -> dict[str, Any] | None:
    query = urllib.parse.urlencode(params)
    url = f"{BASE_URL}{path}?{query}"
    req = urllib.request.Request(
        url,
        headers={
            "x-nxopen-api-key": api_key,
            "Accept": "application/json",
            "User-Agent": "MapleChallengersPlanner/1.0",
        },
    )
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                time.sleep(1.2 * (attempt + 1))
                continue
            if e.code in (400, 404):
                return None
            if attempt < retries - 1:
                time.sleep(0.6)
                continue
            print(f"[WARN] HTTP {e.code} on {path}", file=sys.stderr)
            return None
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(0.6)
                continue
            print(f"[WARN] Error on {path}: {e}", file=sys.stderr)
            return None
    return None


def parse_stat_map(stat_resp: dict[str, Any] | None) -> dict[str, str]:
    result: dict[str, str] = {}
    if not stat_resp:
        return result
    for item in stat_resp.get("final_stat") or []:
        name = item.get("stat_name")
        val = item.get("stat_value")
        if name is not None and val is not None:
            result[name] = str(val)
    return result


def compact_equipment_list(items: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    compact: list[dict[str, Any]] = []
    for it in items or []:
        add_opt = it.get("item_add_option") or {}
        base_opt = it.get("item_base_option") or {}
        total_opt = it.get("item_total_option") or {}
        compact.append(
            {
                "part": it.get("item_equipment_part") or "",
                "slot": it.get("item_equipment_slot") or "",
                "name": it.get("item_name") or "",
                "icon": it.get("item_icon") or "",
                "starforce": int(it.get("starforce") or 0),
                "scroll_upgrade": int(it.get("scroll_upgrade") or 0),
                "potential_grade": it.get("potential_option_grade") or "",
                "potential": [
                    x
                    for x in [
                        it.get("potential_option_1"),
                        it.get("potential_option_2"),
                        it.get("potential_option_3"),
                    ]
                    if x
                ],
                "additional_grade": it.get("additional_potential_option_grade") or "",
                "additional": [
                    x
                    for x in [
                        it.get("additional_potential_option_1"),
                        it.get("additional_potential_option_2"),
                        it.get("additional_potential_option_3"),
                    ]
                    if x
                ],
                "soul_name": it.get("soul_name") or "",
                "soul_option": it.get("soul_option") or "",
                "special_ring_level": int(it.get("special_ring_level") or 0),
                "add_option": {
                    "str": int(add_opt.get("str") or 0),
                    "dex": int(add_opt.get("dex") or 0),
                    "int": int(add_opt.get("int") or 0),
                    "luk": int(add_opt.get("luk") or 0),
                    "max_hp": int(add_opt.get("max_hp") or 0),
                    "attack_power": int(add_opt.get("attack_power") or 0),
                    "magic_power": int(add_opt.get("magic_power") or 0),
                    "all_stat": int(add_opt.get("all_stat") or 0),
                    "boss_damage": int(add_opt.get("boss_damage") or 0),
                    "damage": int(add_opt.get("damage") or 0),
                },
                "base_option": {
                    "attack_power": int(base_opt.get("attack_power") or 0),
                    "magic_power": int(base_opt.get("magic_power") or 0),
                },
                "total_option": {
                    "attack_power": int(total_opt.get("attack_power") or 0),
                    "magic_power": int(total_opt.get("magic_power") or 0),
                },
            }
        )
    return compact


def compact_equipment(eq_resp: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not eq_resp:
        return []
    return compact_equipment_list(eq_resp.get("item_equipment"))


def compact_equipment_presets(eq_resp: dict[str, Any] | None) -> dict[str, list[dict[str, Any]]]:
    if not eq_resp:
        return {"1": [], "2": [], "3": []}
    return {
        "1": compact_equipment_list(eq_resp.get("item_equipment_preset_1")),
        "2": compact_equipment_list(eq_resp.get("item_equipment_preset_2")),
        "3": compact_equipment_list(eq_resp.get("item_equipment_preset_3")),
    }


def compact_beauty(beauty_resp: dict[str, Any] | None) -> dict[str, Any]:
    if not beauty_resp:
        return {}
    hair = beauty_resp.get("character_hair") or {}
    face = beauty_resp.get("character_face") or {}
    skin = beauty_resp.get("character_skin") or {}
    return {
        "hair": {
            "name": hair.get("hair_name") or "",
            "base_color": hair.get("base_color") or "",
            "mix_color": hair.get("mix_color") or "",
            "mix_rate": hair.get("mix_rate") or "",
        },
        "face": {
            "name": face.get("face_name") or "",
            "base_color": face.get("base_color") or "",
            "mix_color": face.get("mix_color") or "",
            "mix_rate": face.get("mix_rate") or "",
        },
        "skin": {
            "name": skin.get("skin_name") or beauty_resp.get("character_skin_name") or "",
            "color_style": skin.get("color_style") or "",
        },
    }


def compact_symbols(sym_resp: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not sym_resp:
        return []
    out: list[dict[str, Any]] = []
    for s in sym_resp.get("symbol") or []:
        name = s.get("symbol_name") or ""
        kind = "AUT" if "어센틱" in name else "ARC"
        max_lv = 11 if kind == "AUT" else 20
        out.append(
            {
                "name": name,
                "kind": kind,
                "level": int(s.get("symbol_level") or 0),
                "max_level": max_lv,
                "force": int(s.get("symbol_force") or 0),
                "growth_count": int(s.get("symbol_growth_count") or 0),
                "require_growth_count": int(s.get("symbol_require_growth_count") or 0),
                "icon": s.get("symbol_icon") or "",
            }
        )
    return out


def compact_hexa(hexa_resp: dict[str, Any] | None, hexa_stat_resp: dict[str, Any] | None) -> dict[str, Any]:
    cores: list[dict[str, Any]] = []
    if hexa_resp:
        for c in hexa_resp.get("character_hexa_core_equipment") or []:
            cores.append(
                {
                    "name": c.get("hexa_core_name") or "",
                    "level": int(c.get("hexa_core_level") or 0),
                    "type": c.get("hexa_core_type") or "",
                    "linked": [x.get("hexa_skill_id") for x in (c.get("linked_skill") or []) if x.get("hexa_skill_id")],
                }
            )
    stats: list[dict[str, Any]] = []
    if hexa_stat_resp:
        for key in ("character_hexa_stat_core", "character_hexa_stat_core_2", "character_hexa_stat_core_3"):
            for st in hexa_stat_resp.get(key) or []:
                if st.get("main_stat_name"):
                    stats.append(
                        {
                            "slot": st.get("slot_id") or key,
                            "main": st.get("main_stat_name"),
                            "main_lv": int(st.get("main_stat_level") or 0),
                            "sub1": st.get("sub_stat_name_1"),
                            "sub1_lv": int(st.get("sub_stat_level_1") or 0),
                            "sub2": st.get("sub_stat_name_2"),
                            "sub2_lv": int(st.get("sub_stat_level_2") or 0),
                            "grade": int(st.get("stat_grade") or 0),
                        }
                    )
    return {"cores": cores, "stats": stats}


def compact_cashitems(cash_resp: dict[str, Any] | None) -> dict[str, Any]:
    if not cash_resp:
        return {"preset_no": 1, "base": [], "preset_1": [], "preset_2": [], "preset_3": []}

    def norm_list(arr: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for it in arr or []:
            prism = it.get("cash_item_coloring_prism")
            out.append(
                {
                    "slot": it.get("cash_item_equipment_slot") or "",
                    "part": it.get("cash_item_equipment_part") or "",
                    "name": it.get("cash_item_name") or "",
                    "icon": it.get("cash_item_icon") or "",
                    "label": it.get("cash_item_label") or "",
                    "expire": it.get("date_expire") or "",
                    "prism": {
                        "range": prism.get("color_range") or "",
                        "hue": prism.get("hue"),
                        "sat": prism.get("saturation"),
                        "val": prism.get("value"),
                    }
                    if prism
                    else None,
                }
            )
        return out

    return {
        "preset_no": int(cash_resp.get("preset_no") or 1),
        "base": norm_list(cash_resp.get("cash_item_equipment_base")),
        "preset_1": norm_list(cash_resp.get("cash_item_equipment_preset_1")),
        "preset_2": norm_list(cash_resp.get("cash_item_equipment_preset_2")),
        "preset_3": norm_list(cash_resp.get("cash_item_equipment_preset_3")),
    }


def fetch_character(name: str, api_key: str) -> dict[str, Any]:
    id_resp = api_get("/id", {"character_name": name}, api_key)
    if not id_resp or not id_resp.get("ocid"):
        return {"name": name, "error": "OCID 조회 실패"}
    ocid = id_resp["ocid"]
    time.sleep(0.22)

    basic = api_get("/character/basic", {"ocid": ocid}, api_key) or {}
    time.sleep(0.22)
    stat_resp = api_get("/character/stat", {"ocid": ocid}, api_key)
    time.sleep(0.22)
    eq_resp = api_get("/character/item-equipment", {"ocid": ocid}, api_key)
    time.sleep(0.22)
    beauty_resp = api_get("/character/beauty-equipment", {"ocid": ocid}, api_key)
    time.sleep(0.22)
    cash_resp = api_get("/character/cashitem-equipment", {"ocid": ocid}, api_key)
    time.sleep(0.22)
    sym_resp = api_get("/character/symbol-equipment", {"ocid": ocid}, api_key)
    time.sleep(0.22)
    hexa_resp = api_get("/character/hexamatrix", {"ocid": ocid}, api_key)
    time.sleep(0.22)
    hexa_stat_resp = api_get("/character/hexamatrix-stat", {"ocid": ocid}, api_key)
    time.sleep(0.22)
    union_resp = api_get("/user/union", {"ocid": ocid}, api_key) or {}
    time.sleep(0.22)
    dojang_resp = api_get("/character/dojang", {"ocid": ocid}, api_key) or {}

    stats = parse_stat_map(stat_resp)
    return {
        "name": basic.get("character_name") or name,
        "ocid": ocid,
        "world": basic.get("world_name") or "",
        "gender": basic.get("character_gender") or "",
        "class": basic.get("character_class") or "",
        "class_level": basic.get("character_class_level") or "",
        "level": int(basic.get("character_level") or 0),
        "exp_rate": basic.get("character_exp_rate") or "0",
        "guild": basic.get("character_guild_name") or "",
        "image": basic.get("character_image") or "",
        "date_create": basic.get("character_date_create") or "",
        "liberation_quest_clear": basic.get("liberation_quest_clear_flag") or "",
        "combat_power": int(float(stats.get("전투력", "0") or 0)),
        "stats": {
            "전투력": stats.get("전투력", "0"),
            "STR": stats.get("STR", "0"),
            "DEX": stats.get("DEX", "0"),
            "INT": stats.get("INT", "0"),
            "LUK": stats.get("LUK", "0"),
            "HP": stats.get("HP", "0"),
            "공격력": stats.get("공격력", "0"),
            "마력": stats.get("마력", "0"),
            "보스 몬스터 데미지": stats.get("보스 몬스터 데미지", "0"),
            "방어율 무시": stats.get("방어율 무시", "0"),
            "크리티컬 확률": stats.get("크리티컬 확률", "0"),
            "크리티컬 데미지": stats.get("크리티컬 데미지", "0"),
            "데미지": stats.get("데미지", "0"),
            "최종 데미지": stats.get("최종 데미지", "0"),
            "버프 지속시간": stats.get("버프 지속시간", "0"),
            "재사용 대기시간 감소 (초)": stats.get("재사용 대기시간 감소 (초)", "0"),
            "아이템 드롭률": stats.get("아이템 드롭률", "0"),
            "메소 획득량": stats.get("메소 획득량", "0"),
            "아케인포스": stats.get("아케인포스", "0"),
            "어센틱포스": stats.get("어센틱포스", "0"),
            "스타포스": stats.get("스타포스", "0"),
        },
        "beauty": compact_beauty(beauty_resp),
        "cash_items": compact_cashitems(cash_resp),
        "equipment": compact_equipment(eq_resp),
        "equipment_preset_no": int((eq_resp or {}).get("preset_no") or 1),
        "equipment_presets": compact_equipment_presets(eq_resp),
        "symbols": compact_symbols(sym_resp),
        "hexa": compact_hexa(hexa_resp, hexa_stat_resp),
        "union": {
            "level": int(union_resp.get("union_level") or 0),
            "grade": union_resp.get("union_grade") or "",
            "artifact_level": int(union_resp.get("union_artifact_level") or 0),
            "artifact_point": int(union_resp.get("union_artifact_point") or 0),
        },
        "dojang_best_floor": int(dojang_resp.get("dojang_best_floor") or 0),
    }


def inject_into_index_html(payload: dict[str, Any]) -> bool:
    if not INDEX_HTML_PATH.exists():
        return False
    html = INDEX_HTML_PATH.read_text(encoding="utf-8")
    pattern = re.compile(
        re.escape(START_MARKER) + r".*?" + re.escape(END_MARKER),
        re.DOTALL,
    )
    if not pattern.search(html):
        return False
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    replacement = f"{START_MARKER}\nconst INITIAL_ROSTER_DATA = {serialized};\n{END_MARKER}"
    updated = pattern.sub(lambda _: replacement, html, count=1)
    INDEX_HTML_PATH.write_text(updated, encoding="utf-8")
    return True


def main() -> int:
    api_key = os.environ.get("NEXON_OPEN_API_KEY_RAW") or os.environ.get("NEXON_OPEN_API_KEY")
    if not api_key:
        print("[ERROR] NEXON_OPEN_API_KEY_RAW 환경변수가 설정되지 않았습니다.", file=sys.stderr)
        return 1

    kst = dt.timezone(dt.timedelta(hours=9))
    synced_at = dt.datetime.now(kst).strftime("%Y-%m-%d %H:%M KST")

    characters_data = []
    for name in CHARACTERS:
        print(f"Fetching {name}...", flush=True)
        data = fetch_character(name, api_key)
        characters_data.append(data)
        cp = data.get("combat_power", 0)
        lv = data.get("level", 0)
        cls = data.get("class", "?")
        print(f"  -> {name}: Lv.{lv} {cls} / 전투력 {cp:,}")

    payload = {
        "synced_at": synced_at,
        "source": "Nexon Open API (open.api.nexon.com)",
        "characters": characters_data,
    }

    ROSTER_PATH.parent.mkdir(parents=True, exist_ok=True)
    ROSTER_PATH.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {ROSTER_PATH}")

    if inject_into_index_html(payload):
        print(f"Injected roster data into {INDEX_HTML_PATH}")
    else:
        print(f"Skipped index.html injection (not found or markers missing)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
