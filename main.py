import asyncio
import datetime
import json
from pathlib import Path
import flet as ft
import flet.canvas as cv

DOMINO_PIPS = {
    0: set(),
    1: {(1, 1)},
    2: {(0, 2), (2, 0)},
    3: {(0, 2), (1, 1), (2, 0)},
    4: {(0, 0), (0, 2), (2, 0), (2, 2)},
    5: {(0, 0), (0, 2), (1, 1), (2, 0), (2, 2)},
    6: {(0, 0), (0, 2), (1, 0), (1, 2), (2, 0), (2, 2)},
}

ORADO_PASAL_LIST = [
    (
        "Pasal 1 — Target Kemenangan Set (101 Poin)",
        "Tim yang lebih dulu mencapai atau melampaui 101 poin dinyatakan memenangkan set berjalan. Format pertandingan menggunakan Best of 3 (menang 2 set) atau Best of 5 (menang 3 set).",
    ),
    (
        "Pasal 2 — Balak Pembuka (0-0 s/d 6-6)",
        "Balak pembuka berurutan mulai dari 0-0 hingga 6-6 dan bergeser otomatis setiap selesai ronde normal. Balak tidak berubah apabila terjadi pelanggaran/penalti.",
    ),
    (
        "Pasal 3 — Perhitungan Batu Beradu (Pengadu vs Lawan Kanan & Kiri)",
        "Pemain pengadu diadu dengan masing-masing lawan kanan dan kiri. Jika menang (lebih kecil dari kedua lawan), tim pengadu mendapat seluruh sisa batu semua pemain. Jika seri (sama dengan lawan terkecil), sisa batu tim penutup diberikan ke tim lawan. Jika kalah (lebih besar dari salah satu lawan), seluruh sisa batu pemain dikali 2 diberikan ke tim lawan.",
    ),
    (
        "Pasal 4 — Kemenangan 7 Balak / 1 Seri Batu Lengkap",
        "Pemain yang mendapatkan 7 Balak atau 1 seri batu lengkap (7 batu satu kepala, misal 0-6 s/d 6-6) langsung mengakhiri ronde dan memenangkan 1 Set berjalan (Apollo tidak berlaku).",
    ),
    (
        "Pasal 5 — Kemenangan Mutlak APOLLO (Otomatis & Manual)",
        "Tim yang mencapai 101 poin atau lebih sementara skor lawan masih 0 otomatis memenangkan 2 set sekaligus (APOLLO), KECUALI pada Ronde 1 (Balak 0-0), kedua tim sudah mendapat poin, atau melalui 7 Balak / Seri 7 Batu.",
    ),
    (
        "Pasal 6 — Pelanggaran, Pass Palsu & Sanksi Wasit (Pasal 14)",
        "2x pelanggaran ringan dalam 1 set = +11 poin ke lawan & 1x pelanggaran berat. Penalti >= 11 poin (+11, +25, +50) dihitung pelanggaran berat. 3x pelanggaran berat = kalah 1 Set. Pass palsu berat = kalah set; Walkover (WO) = kalah pertandingan.",
    ),
    (
        "Pasal 7 — Mode Resmi Turnamen & Pengesahan TTD",
        "Mode Resmi dilengkapi pengatur waktu giliran, Berita Acara layar penuh, tanda tangan digital Wasit & kedua Kapten (terkunci selama laga berjalan dan terbuka setelah laga selesai), serta ekspor PDF A4.",
    ),
]

STAGE_OPTIONS = [
    "PENYISIHAN",
    "32 BESAR",
    "16 BESAR",
    "8 BESAR / PEREMPAT FINAL",
    "SEMI FINAL",
    "PEREBUTAN JUARA 3",
    "FINAL",
]


def main(page: ft.Page):
    page.title = "ORADO Domino 101"
    page.padding = 0
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#060A12"

    state = {
        "ui_profile": "official",
        "match_mode": "2V2",
        "format": "BO3",
        "event_name": "KEJUARAAN DOMINO ORADO",
        "venue_name": "GOR / ARENA UTAMA",
        "table_no": "MEJA 01",
        "stage_name": "PENYISIHAN",
        "team_a": "TIM MERAH",
        "player_a1": "Pemain M1",
        "player_a2": "Pemain M2",
        "team_b": "TIM BIRU",
        "player_b1": "Pemain B1",
        "player_b2": "Pemain B2",
        "score_a": 0,
        "score_b": 0,
        "sets_a": 0,
        "sets_b": 0,
        "set_no": 1,
        "round_no": 1,
        "balak_num": 0,
        "light_foul_a": 0,
        "light_foul_b": 0,
        "heavy_foul_a": 0,
        "heavy_foul_b": 0,
        "active_team": "A",
        "swap_sides": False,
        "x2_mode": False,
        "balak50_mode": False,
        "capsule_open": False,
        "ba_fullscreen_open": False,
        "match_over": False,
        "timer_preset": 30,
        "timer_sec": 30,
        "timer_running": False,
        "warned_10s": False,
        "sound_on": True,
        "daylight": False,
        "spectator_mode": False,
        "casual_wins_a": 0,
        "casual_wins_b": 0,
        "ref_name": "WASIT UTAMA",
        "ref_id": "WST-001",
        "red_name": "KAPTEN MERAH",
        "blue_name": "KAPTEN BIRU",
        "ref_dec": "BELUM SAH",
        "red_dec": "BELUM SAH",
        "blue_dec": "BELUM SAH",
        "ref_ts": "",
        "red_ts": "",
        "blue_ts": "",
        "ref_reason": "",
        "red_reason": "",
        "blue_reason": "",
        "ref_note": "",
        "sig_strokes": {"ref": [], "red": [], "blue": []},
        "status_label": "PERTANDINGAN BERLANGSUNG",
        "last_saved": "",
        "set_summary": [],
        "logs": [],
        "history": [],
        "archive": [],
    }

    layout_cache = {"bars": None, "key": None, "sig_portrait": None, "tools_narrow": None}
    bridge_seq = {"val": 0}
    bridge_queue = []

    def pad(l: float, t: float, r: float, b: float):
        return ft.padding.only(left=l, top=t, right=r, bottom=b)

    def border_all(w: float, col: str):
        return ft.border.all(w, col)

    def format_clock(sec: int) -> str:
        val = max(0, int(sec))
        m = val // 60
        s = val % 60
        return f"{m:02d}:{s:02d}"

    def make_domino_half(dot_size: float = 5, cell_size: float = 23):
        dots = []
        rows = []
        for r in range(3):
            row_ctrls = []
            for c in range(3):
                d = ft.Container(
                    width=dot_size,
                    height=dot_size,
                    border_radius=dot_size,
                    bgcolor="transparent",
                )
                dots.append((r, c, d))
                row_ctrls.append(d)
            rows.append(
                ft.Row(
                    spacing=2,
                    tight=True,
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=row_ctrls,
                )
            )
        half_box = ft.Container(
            width=cell_size,
            height=cell_size,
            alignment=ft.alignment.center,
            content=ft.Column(
                spacing=2,
                tight=True,
                alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=rows,
            ),
        )
        return half_box, dots

    def set_domino_half(dots, val: int):
        active = DOMINO_PIPS.get(val, set())
        pip_color = "#DC2626" if val in (1, 4) else "#0F172A"
        for r, c, d in dots:
            d.bgcolor = pip_color if (r, c) in active else "transparent"

    def make_btn(
        text: str = "",
        on_click=None,
        icon=None,
        bgcolor: str = "#1E293B",
        color: str = "#FFFFFF",
        border_color: str = None,
        border_width: float = 1,
        width: float = None,
        height: float = 34,
        font_size: float = 12,
        icon_size: float = 16,
        radius: float = 9,
        px: float = 10,
        gap: float = 5,
        expand: bool = False,
        tooltip: str = None,
    ):
        ico = ft.Icon(icon, size=icon_size, color=color) if icon is not None else None
        lbl = (
            ft.Text(
                text,
                size=font_size,
                weight=ft.FontWeight.BOLD,
                color=color,
                max_lines=1,
                overflow=ft.TextOverflow.ELLIPSIS,
                text_align=ft.TextAlign.CENTER,
            )
            if text != ""
            else None
        )
        if ico is not None and lbl is not None:
            inner = ft.Row(
                spacing=gap,
                tight=True,
                alignment=ft.MainAxisAlignment.CENTER,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[ico, lbl],
            )
        elif ico is not None:
            inner = ico
        else:
            inner = lbl if lbl is not None else ft.Container()
        box = ft.Container(
            content=inner,
            bgcolor=bgcolor,
            border=border_all(border_width, border_color) if border_color else None,
            border_radius=radius,
            padding=pad(px, 0, px, 0),
            width=width,
            height=height,
            expand=expand,
            alignment=ft.alignment.center,
            on_click=on_click,
            tooltip=tooltip,
            ink=True,
        )
        return box, lbl, ico

    def dialog_title(icon, text: str, color: str = "#F8FAFC"):
        return ft.Row(
            spacing=8,
            tight=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=20, color=color),
                ft.Text(
                    text,
                    size=15.5,
                    weight=ft.FontWeight.BOLD,
                    color=color,
                    max_lines=2,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
            ],
        )

    def load_orado_logo_control():
        logo_src = "icon.png"
        for candidate in ["icon.png", "logo.png", "assets/icon.png", "assets/logo.png"]:
            if Path(candidate).is_file():
                logo_src = Path(candidate).name
                break
        return ft.Image(
            src=logo_src,
            width=32,
            height=32,
            fit=ft.ImageFit.CONTAIN,
            error_content=ft.Text("OR", size=12, weight=ft.FontWeight.W_900, color="#FDE047"),
        )

    def now_wib() -> datetime.datetime:
        wib_tz = datetime.timezone(datetime.timedelta(hours=7))
        return datetime.datetime.now(wib_tz)

    def format_wib_full() -> str:
        return now_wib().strftime("%d/%m/%Y %H:%M:%S WIB")

    def flush_bridge(do_update: bool = False):
        if not bridge_queue:
            return
        batch = list(bridge_queue)
        bridge_queue.clear()
        try:
            page.title = "ORADO_BATCH::" + json.dumps(batch, separators=(",", ":"))
            if do_update:
                page.update()
        except Exception:
            pass

    def send_bridge(cmd: str, data: dict, immediate: bool = False):
        bridge_seq["val"] += 1
        bridge_queue.append({"seq": bridge_seq["val"], "cmd": cmd, "data": data})
        if immediate:
            flush_bridge(do_update=True)

    def trigger_sfx(key: str, immediate: bool = True):
        if state["sound_on"]:
            send_bridge("sfx", {"key": key, "ts": bridge_seq["val"]}, immediate=immediate)

    def trigger_voice(key: str, immediate: bool = True):
        if state["sound_on"]:
            send_bridge(
                "voice",
                {"key": key, "cancel_prev": True, "ts": bridge_seq["val"]},
                immediate=immediate,
            )

    def trigger_fx(fx: str, side: str = "center"):
        send_bridge("visual_fx", {"fx": fx, "side": side})

    def trigger_lightning(side: str = "center"):
        send_bridge("thor_lightning", {"side": side})

    def is_casual() -> bool:
        return state["ui_profile"] == "casual"

    def is_official_running() -> bool:
        if is_casual() or state["match_over"]:
            return False
        return (
            state["score_a"] > 0
            or state["score_b"] > 0
            or state["sets_a"] > 0
            or state["sets_b"] > 0
            or state["set_no"] > 1
            or state["round_no"] > 1
            or len(state["set_summary"]) > 0
            or state["timer_running"]
        )

    def target_sets() -> int:
        return 3 if state["format"] == "BO5" else 2

    def can_trigger_apollo_for(team: str) -> tuple[bool, str]:
        if state["match_over"]:
            return False, "Pertandingan sudah selesai."
        if state["round_no"] <= 1 or state["balak_num"] == 0:
            return False, "Apollo tidak berlaku pada Ronde 1 (Balak 0-0)."
        loser_score = state["score_b"] if team == "A" else state["score_a"]
        if loser_score > 0:
            return False, "Apollo tidak berlaku karena kedua tim sudah mendapat poin."
        return True, ""

    def visual_side_for_team(team: str) -> str:
        if team == "A":
            return "right" if state["swap_sides"] else "left"
        return "left" if state["swap_sides"] else "right"

    def show_snack(msg: str):
        sb = ft.SnackBar(
            content=ft.Text(msg, color="#FFFFFF", size=12, weight=ft.FontWeight.BOLD),
            bgcolor="#1E293B",
            duration=2400,
        )
        if hasattr(page, "open"):
            page.open(sb)
        else:
            page.snack_bar = sb
            sb.open = True
            page.update()

    def open_dlg(dlg: ft.AlertDialog):
        if hasattr(page, "open"):
            page.open(dlg)
        else:
            page.dialog = dlg
            dlg.open = True
            page.update()

    def close_dlg(dlg: ft.AlertDialog):
        if hasattr(page, "close"):
            page.close(dlg)
        else:
            dlg.open = False
            page.update()

    def confirm_critical_action(
        title: str,
        description: str,
        confirm_label: str,
        on_confirm,
        accent_color: str = "#10B981",
    ):
        trigger_sfx("click")
        dlg_c = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.WARNING_AMBER_ROUNDED, title, "#F59E0B"),
            content=ft.Text(description, size=12.5, color="#E2E8F0"),
            actions=[
                make_btn("Batal", lambda _: close_dlg(dlg_c), bgcolor="#1E293B", border_color="#334155", width=86, height=36)[0],
                make_btn(
                    confirm_label,
                    lambda _: (close_dlg(dlg_c), on_confirm()),
                    icon=ft.Icons.CHECK,
                    bgcolor=accent_color,
                    color="#FFFFFF",
                    width=165,
                    height=36,
                )[0],
            ],
        )
        open_dlg(dlg_c)

    def add_log(msg: str):
        stamp = now_wib().strftime("%H:%M:%S")
        state["logs"].insert(0, f"[{stamp}] {msg}")
        if len(state["logs"]) > 120:
            state["logs"] = state["logs"][:120]

    def save_snapshot(desc: str):
        snap = {
            "desc": desc,
            "score_a": state["score_a"],
            "score_b": state["score_b"],
            "sets_a": state["sets_a"],
            "sets_b": state["sets_b"],
            "set_no": state["set_no"],
            "round_no": state["round_no"],
            "balak_num": state["balak_num"],
            "light_foul_a": state["light_foul_a"],
            "light_foul_b": state["light_foul_b"],
            "heavy_foul_a": state["heavy_foul_a"],
            "heavy_foul_b": state["heavy_foul_b"],
            "active_team": state["active_team"],
            "x2_mode": state["x2_mode"],
            "balak50_mode": state["balak50_mode"],
            "match_over": state["match_over"],
            "status_label": state["status_label"],
            "casual_wins_a": state["casual_wins_a"],
            "casual_wins_b": state["casual_wins_b"],
            "set_summary": list(state["set_summary"]),
            "logs": list(state["logs"]),
        }
        state["history"].append(snap)
        if len(state["history"]) > 30:
            state["history"] = state["history"][-30:]

    def build_autosave_snapshot() -> dict:
        return {
            "ui_profile": state["ui_profile"],
            "match_mode": state["match_mode"],
            "format": state["format"],
            "event_name": state["event_name"],
            "venue_name": state["venue_name"],
            "table_no": state["table_no"],
            "stage_name": state["stage_name"],
            "babak": state["stage_name"],
            "meja": state["table_no"],
            "format_bo": state["format"],
            "team_a": state["team_a"],
            "player_a1": state["player_a1"],
            "player_a2": state["player_a2"],
            "team_b": state["team_b"],
            "player_b1": state["player_b1"],
            "player_b2": state["player_b2"],
            "team_a_name": state["team_a"],
            "team_b_name": state["team_b"],
            "team_a_players": f"{state['player_a1']} & {state['player_a2']}" if state["match_mode"] == "2V2" else state["player_a1"],
            "team_b_players": f"{state['player_b1']} & {state['player_b2']}" if state["match_mode"] == "2V2" else state["player_b1"],
            "score_a": state["score_a"],
            "score_b": state["score_b"],
            "sets_a": state["sets_a"],
            "sets_b": state["sets_b"],
            "set_a": state["sets_a"],
            "set_b": state["sets_b"],
            "set_no": state["set_no"],
            "round_no": state["round_no"],
            "round": state["round_no"],
            "balak_num": state["balak_num"],
            "balak_label": f"{state['balak_num']}-{state['balak_num']}",
            "match_over": state["match_over"],
            "status_label": state["status_label"],
            "last_saved": state["last_saved"],
            "ref_name": state["ref_name"],
            "ref_id": state["ref_id"],
            "ref_dec": state["ref_dec"],
            "ref_ts": state["ref_ts"],
            "red_name": state["red_name"],
            "red_dec": state["red_dec"],
            "red_ts": state["red_ts"],
            "blue_name": state["blue_name"],
            "blue_dec": state["blue_dec"],
            "blue_ts": state["blue_ts"],
            "ref_reason": state["ref_reason"],
            "red_reason": state["red_reason"],
            "blue_reason": state["blue_reason"],
            "ref_note": state["ref_note"],
            "sig_strokes": state["sig_strokes"],
            "set_summary": list(state["set_summary"]),
            "logs": list(state["logs"][:40]),
            "timestamp": format_wib_full(),
        }

    def persist_state():
        state["last_saved"] = now_wib().strftime("%H:%M:%S")
        send_bridge("autosave_state", {"state": build_autosave_snapshot()})

    def build_report_payload() -> dict:
        return {
            "event_name": state["event_name"],
            "venue_name": state["venue_name"],
            "table_no": state["table_no"],
            "stage_name": state["stage_name"],
            "match_mode": state["match_mode"],
            "format": state["format"],
            "timestamp": format_wib_full(),
            "team_a": state["team_a"],
            "player_a1": state["player_a1"],
            "player_a2": state["player_a2"],
            "sets_a": state["sets_a"],
            "score_a": state["score_a"],
            "team_b": state["team_b"],
            "player_b1": state["player_b1"],
            "player_b2": state["player_b2"],
            "sets_b": state["sets_b"],
            "score_b": state["score_b"],
            "status_label": state["status_label"],
            "ref_note": state["ref_note"],
            "ref_name": state["ref_name"],
            "ref_id": state["ref_id"],
            "ref_dec": state["ref_dec"],
            "ref_ts": state["ref_ts"],
            "red_name": state["red_name"],
            "red_dec": state["red_dec"],
            "red_ts": state["red_ts"],
            "blue_name": state["blue_name"],
            "blue_dec": state["blue_dec"],
            "blue_ts": state["blue_ts"],
            "ref_reason": state["ref_reason"],
            "red_reason": state["red_reason"],
            "blue_reason": state["blue_reason"],
            "sig_strokes": state["sig_strokes"],
            "set_summary": list(state["set_summary"]),
            "logs": list(state["logs"]),
        }

    def open_stage_dialog(e=None):
        if is_casual():
            return
        trigger_sfx("click")

        def pick_stage(st_name: str):
            state["stage_name"] = st_name
            trigger_sfx("beep")
            add_log(f"Babak diubah ke: {st_name}")
            close_dlg(dlg_st)
            persist_state()
            refresh_ui()
            show_snack(f"Babak aktif: {st_name}")

        rows = []
        for st in STAGE_OPTIONS:
            is_cur = state["stage_name"].upper() == st
            rows.append(
                ft.Container(
                    on_click=lambda _, s=st: pick_stage(s),
                    ink=True,
                    height=40,
                    border_radius=10,
                    bgcolor="#10B981" if is_cur else "#18FFFFFF",
                    border=border_all(1, "#10B981" if is_cur else "#26FFFFFF"),
                    padding=pad(12, 0, 12, 0),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Text(
                                st,
                                size=12.5,
                                weight=ft.FontWeight.BOLD,
                                color="#052E16" if is_cur else "#F8FAFC",
                            ),
                            ft.Text(
                                "AKTIF" if is_cur else "",
                                size=10,
                                weight=ft.FontWeight.W_900,
                                color="#052E16",
                            ),
                        ],
                    ),
                )
            )

        dlg_st = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.FLAG, "Pilih Babak Pertandingan", "#F8FAFC"),
            content=ft.Column(rows, tight=True, spacing=6, width=320, scroll=ft.ScrollMode.AUTO),
            actions=[make_btn("Tutup", lambda _: close_dlg(dlg_st), bgcolor="#1E293B", border_color="#334155", width=90, height=36)[0]],
        )
        open_dlg(dlg_st)

    def record_match_completion(winner_team: str, reason_label: str):
        w_name = state["team_a"] if winner_team == "A" else state["team_b"]
        side = visual_side_for_team(winner_team)
        state["match_over"] = True
        state["timer_running"] = False
        state["capsule_open"] = False
        state["status_label"] = f"DIMENANGKAN {w_name} ({reason_label})"
        if is_casual():
            if winner_team == "A":
                state["casual_wins_a"] += 1
            else:
                state["casual_wins_b"] += 1

        trigger_sfx("sfx_apollo", immediate=False)
        trigger_voice("apollo" if "APOLLO" in reason_label.upper() else "menang_laga", immediate=True)
        trigger_fx("apollo_pillar", side)
        trigger_lightning(side)
        add_log(f"PERTANDINGAN SELESAI: {w_name} MENANG ({reason_label})")

        acts = [
            make_btn("Tutup", lambda _: close_dlg(dlg_win), bgcolor="#1E293B", border_color="#334155", width=84, height=36)[0],
        ]
        if not is_casual():
            acts.append(
                make_btn(
                    "Buka TTD Resmi",
                    lambda _: (close_dlg(dlg_win), open_berita_acara_fullscreen()),
                    icon=ft.Icons.DRAW,
                    bgcolor="#18FFFFFF",
                    color="#F8FAFC",
                    border_color="#33FFFFFF",
                    height=36,
                    px=12,
                )[0]
            )
        acts.append(
            make_btn(
                "Laga Baru",
                lambda _: (close_dlg(dlg_win), open_new_match_dialog()),
                icon=ft.Icons.ADD,
                bgcolor="#10B981",
                color="#052E16",
                height=36,
                px=12,
            )[0]
        )

        dlg_win = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.EMOJI_EVENTS, "PERTANDINGAN SELESAI", "#F59E0B"),
            content=ft.Column(
                tight=True,
                spacing=6,
                controls=[
                    ft.Text(f"Pemenang: {w_name}", size=16, weight=ft.FontWeight.BOLD, color="#10B981"),
                    ft.Text(f"Keterangan: {reason_label}", size=12.5, color="#E2E8F0"),
                    ft.Text(
                        f"Skor Akhir Set: {state['team_a']} ({state['sets_a']}) - ({state['sets_b']}) {state['team_b']}",
                        size=12.5,
                        weight=ft.FontWeight.BOLD,
                        color="#94A3B8",
                    ),
                ],
            ),
            actions=acts,
        )
        open_dlg(dlg_win)

    def finish_set(
        winner_team: str,
        reason_label: str,
        force_match_win: bool = False,
        allow_apollo: bool = True,
        completed_round: int = None,
        advance_balak: bool = True,
    ):
        w_name = state["team_a"] if winner_team == "A" else state["team_b"]
        winner_score = state["score_a"] if winner_team == "A" else state["score_b"]
        loser_score = state["score_b"] if winner_team == "A" else state["score_a"]
        side = visual_side_for_team(winner_team)
        rnd_chk = completed_round if completed_round is not None else state["round_no"]

        is_auto_apollo = (
            allow_apollo
            and (rnd_chk > 1)
            and (loser_score == 0)
            and (winner_score >= 101)
            and ("WALKOVER" not in reason_label.upper())
            and ("PASS PALSU BERAT" not in reason_label.upper())
        )

        if is_auto_apollo:
            if winner_team == "A":
                state["sets_a"] = max(state["sets_a"] + 2, 2)
            else:
                state["sets_b"] = max(state["sets_b"] + 2, 2)

            apollo_reason = f"APOLLO OTOMATIS • {reason_label} (Lawan 0 Poin)"
            state["set_summary"].append(
                f"Set {state['set_no']} (Balak {state['balak_num']}-{state['balak_num']}): "
                f"{state['team_a']} ({state['score_a']}) vs {state['team_b']} ({state['score_b']}) — {w_name} [{apollo_reason}]"
            )
            add_log(f"APOLLO OTOMATIS! {w_name} menang mutlak 2 set langsung ({state['score_a']} - {state['score_b']})")
            record_match_completion(winner_team, apollo_reason)
            return

        if winner_team == "A":
            state["sets_a"] += 1
        else:
            state["sets_b"] += 1

        extra_note = ""
        if loser_score == 0 and rnd_chk == 1 and allow_apollo:
            extra_note = " • Ronde 1/Balak 0: Non-Apollo (1 Set)"

        state["set_summary"].append(
            f"Set {state['set_no']} (Balak {state['balak_num']}-{state['balak_num']}): "
            f"{state['team_a']} ({state['score_a']}) vs {state['team_b']} ({state['score_b']}) — {w_name} [{reason_label}{extra_note}]"
        )
        add_log(f"SET {state['set_no']} SELESAI: {w_name} menang ({reason_label}{extra_note})")

        if force_match_win or state["sets_a"] >= target_sets() or state["sets_b"] >= target_sets():
            record_match_completion(winner_team, reason_label)
            return

        state["set_no"] += 1
        state["round_no"] = 1
        state["score_a"] = 0
        state["score_b"] = 0
        state["x2_mode"] = False
        state["balak50_mode"] = False
        state["capsule_open"] = False
        state["balak_num"] = 0
        state["light_foul_a"] = 0
        state["light_foul_b"] = 0
        state["heavy_foul_a"] = 0
        state["heavy_foul_b"] = 0

        trigger_sfx("sfx_big_score", immediate=False)
        trigger_voice(f"menang_set_balak_{state['balak_num']}", immediate=True)
        trigger_lightning(side)
        show_snack(
            f"{w_name} menang Set {state['set_no'] - 1}{extra_note}. "
            f"Mulai Set {state['set_no']} • Balak {state['balak_num']}-{state['balak_num']}"
        )

    def apply_points(
        team: str,
        base_pts: int,
        label: str,
        ignore_modifiers: bool = False,
        advance_round: bool = True,
        auto_close_capsule: bool = True,
        instant_win_set: bool = False,
        allow_apollo: bool = True,
    ):
        if state["match_over"]:
            show_snack("Pertandingan sudah selesai. Buka Menu lalu pilih Laga Baru.")
            return

        tname = state["team_a"] if team == "A" else state["team_b"]
        side = visual_side_for_team(team)
        completed_round = state["round_no"]
        save_snapshot(f"{tname} {label}")

        pts = base_pts
        mod_tags = []
        if not ignore_modifiers:
            if state["x2_mode"]:
                pts *= 2
                mod_tags.append("2x")
            if state["balak50_mode"]:
                pts += 50
                mod_tags.append("+50 Balak")

        state["x2_mode"] = False
        state["balak50_mode"] = False
        if auto_close_capsule:
            state["capsule_open"] = False

        prev_score = state["score_a"] if team == "A" else state["score_b"]
        new_score = prev_score + pts
        if team == "A":
            state["score_a"] = new_score
        else:
            state["score_b"] = new_score

        if advance_round:
            state["round_no"] += 1

        tag_str = f" [{' + '.join(mod_tags)}]" if mod_tags else ""
        add_log(f"{tname} +{pts} poin ({label}{tag_str}) -> Skor {state['score_a']} - {state['score_b']}")

        if instant_win_set or new_score >= 101:
            finish_set(
                team,
                label if instant_win_set else f"MENCAPAI {new_score} POIN",
                allow_apollo=allow_apollo,
                completed_round=completed_round,
                advance_balak=advance_round,
            )
        else:
            if advance_round:
                state["balak_num"] = (state["balak_num"] + 1) % 7
            if pts >= 25:
                trigger_sfx("sfx_big_score", immediate=False)
                trigger_voice("skor_besar", immediate=True)
                trigger_fx("big_score", side)
            else:
                trigger_sfx("sfx_score_pop", immediate=True)
            if prev_score < 85 <= new_score:
                trigger_voice("kritis", immediate=True)
                trigger_fx("critical_embers", side)

        persist_state()
        refresh_ui()

    def _reset_match_state_only():
        state["score_a"] = 0
        state["score_b"] = 0
        state["sets_a"] = 0
        state["sets_b"] = 0
        state["set_no"] = 1
        state["round_no"] = 1
        state["balak_num"] = 0
        state["light_foul_a"] = 0
        state["light_foul_b"] = 0
        state["heavy_foul_a"] = 0
        state["heavy_foul_b"] = 0
        state["active_team"] = "A"
        state["x2_mode"] = False
        state["balak50_mode"] = False
        state["capsule_open"] = False
        state["ba_fullscreen_open"] = False
        state["match_over"] = False
        state["timer_running"] = False
        state["timer_sec"] = state["timer_preset"]
        state["warned_10s"] = False
        state["ref_dec"] = "BELUM SAH"
        state["red_dec"] = "BELUM SAH"
        state["blue_dec"] = "BELUM SAH"
        state["ref_ts"] = ""
        state["red_ts"] = ""
        state["blue_ts"] = ""
        state["ref_note"] = ""
        state["sig_strokes"] = {"ref": [], "red": [], "blue": []}
        state["status_label"] = "PERTANDINGAN BERLANGSUNG"
        state["set_summary"] = []
        state["logs"] = []
        state["history"] = []
        send_bridge("clear_sigs", {})

    def reset_casual_session(e=None):
        state["casual_wins_a"] = 0
        state["casual_wins_b"] = 0
        trigger_sfx("click")
        add_log("Rekap sesi santai di-reset ke 0-0")
        persist_state()
        refresh_ui()
        show_snack("Rekap kemenangan sesi santai di-reset.")

    def archive_current_match(ask_confirm: bool = True):
        def _do_archive():
            state["archive"].insert(0, build_report_payload())
            trigger_sfx("beep")
            add_log("Pertandingan disimpan ke Arsip Resmi.")
            persist_state()
            refresh_ui()
            show_snack("Pertandingan tersimpan di Arsip Resmi.")

        if ask_confirm:
            confirm_critical_action(
                title="Sahkan & Arsipkan Pertandingan",
                description="Simpan hasil pertandingan saat ini ke dalam daftar Arsip Resmi?",
                confirm_label="Ya, Arsipkan",
                on_confirm=_do_archive,
                accent_color="#10B981",
            )
        else:
            _do_archive()

    def open_new_match_dialog(e=None):
        trigger_sfx("click")
        has_progress = (
            state["score_a"] > 0
            or state["score_b"] > 0
            or state["sets_a"] > 0
            or state["sets_b"] > 0
            or len(state["set_summary"]) > 0
        )

        def start_fresh(archive_first: bool):
            if archive_first and not is_casual():
                state["archive"].insert(0, build_report_payload())
            _reset_match_state_only()
            trigger_sfx("beep")
            add_log("LAGA BARU DIMULAI (0-0 • Balak 0-0)")
            persist_state()
            refresh_ui()
            show_snack("Laga baru dimulai. Skor & Balak kembali ke 0-0.")

        acts = [make_btn("Batal", lambda _: close_dlg(dlg_nm), bgcolor="#1E293B", border_color="#334155", width=84, height=36)[0]]
        if has_progress and not is_casual():
            acts.append(
                make_btn(
                    "Arsipkan & Baru",
                    lambda _: (close_dlg(dlg_nm), start_fresh(True)),
                    icon=ft.Icons.FOLDER,
                    bgcolor="#18FFFFFF",
                    border_color="#33FFFFFF",
                    height=36,
                    px=12,
                )[0]
            )
        acts.append(
            make_btn(
                "Mulai Baru (0-0)",
                lambda _: (close_dlg(dlg_nm), start_fresh(False)),
                icon=ft.Icons.ADD,
                bgcolor="#10B981",
                color="#052E16",
                height=36,
                px=12,
            )[0]
        )

        dlg_nm = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.ADD_BOX, "Mulai Pertandingan Baru", "#F8FAFC"),
            content=ft.Text(
                "Skor poin, perolehan set, dan balak pembuka akan diatur ulang ke awal (0-0). Nama tim dan pengaturan turnamen tetap dipertahankan.",
                size=12.5,
                color="#CBD5E1",
            ),
            actions=acts,
        )
        open_dlg(dlg_nm)

    def open_timeout_violation_dialog():
        if state["match_over"]:
            return
        offender = state["active_team"]
        beneficiary = "B" if offender == "A" else "A"
        off_name = state["team_a"] if offender == "A" else state["team_b"]
        ben_name = state["team_b"] if offender == "A" else state["team_a"]

        def apply_timeout_pts(pts: int, lbl: str):
            close_dlg(dlg_to)
            state["timer_sec"] = state["timer_preset"]
            state["warned_10s"] = False
            trigger_fx("penalty_transfer", visual_side_for_team(beneficiary))
            apply_points(
                beneficiary,
                pts,
                f"WAKTU HABIS {lbl} ({off_name})",
                ignore_modifiers=True,
                advance_round=False,
                auto_close_capsule=False,
            )

        def dismiss_no_violation(_):
            close_dlg(dlg_to)
            state["timer_sec"] = state["timer_preset"]
            state["warned_10s"] = False
            add_log(f"WAKTU HABIS ({off_name}): Wasit memutuskan bukan pelanggaran.")
            persist_state()
            refresh_ui()
            show_snack("Bukan pelanggaran. Timer siap digunakan kembali.")

        penalty_row = ft.Row(
            spacing=6,
            controls=[
                make_btn("+11 Poin", lambda _: apply_timeout_pts(11, "+11"), bgcolor="#18FFFFFF", border_color="#33FFFFFF", expand=True, height=40)[0],
                make_btn("+25 Poin", lambda _: apply_timeout_pts(25, "+25"), bgcolor="#18FFFFFF", border_color="#33FFFFFF", expand=True, height=40)[0],
                make_btn("+50 Poin", lambda _: apply_timeout_pts(50, "+50"), bgcolor="#18FFFFFF", border_color="#33FFFFFF", expand=True, height=40)[0],
            ],
        )

        dlg_to = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.TIMER_OFF, "WAKTU HABIS! Pelanggaran?", "#F59E0B"),
            content=ft.Column(
                tight=True,
                spacing=8,
                width=360,
                controls=[
                    ft.Text(
                        f"Waktu giliran {off_name} telah menyentuh 00:00.\n"
                        f"Apakah wasit menyatakan ini sebagai PELANGGARAN?",
                        size=13,
                        color="#E2E8F0",
                    ),
                    ft.Container(
                        padding=10,
                        border_radius=10,
                        bgcolor="#0B1120",
                        border=border_all(1, "#26FFFFFF"),
                        content=ft.Text(
                            f"Jika YA, pilih poin penalti untuk lawan ({ben_name}). Posisi balak tidak bergeser.",
                            size=11.5,
                            weight=ft.FontWeight.W_600,
                            color="#CBD5E1",
                        ),
                    ),
                    penalty_row,
                ],
            ),
            actions=[
                make_btn(
                    "Tidak (Bukan Pelanggaran)",
                    dismiss_no_violation,
                    bgcolor="#1E293B",
                    border_color="#334155",
                    color="#E2E8F0",
                    height=38,
                    px=14,
                )[0],
            ],
        )
        open_dlg(dlg_to)

    def open_beradu_dialog(e=None):
        if state["match_over"]:
            show_snack("Pertandingan sudah selesai.")
            return
        trigger_sfx("sfx_beradu", immediate=False)
        trigger_voice("beradu", immediate=True)

        is_2v2 = state["match_mode"] == "2V2"
        default_caller = "A1" if state["active_team"] == "A" else "B1"
        caller_sel = {"val": default_caller}

        caller_keys = ["A1", "A2", "B1", "B2"] if is_2v2 else ["A1", "B1"]
        caller_names = {
            "A1": state["player_a1"],
            "A2": state["player_a2"],
            "B1": state["player_b1"],
            "B2": state["player_b2"],
        }
        caller_teams = {"A1": "A", "A2": "A", "B1": "B", "B2": "B"}

        caller_pills = {}
        for ck in caller_keys:
            short_lbl = f"{caller_names[ck]} ({'Merah' if caller_teams[ck] == 'A' else 'Biru'})"
            b, l, _ = make_btn(short_lbl, None, bgcolor="#1E293B", color="#CBD5E1", border_color="#334155", expand=True, height=36, font_size=11.5)
            caller_pills[ck] = (b, l)

        if is_2v2:
            caller_selector_ui = ft.Column(
                spacing=5,
                tight=True,
                controls=[
                    ft.Row([caller_pills["A1"][0], caller_pills["A2"][0]], spacing=6),
                    ft.Row([caller_pills["B1"][0], caller_pills["B2"][0]], spacing=6),
                ],
            )
        else:
            caller_selector_ui = ft.Row([caller_pills["A1"][0], caller_pills["B1"][0]], spacing=6)

        a1_tf = ft.TextField(label=f"Mata {state['player_a1']}", hint_text="0", value="", keyboard_type=ft.KeyboardType.NUMBER, expand=True, dense=True)
        a2_tf = ft.TextField(label=f"Mata {state['player_a2']}", hint_text="0", value="", keyboard_type=ft.KeyboardType.NUMBER, expand=True, dense=True, visible=is_2v2)
        b1_tf = ft.TextField(label=f"Mata {state['player_b1']}", hint_text="0", value="", keyboard_type=ft.KeyboardType.NUMBER, expand=True, dense=True)
        b2_tf = ft.TextField(label=f"Mata {state['player_b2']}", hint_text="0", value="", keyboard_type=ft.KeyboardType.NUMBER, expand=True, dense=True, visible=is_2v2)

        matchup_info_lbl = ft.Text("", size=11.5, weight=ft.FontWeight.BOLD, color="#38BDF8")
        preview_lbl = ft.Text(
            "Masukkan sisa mata kartu tiap pemain untuk melihat hasil Batu Beradu.",
            size=12,
            weight=ft.FontWeight.BOLD,
            color="#94A3B8",
        )

        def parse_pip(tf: ft.TextField):
            raw = (tf.value or "").strip()
            if raw == "":
                return 0, False
            v = int(raw)
            if v < 0:
                raise ValueError
            return v, True

        def eval_beradu():
            try:
                v_a1, has_a1 = parse_pip(a1_tf)
                v_a2, has_a2 = parse_pip(a2_tf) if is_2v2 else (0, False)
                v_b1, has_b1 = parse_pip(b1_tf)
                v_b2, has_b2 = parse_pip(b2_tf) if is_2v2 else (0, False)
            except ValueError:
                return "INVALID"

            any_input = has_a1 or has_a2 or has_b1 or has_b2
            ck = caller_sel["val"]
            c_team = caller_teams[ck]
            o_team = "B" if c_team == "A" else "A"
            c_name = caller_names[ck]

            pips_map = {"A1": v_a1, "A2": v_a2, "B1": v_b1, "B2": v_b2}
            p_pengadu = pips_map[ck]

            if c_team == "A":
                p_tim_penutup = v_a1 + v_a2
                opp_keys = ["B1", "B2"] if is_2v2 else ["B1"]
            else:
                p_tim_penutup = v_b1 + v_b2
                opp_keys = ["A1", "A2"] if is_2v2 else ["A1"]

            opp_vals = [pips_map[ok] for ok in opp_keys]
            opp_desc = " & ".join(f"{caller_names[ok]} ({pips_map[ok]})" for ok in opp_keys)
            min_opp = min(opp_vals)
            semua_batu = v_a1 + v_a2 + v_b1 + v_b2

            matchup_info_lbl.value = (
                f"Aduan: {c_name} ({p_pengadu} mata)  VS  {opp_desc}\n"
                f"Total Semua Batu: {semua_batu}  |  Sisa Batu Tim Penutup: {p_tim_penutup}"
            )

            if not any_input or (semua_batu == 0):
                return "EMPTY"

            if p_pengadu < min_opp:
                desc_txt = (
                    f"BERADU MENANG ({c_name} {p_pengadu} < {opp_desc} -> "
                    f"Semua Batu Pemain = +{semua_batu} Poin)"
                )
                return (c_team, semua_batu, desc_txt, "beradu_menang")

            if p_pengadu == min_opp:
                desc_txt = (
                    f"BERADU SERI ({c_name} {p_pengadu} = {opp_desc} -> "
                    f"Sisa Batu Tim Penutup = +{p_tim_penutup} Poin ke Lawan)"
                )
                return (o_team, p_tim_penutup, desc_txt, "beradu_seri")

            total_kalah = semua_batu * 2
            desc_txt = (
                f"BERADU KALAH ({c_name} {p_pengadu} > {opp_desc} -> "
                f"Seluruh Sisa Batu {semua_batu} x 2 = +{total_kalah} Poin ke Lawan)"
            )
            return (o_team, total_kalah, desc_txt, "beradu_kalah")

        def refresh_beradu_preview(_=None):
            res = eval_beradu()
            if res == "INVALID":
                preview_lbl.value = "Angka sisa mata tidak valid (gunakan angka bulat >= 0)."
                preview_lbl.color = "#F87171"
            elif res == "EMPTY":
                preview_lbl.value = "Masukkan sisa mata kartu tiap pemain untuk menghitung hasil."
                preview_lbl.color = "#94A3B8"
            else:
                win_t, gain_pts, desc_txt, _ = res
                wname = state["team_a"] if win_t == "A" else state["team_b"]
                preview_lbl.value = f"{wname} +{gain_pts} Poin\n{desc_txt}"
                preview_lbl.color = "#10B981"
            page.update()

        def sync_caller_ui(ck: str):
            caller_sel["val"] = ck
            c_team = caller_teams[ck]
            for k, (b, l) in caller_pills.items():
                if k == ck:
                    b.bgcolor = "#DC2626" if caller_teams[k] == "A" else "#2563EB"
                    l.color = "#FFFFFF"
                else:
                    b.bgcolor = "#1E293B"
                    l.color = "#CBD5E1"

            a1_tf.label = f"{'PENGADU: ' if ck == 'A1' else ('Rekan: ' if c_team == 'A' else 'Lawan: ')}{state['player_a1']}"
            a2_tf.label = f"{'PENGADU: ' if ck == 'A2' else ('Rekan: ' if c_team == 'A' else 'Lawan: ')}{state['player_a2']}"
            b1_tf.label = f"{'PENGADU: ' if ck == 'B1' else ('Rekan: ' if c_team == 'B' else 'Lawan: ')}{state['player_b1']}"
            b2_tf.label = f"{'PENGADU: ' if ck == 'B2' else ('Rekan: ' if c_team == 'B' else 'Lawan: ')}{state['player_b2']}"
            refresh_beradu_preview()

        for ck, (b, _) in caller_pills.items():
            b.on_click = lambda _, k=ck: sync_caller_ui(k)
        for tf_item in (a1_tf, a2_tf, b1_tf, b2_tf):
            tf_item.on_change = refresh_beradu_preview
        sync_caller_ui(caller_sel["val"])

        def commit_beradu(_):
            res = eval_beradu()
            if res == "INVALID":
                show_snack("Angka sisa mata tidak valid.")
                return
            if res == "EMPTY":
                show_snack("Isi sisa mata kartu pemain terlebih dahulu.")
                return
            win_t, gain_pts, desc_txt, vkey = res
            close_dlg(dlg_b)
            trigger_voice(vkey, immediate=True)
            if gain_pts > 0:
                apply_points(win_t, gain_pts, desc_txt, ignore_modifiers=True)
            else:
                save_snapshot("BATU BERADU (+0)")
                state["round_no"] += 1
                state["balak_num"] = (state["balak_num"] + 1) % 7
                add_log(f"BATU BERADU: {desc_txt} (+0 poin)")
                persist_state()
                refresh_ui()

        dlg_b = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.COMPARE_ARROWS, "Hitung Batu Beradu ORADO", "#F8FAFC"),
            content=ft.Column(
                tight=True,
                spacing=8,
                width=400,
                controls=[
                    ft.Text("1. Pilih Pemain Pengadu / Penutup (vs Lawan Kanan & Kiri):", size=11.5, color="#CBD5E1"),
                    caller_selector_ui,
                    ft.Text(f"2. Sisa Mata {state['team_a']}:", size=11.5, weight=ft.FontWeight.BOLD, color="#FCA5A5"),
                    ft.Row([a1_tf, a2_tf], spacing=6),
                    ft.Text(f"3. Sisa Mata {state['team_b']}:", size=11.5, weight=ft.FontWeight.BOLD, color="#93C5FD"),
                    ft.Row([b1_tf, b2_tf], spacing=6),
                    matchup_info_lbl,
                    ft.Container(
                        padding=10,
                        border_radius=10,
                        bgcolor="#0B1120",
                        border=border_all(1, "#26FFFFFF"),
                        content=preview_lbl,
                    ),
                ],
            ),
            actions=[
                make_btn("Batal", lambda _: close_dlg(dlg_b), bgcolor="#1E293B", border_color="#334155", width=85, height=36)[0],
                make_btn("Terapkan Poin", commit_beradu, icon=ft.Icons.CHECK, bgcolor="#10B981", color="#052E16", height=36, px=12)[0],
            ],
        )
        open_dlg(dlg_b)

    def open_kalkulator_dialog(e=None):
        trigger_sfx("click")
        acc = {"val": 0}
        total_txt = ft.Text("Total Hitungan: 0 Poin", size=18, weight=ft.FontWeight.W_900, color="#10B981")

        def add_val(v: int):
            acc["val"] = max(0, acc["val"] + v)
            total_txt.value = f"Total Hitungan: {acc['val']} Poin"
            trigger_sfx("click")
            page.update()

        def clear_val(_):
            acc["val"] = 0
            total_txt.value = "Total Hitungan: 0 Poin"
            trigger_sfx("click")
            page.update()

        rows = []
        for start in (1, 5, 9):
            btns = [
                make_btn(f"+{n}", lambda _, x=n: add_val(x), bgcolor="#18FFFFFF", border_color="#26FFFFFF", expand=True, height=38)[0]
                for n in range(start, start + 4)
            ]
            rows.append(ft.Row(btns, spacing=6))

        def apply_calc(_):
            if acc["val"] <= 0:
                show_snack("Total hitungan masih 0.")
                return
            v = acc["val"]
            close_dlg(dlg_k)
            apply_points(state["active_team"], v, f"KALKULATOR (+{v})")

        active_name = state["team_a"] if state["active_team"] == "A" else state["team_b"]
        dlg_k = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.CALCULATE, f"Kalkulator Sisa Kartu ({active_name})", "#F8FAFC"),
            content=ft.Column(
                tight=True,
                spacing=7,
                width=340,
                controls=[
                    ft.Container(
                        padding=10,
                        border_radius=10,
                        bgcolor="#0B1120",
                        border=border_all(1, "#26FFFFFF"),
                        alignment=ft.alignment.center,
                        content=total_txt,
                    ),
                    *rows,
                    ft.Row(
                        spacing=6,
                        controls=[
                            make_btn("Reset 0", clear_val, icon=ft.Icons.REFRESH, bgcolor="#18FFFFFF", color="#F87171", border_color="#26FFFFFF", expand=True, height=36)[0],
                            make_btn("+25", lambda _: add_val(25), bgcolor="#18FFFFFF", color="#E2E8F0", border_color="#26FFFFFF", expand=True, height=36)[0],
                            make_btn("+50", lambda _: add_val(50), bgcolor="#18FFFFFF", color="#E2E8F0", border_color="#26FFFFFF", expand=True, height=36)[0],
                        ],
                    ),
                ],
            ),
            actions=[
                make_btn("Tutup", lambda _: close_dlg(dlg_k), bgcolor="#1E293B", border_color="#334155", width=85, height=36)[0],
                make_btn("Masukkan Poin", apply_calc, icon=ft.Icons.CHECK, bgcolor="#10B981", color="#052E16", height=36, px=12)[0],
            ],
        )
        open_dlg(dlg_k)

    def open_balak_dialog(e=None):
        trigger_sfx("click")

        def pick_balak(b: int):
            state["balak_num"] = b
            trigger_sfx("beep", immediate=False)
            trigger_voice(f"balak_{b}", immediate=True)
            add_log(f"Balak pembuka Ronde {state['round_no']} diatur ke {b}-{b}")
            close_dlg(dlg)
            persist_state()
            refresh_ui()

        tile_rows = []
        for i in range(0, 7):
            hl, dl = make_domino_half(dot_size=4, cell_size=18)
            hr, dr = make_domino_half(dot_size=4, cell_size=18)
            set_domino_half(dl, i)
            set_domino_half(dr, i)
            mini_tile = ft.Container(
                bgcolor="#F8FAFC",
                border=border_all(1, "#64748B"),
                border_radius=4,
                padding=pad(3, 1, 3, 1),
                content=ft.Row(
                    spacing=3,
                    tight=True,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[hl, ft.Container(width=1, height=16, bgcolor="#64748B"), hr],
                ),
            )
            is_cur = state["balak_num"] == i
            tile_rows.append(
                ft.Container(
                    on_click=lambda _, v=i: pick_balak(v),
                    ink=True,
                    height=42,
                    border_radius=10,
                    bgcolor="#10B981" if is_cur else "#18FFFFFF",
                    border=border_all(1, "#10B981" if is_cur else "#26FFFFFF"),
                    padding=pad(12, 0, 12, 0),
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Row(
                                spacing=10,
                                tight=True,
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[
                                    mini_tile,
                                    ft.Text(
                                        f"Balak {i}-{i}",
                                        size=13,
                                        weight=ft.FontWeight.BOLD,
                                        color="#052E16" if is_cur else "#F8FAFC",
                                    ),
                                ],
                            ),
                            ft.Text(
                                "AKTIF" if is_cur else "",
                                size=10.5,
                                weight=ft.FontWeight.W_900,
                                color="#052E16",
                            ),
                        ],
                    ),
                )
            )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.STAR, "Pilih Balak Pembuka", "#F8FAFC"),
            content=ft.Column(
                [
                    ft.Text(
                        "Balak bergeser otomatis setiap selesai ronde normal dan tidak berubah saat pelanggaran. Pilih manual bila perlu:",
                        size=11.5,
                        color="#94A3B8",
                    ),
                    *tile_rows,
                ],
                tight=True,
                spacing=6,
                width=310,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[make_btn("Tutup", lambda _: close_dlg(dlg), bgcolor="#1E293B", border_color="#334155", width=90, height=36)[0]],
        )
        open_dlg(dlg)

    def open_pasal_dialog(e=None):
        trigger_sfx("click")
        pasal_cards = []
        for judul, isi in ORADO_PASAL_LIST:
            pasal_cards.append(
                ft.Container(
                    padding=10,
                    border_radius=10,
                    bgcolor="#0B1120",
                    border=border_all(1, "#26FFFFFF"),
                    content=ft.Column(
                        spacing=4,
                        tight=True,
                        controls=[
                            ft.Text(judul, size=12.5, weight=ft.FontWeight.BOLD, color="#10B981"),
                            ft.Text(isi, size=11.5, color="#CBD5E1"),
                        ],
                    ),
                )
            )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.MENU_BOOK, "Regulasi Resmi ORADO", "#F8FAFC"),
            content=ft.Column(
                pasal_cards,
                tight=True,
                spacing=7,
                width=400,
                height=340,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[make_btn("Tutup", lambda _: close_dlg(dlg), bgcolor="#10B981", color="#052E16", width=95, height=36)[0]],
        )
        open_dlg(dlg)

    def open_koreksi_dialog(e=None):
        trigger_sfx("click")
        sa_tf = ft.TextField(label=f"Skor {state['team_a']}", value=str(state["score_a"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True, expand=True, border_color="#334155", focused_border_color="#10B981")
        sb_tf = ft.TextField(label=f"Skor {state['team_b']}", value=str(state["score_b"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True, expand=True, border_color="#334155", focused_border_color="#10B981")
        seta_tf = ft.TextField(label=f"Set {state['team_a']}", value=str(state["sets_a"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True, expand=True, border_color="#334155", focused_border_color="#10B981")
        setb_tf = ft.TextField(label=f"Set {state['team_b']}", value=str(state["sets_b"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True, expand=True, border_color="#334155", focused_border_color="#10B981")
        reason_tf = ft.TextField(label="Catatan Koreksi", value="Koreksi hitungan batu", dense=True, border_color="#334155", focused_border_color="#10B981")

        def ask_confirm_koreksi(_):
            try:
                nsa = max(0, int(sa_tf.value or "0"))
                nsb = max(0, int(sb_tf.value or "0"))
                nseta = max(0, int(seta_tf.value or "0"))
                nsetb = max(0, int(setb_tf.value or "0"))
            except ValueError:
                show_snack("Angka koreksi tidak valid.")
                return
            rsn = (reason_tf.value or "Koreksi manual").strip()
            close_dlg(dlg)

            def commit_koreksi():
                save_snapshot(f"Koreksi ({nsa}-{nsb})")
                state["score_a"] = nsa
                state["score_b"] = nsb
                state["sets_a"] = nseta
                state["sets_b"] = nsetb
                state["match_over"] = nseta >= target_sets() or nsetb >= target_sets()
                state["capsule_open"] = False
                add_log(f"KOREKSI ({rsn}): {state['team_a']} {nsa} (Set {nseta}) | {state['team_b']} {nsb} (Set {nsetb})")
                trigger_sfx("beep")
                persist_state()
                refresh_ui()
                show_snack("Koreksi skor berhasil disimpan.")

            confirm_critical_action(
                title="Konfirmasi Koreksi Skor",
                description=(
                    f"Ubah skor menjadi:\n"
                    f"- {state['team_a']}: Poin {nsa} | Set {nseta}\n"
                    f"- {state['team_b']}: Poin {nsb} | Set {nsetb}\n"
                    f"Alasan: {rsn}"
                ),
                confirm_label="Ya, Simpan Koreksi",
                on_confirm=commit_koreksi,
                accent_color="#10B981",
            )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.EDIT, "Koreksi Manual Skor", "#F8FAFC"),
            content=ft.Column(
                [ft.Row([sa_tf, sb_tf], spacing=8), ft.Row([seta_tf, setb_tf], spacing=8), reason_tf],
                tight=True,
                spacing=8,
                width=350,
            ),
            actions=[
                make_btn("Batal", lambda _: close_dlg(dlg), bgcolor="#1E293B", border_color="#334155", width=85, height=36)[0],
                make_btn("Lanjut Konfirmasi", ask_confirm_koreksi, icon=ft.Icons.CHECK, bgcolor="#10B981", color="#052E16", height=36, px=12)[0],
            ],
        )
        open_dlg(dlg)

    def open_pelanggaran_dialog(e=None):
        if state["match_over"]:
            show_snack("Pertandingan sudah selesai.")
            return
        trigger_sfx("sfx_whistle")

        off_sel = {"val": state["active_team"]}
        btn_oa, lbl_oa, _ = make_btn(f"Pelanggar: {state['team_a']}", None, bgcolor="#DC2626", color="#FFFFFF", border_color="#26FFFFFF", expand=True, height=38)
        btn_ob, lbl_ob, _ = make_btn(f"Pelanggar: {state['team_b']}", None, bgcolor="#18FFFFFF", color="#94A3B8", border_color="#26FFFFFF", expand=True, height=38)
        benefit_info_lbl = ft.Text("", size=11.5, weight=ft.FontWeight.W_600, color="#94A3B8")

        def set_off(c: str):
            off_sel["val"] = c
            btn_oa.bgcolor = "#DC2626" if c == "A" else "#18FFFFFF"
            lbl_oa.color = "#FFFFFF" if c == "A" else "#94A3B8"
            btn_ob.bgcolor = "#2563EB" if c == "B" else "#18FFFFFF"
            lbl_ob.color = "#FFFFFF" if c == "B" else "#94A3B8"
            ben_name = state["team_b"] if c == "A" else state["team_a"]
            lk = state["light_foul_a"] if c == "A" else state["light_foul_b"]
            hk = state["heavy_foul_a"] if c == "A" else state["heavy_foul_b"]
            benefit_info_lbl.value = (
                f"Poin / kemenangan ke lawan: {ben_name} (balak tetap) • "
                f"Ringan: {lk}/2 | Berat: {hk}/3"
            )
            page.update()

        btn_oa.on_click = lambda _: set_off("A")
        btn_ob.on_click = lambda _: set_off("B")
        set_off(off_sel["val"])

        def eksekusi_hukum(jenis: str, offender: str):
            beneficiary = "B" if offender == "A" else "A"
            off_name = state["team_a"] if offender == "A" else state["team_b"]
            trigger_fx("penalty_transfer", visual_side_for_team(beneficiary))

            lk = "light_foul_a" if offender == "A" else "light_foul_b"
            hk = "heavy_foul_a" if offender == "A" else "heavy_foul_b"

            def add_heavy_foul(reason_txt: str) -> bool:
                state[hk] += 1
                cnt = state[hk]
                add_log(f"PELANGGARAN BERAT ({cnt}/3) untuk {off_name} — {reason_txt}")
                if cnt >= 3:
                    save_snapshot(f"3x Pelanggaran Berat ({off_name})")
                    trigger_voice("pass_palsu_kalah", immediate=True)
                    finish_set(
                        beneficiary,
                        f"3x PELANGGARAN BERAT ({off_name}) — KALAH 1 SET",
                        allow_apollo=False,
                        advance_balak=False,
                    )
                    persist_state()
                    refresh_ui()
                    return True
                return False

            if jenis == "ringan":
                trigger_sfx("sfx_whistle", immediate=False)
                trigger_voice("ringan", immediate=True)
                state[lk] += 1
                if state[lk] >= 2:
                    state[lk] = 0
                    add_log(f"2x PELANGGARAN RINGAN ({off_name}) -> +11 poin lawan & +1 Pelanggaran Berat")
                    if not add_heavy_foul("Akumulasi 2x Pelanggaran Ringan"):
                        apply_points(beneficiary, 11, f"2x RINGAN / +11 ({off_name})", ignore_modifiers=True, advance_round=False)
                else:
                    add_log(f"PERINGATAN RINGAN (1/2) untuk {off_name}")
                    persist_state()
                    refresh_ui()
            elif jenis == "p11":
                trigger_voice("penalti_11", immediate=True)
                if not add_heavy_foul("Penalti +11"):
                    apply_points(beneficiary, 11, f"PENALTI +11 ({off_name})", ignore_modifiers=True, advance_round=False)
            elif jenis == "p25":
                trigger_voice("penalti_25", immediate=True)
                if not add_heavy_foul("Penalti +25"):
                    apply_points(beneficiary, 25, f"PENALTI +25 ({off_name})", ignore_modifiers=True, advance_round=False)
            elif jenis == "pass50":
                trigger_voice("pass_palsu_50", immediate=True)
                if not add_heavy_foul("Pass Palsu +50"):
                    apply_points(beneficiary, 50, f"PASS PALSU +50 ({off_name})", ignore_modifiers=True, advance_round=False)
            elif jenis == "pass_set":
                save_snapshot(f"Pass Palsu Berat ({off_name})")
                trigger_voice("pass_palsu_kalah", immediate=True)
                finish_set(beneficiary, f"PASS PALSU BERAT ({off_name})", allow_apollo=False, advance_balak=False)
                persist_state()
                refresh_ui()
            elif jenis == "wo":
                save_snapshot(f"Walkover ({off_name})")
                trigger_voice("wo", immediate=True)
                finish_set(beneficiary, f"WALKOVER ({off_name})", force_match_win=True, allow_apollo=False, advance_balak=False)
                persist_state()
                refresh_ui()

        def minta_konfirmasi_hukum(jenis: str, label_sanksi: str):
            offender = off_sel["val"]
            off_name = state["team_a"] if offender == "A" else state["team_b"]
            ben_name = state["team_b"] if offender == "A" else state["team_a"]
            close_dlg(dlg)
            confirm_critical_action(
                title="Konfirmasi Sanksi ORADO",
                description=f"Terapkan '{label_sanksi}' kepada pelanggar {off_name}?\nKeuntungan poin/kemenangan diberikan kepada {ben_name}. (Balak tidak berubah.)",
                confirm_label="Ya, Sah & Jatuhkan",
                on_confirm=lambda: eksekusi_hukum(jenis, offender),
                accent_color="#DC2626",
            )

        def penalty_card(title: str, subtitle: str, dot_color: str, jenis: str):
            return ft.Container(
                padding=pad(14, 9, 14, 9),
                border_radius=12,
                bgcolor="#18FFFFFF",
                border=border_all(1, "#26FFFFFF"),
                ink=True,
                on_click=lambda _: minta_konfirmasi_hukum(jenis, title),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Column(
                            spacing=1,
                            tight=True,
                            controls=[
                                ft.Text(title, size=12.5, weight=ft.FontWeight.W_600, color="#F8FAFC"),
                                ft.Text(subtitle, size=10.5, color="#94A3B8"),
                            ],
                        ),
                        ft.Container(width=10, height=10, border_radius=999, bgcolor=dot_color),
                    ],
                ),
            )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.GAVEL, "Pelanggaran & Penalti ORADO", "#F8FAFC"),
            content=ft.Column(
                [
                    ft.Row([btn_oa, btn_ob], spacing=6),
                    benefit_info_lbl,
                    penalty_card("Peringatan Ringan", "2x ringan = +11 lawan & 1x pelanggaran berat", "#F59E0B", "ringan"),
                    penalty_card("Penalti +11 Poin ke Lawan", "Pelanggaran berat (+1/3 akumulasi set)", "#FB923C", "p11"),
                    penalty_card("Penalti +25 Poin ke Lawan", "Pelanggaran berat (+1/3 akumulasi set)", "#FB923C", "p25"),
                    penalty_card("Pass Palsu (+50 Poin ke Lawan)", "Pelanggaran berat (+1/3 akumulasi set)", "#F97316", "pass50"),
                    penalty_card("Pass Palsu Berat (Kalah Set)", "Langsung kalah set berjalan", "#EF4444", "pass_set"),
                    penalty_card("Walkover / Diskualifikasi (Kalah Laga)", "Langsung kalah pertandingan", "#DC2626", "wo"),
                ],
                tight=True,
                spacing=7,
                width=380,
            ),
            actions=[make_btn("Tutup", lambda _: close_dlg(dlg), bgcolor="#1E293B", border_color="#334155", width=90, height=36)[0]],
        )
        open_dlg(dlg)

    def open_setup_dialog(e=None):
        trigger_sfx("click")
        prof_sel = {"val": state["ui_profile"]}
        mode_sel = {"val": state["match_mode"]}
        fmt_sel = {"val": state["format"]}
        dur_sel = {"val": state["timer_preset"]}
        official_locked = is_official_running()

        btn_off, lbl_off, ico_off = make_btn("Mode Resmi", None, icon=ft.Icons.EMOJI_EVENTS, border_color="#26FFFFFF", expand=True, height=36, font_size=11.5)
        btn_cas, lbl_cas, ico_cas = make_btn("Mode Santai", None, icon=ft.Icons.LOCAL_CAFE, border_color="#26FFFFFF", expand=True, height=36, font_size=11.5)
        lock_note = ft.Text(
            "Mode Santai terkunci selama pertandingan Resmi sedang berjalan.",
            size=10.5,
            color="#FCA5A5",
            visible=official_locked,
        )

        btn_2v2, lbl_2v2, _ = make_btn("2 VS 2 (Pasangan)", None, border_color="#26FFFFFF", expand=True, height=35)
        btn_1v1, lbl_1v1, _ = make_btn("1 VS 1 (Tunggal)", None, border_color="#26FFFFFF", expand=True, height=35)
        btn_bo3, lbl_bo3, _ = make_btn("BO3 (2 Set)", None, border_color="#26FFFFFF", expand=True, height=35)
        btn_bo5, lbl_bo5, _ = make_btn("BO5 (3 Set)", None, border_color="#26FFFFFF", expand=True, height=35)

        dur_pills = {}
        for sec_v, sec_lbl in [(30, "30s"), (45, "45s"), (60, "60s"), (300, "5m")]:
            b, l, _ = make_btn(sec_lbl, None, border_color="#26FFFFFF", expand=True, height=34)
            dur_pills[sec_v] = (b, l)

        dur_row = ft.Row([dur_pills[k][0] for k in [30, 45, 60, 300]], spacing=6)

        tf_kw = dict(dense=True, border_color="#334155", focused_border_color="#10B981", bgcolor="#0B1120")
        ev_tf = ft.TextField(label="Nama Kejuaraan / Event", value=state["event_name"], **tf_kw)
        venue_tf = ft.TextField(label="Lokasi / Venue Turnamen", value=state["venue_name"], **tf_kw)
        table_tf = ft.TextField(label="Nomor Meja", value=state["table_no"], expand=True, **tf_kw)
        stage_tf = ft.TextField(label="Babak / Stage", value=state["stage_name"], expand=True, **tf_kw)
        table_stage_row = ft.Row([table_tf, stage_tf], spacing=6)

        ta_tf = ft.TextField(label="Nama Tim Merah", value=state["team_a"], **tf_kw)
        pa1_tf = ft.TextField(label="Pemain M1 (Merah 1)", value=state["player_a1"], expand=True, **tf_kw)
        pa2_tf = ft.TextField(label="Pemain M2 (Merah 2)", value=state["player_a2"], expand=True, **tf_kw)
        tb_tf = ft.TextField(label="Nama Tim Biru", value=state["team_b"], **tf_kw)
        pb1_tf = ft.TextField(label="Pemain B1 (Biru 1)", value=state["player_b1"], expand=True, **tf_kw)
        pb2_tf = ft.TextField(label="Pemain B2 (Biru 2)", value=state["player_b2"], expand=True, **tf_kw)

        ref_tf = ft.TextField(label="Nama Wasit Utama", value=state["ref_name"], expand=True, **tf_kw)
        refid_tf = ft.TextField(label="ID / Lisensi Wasit", value=state["ref_id"], expand=True, **tf_kw)
        ref_row = ft.Row([ref_tf, refid_tf], spacing=6)

        red_tf = ft.TextField(label="Kapten Merah", value=state["red_name"], expand=True, **tf_kw)
        blue_tf = ft.TextField(label="Kapten Biru", value=state["blue_name"], expand=True, **tf_kw)
        cap_row = ft.Row([red_tf, blue_tf], spacing=6)

        def sync_setup():
            is_cas_sel = prof_sel["val"] == "casual"
            btn_off.bgcolor = "#10B981" if not is_cas_sel else "#18FFFFFF"
            lbl_off.color = "#052E16" if not is_cas_sel else "#CBD5E1"
            ico_off.color = lbl_off.color

            if official_locked:
                btn_cas.bgcolor = "#18FFFFFF"
                lbl_cas.value = "Santai (Terkunci)"
                lbl_cas.color = "#64748B"
                ico_cas.name = ft.Icons.LOCK
                ico_cas.color = "#64748B"
            else:
                btn_cas.bgcolor = "#10B981" if is_cas_sel else "#18FFFFFF"
                lbl_cas.value = "Mode Santai"
                lbl_cas.color = "#052E16" if is_cas_sel else "#CBD5E1"
                ico_cas.name = ft.Icons.LOCAL_CAFE
                ico_cas.color = lbl_cas.color

            dur_row.visible = not is_cas_sel
            ev_tf.visible = not is_cas_sel
            venue_tf.visible = not is_cas_sel
            table_stage_row.visible = not is_cas_sel
            ref_row.visible = not is_cas_sel
            cap_row.visible = not is_cas_sel

            m = mode_sel["val"]
            btn_2v2.bgcolor = "#10B981" if m == "2V2" else "#18FFFFFF"
            lbl_2v2.color = "#052E16" if m == "2V2" else "#CBD5E1"
            btn_1v1.bgcolor = "#10B981" if m == "1V1" else "#18FFFFFF"
            lbl_1v1.color = "#052E16" if m == "1V1" else "#CBD5E1"
            pa2_tf.visible = m == "2V2"
            pb2_tf.visible = m == "2V2"

            f = fmt_sel["val"]
            btn_bo3.bgcolor = "#10B981" if f == "BO3" else "#18FFFFFF"
            lbl_bo3.color = "#052E16" if f == "BO3" else "#CBD5E1"
            btn_bo5.bgcolor = "#10B981" if f == "BO5" else "#18FFFFFF"
            lbl_bo5.color = "#052E16" if f == "BO5" else "#CBD5E1"

            for sv, (bc, lc) in dur_pills.items():
                act = dur_sel["val"] == sv
                bc.bgcolor = "#10B981" if act else "#18FFFFFF"
                lc.color = "#052E16" if act else "#CBD5E1"

        def pick_prof(target_p: str):
            if target_p == "casual" and official_locked:
                trigger_sfx("sfx_whistle")
                show_snack("Mode Santai terkunci selama pertandingan Resmi sedang berjalan.")
                return
            prof_sel["val"] = target_p
            sync_setup()
            page.update()

        btn_off.on_click = lambda _: pick_prof("official")
        btn_cas.on_click = lambda _: pick_prof("casual")
        btn_2v2.on_click = lambda _: (mode_sel.update({"val": "2V2"}), sync_setup(), page.update())
        btn_1v1.on_click = lambda _: (mode_sel.update({"val": "1V1"}), sync_setup(), page.update())
        btn_bo3.on_click = lambda _: (fmt_sel.update({"val": "BO3"}), sync_setup(), page.update())
        btn_bo5.on_click = lambda _: (fmt_sel.update({"val": "BO5"}), sync_setup(), page.update())
        for sv, (bc, _) in dur_pills.items():
            bc.on_click = lambda _, v=sv: (dur_sel.update({"val": v}), sync_setup(), page.update())
        sync_setup()

        def simpan(_):
            target_prof = prof_sel["val"]
            if target_prof != state["ui_profile"]:
                if target_prof == "casual" and is_official_running():
                    show_snack("Mode Santai terkunci selama laga Resmi berjalan.")
                    return
                state["ui_profile"] = target_prof

            state["match_mode"] = mode_sel["val"]
            state["format"] = fmt_sel["val"]
            state["team_a"] = (ta_tf.value or "TIM MERAH").strip().upper()
            state["player_a1"] = (pa1_tf.value or "Pemain M1").strip()
            state["player_a2"] = (pa2_tf.value or "Pemain M2").strip()
            state["team_b"] = (tb_tf.value or "TIM BIRU").strip().upper()
            state["player_b1"] = (pb1_tf.value or "Pemain B1").strip()
            state["player_b2"] = (pb2_tf.value or "Pemain B2").strip()
            if state["ui_profile"] != "casual":
                state["event_name"] = (ev_tf.value or "KEJUARAAN DOMINO ORADO").strip().upper()
                state["venue_name"] = (venue_tf.value or "GOR / ARENA UTAMA").strip().upper()
                state["table_no"] = (table_tf.value or "MEJA 01").strip().upper()
                state["stage_name"] = (stage_tf.value or "PENYISIHAN").strip().upper()
                state["timer_preset"] = dur_sel["val"]
                if not state["timer_running"]:
                    state["timer_sec"] = state["timer_preset"]
                    state["warned_10s"] = False
                state["ref_name"] = (ref_tf.value or "WASIT UTAMA").strip().upper()
                state["ref_id"] = (refid_tf.value or "WST-001").strip().upper()
                state["red_name"] = (red_tf.value or "KAPTEN MERAH").strip().upper()
                state["blue_name"] = (blue_tf.value or "KAPTEN BIRU").strip().upper()
            close_dlg(dlg)
            add_log(f"Setup diperbarui: {state['team_a']} vs {state['team_b']} ({state['match_mode']} • {state['format']})")
            persist_state()
            refresh_ui()

        quick_new_match_btn, _, _ = make_btn(
            "Mulai Laga Baru (0-0)",
            lambda _: (close_dlg(dlg), open_new_match_dialog()),
            icon=ft.Icons.ADD_BOX,
            bgcolor="#18FFFFFF",
            color="#10B981",
            border_color="#33FFFFFF",
            expand=True,
            height=38,
        )

        is_spec_now = state.get("spectator_mode", False)
        quick_spec_btn, _, _ = make_btn(
            "Keluar Mode Penonton" if is_spec_now else "Mode Penonton",
            lambda _: (close_dlg(dlg), toggle_spectator_mode()),
            icon=ft.Icons.EDIT if is_spec_now else ft.Icons.VISIBILITY,
            bgcolor="#18FFFFFF",
            color="#38BDF8",
            border_color="#33FFFFFF",
            expand=True,
            height=36,
            font_size=11.5,
        )
        quick_theme_btn, _, _ = make_btn(
            "Tema Malam" if state["daylight"] else "Tema Siang",
            lambda _: (close_dlg(dlg), toggle_theme()),
            icon=ft.Icons.DARK_MODE if state["daylight"] else ft.Icons.LIGHT_MODE,
            bgcolor="#18FFFFFF",
            color="#FDE047",
            border_color="#33FFFFFF",
            expand=True,
            height=36,
            font_size=11.5,
        )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.SETTINGS, "Menu & Setup Pertandingan", "#F8FAFC"),
            content=ft.Column(
                [
                    ft.Row([quick_new_match_btn]),
                    ft.Row([quick_spec_btn, quick_theme_btn], spacing=6),
                    ft.Divider(height=6, color="#26FFFFFF"),
                    ft.Text("Profil Aplikasi", size=11, color="#94A3B8", weight=ft.FontWeight.BOLD),
                    ft.Row([btn_off, btn_cas], spacing=6),
                    lock_note,
                    ft.Divider(height=6, color="#26FFFFFF"),
                    ft.Text("Format & Durasi Waktu", size=11, color="#94A3B8", weight=ft.FontWeight.BOLD),
                    ft.Row([btn_2v2, btn_1v1], spacing=6),
                    ft.Row([btn_bo3, btn_bo5], spacing=6),
                    dur_row,
                    ev_tf,
                    venue_tf,
                    table_stage_row,
                    ta_tf,
                    ft.Row([pa1_tf, pa2_tf], spacing=6),
                    tb_tf,
                    ft.Row([pb1_tf, pb2_tf], spacing=6),
                    ref_row,
                    cap_row,
                ],
                tight=True,
                spacing=8,
                width=400,
                height=420,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                make_btn("Batal", lambda _: close_dlg(dlg), bgcolor="#1E293B", border_color="#334155", width=85, height=36)[0],
                make_btn("Simpan", simpan, icon=ft.Icons.CHECK, bgcolor="#10B981", color="#052E16", width=115, height=36)[0],
            ],
        )
        open_dlg(dlg)

    def open_preview_berita_acara(p: dict):
        trigger_sfx("click")
        sets_txt = "\n".join(p["set_summary"]) if p["set_summary"] else "- Belum ada set selesai"
        logs_txt = "\n".join(p["logs"][:20]) if p["logs"] else "-"
        preview_body = (
            f"ORGANISASI DOMINO INDONESIA (ORADO)\n"
            f"EVENT   : {p['event_name']}\n"
            f"LOKASI  : {p['venue_name']} | {p['table_no']} ({p['stage_name']})\n"
            f"FORMAT  : {p['match_mode']} • {p['format']} | Cetak: {p['timestamp']}\n"
            f"--------------------------------------------------\n"
            f"TIM MERAH : {p['team_a']} ({p['player_a1']} & {p['player_a2']})\n"
            f"            SET: {p['sets_a']} | POIN: {p['score_a']}\n"
            f"TIM BIRU  : {p['team_b']} ({p['player_b1']} & {p['player_b2']})\n"
            f"            SET: {p['sets_b']} | POIN: {p['score_b']}\n"
            f"STATUS    : {p['status_label']}\n"
            f"--------------------------------------------------\n"
            f"REKAP SET:\n{sets_txt}\n"
            f"--------------------------------------------------\n"
            f"CATATAN WASIT:\n{p['ref_note'] or '-'}\n"
            f"--------------------------------------------------\n"
            f"PENGESAHAN & TANDA TANGAN DIGITAL:\n"
            f"- Wasit ({p['ref_name']} / ID: {p['ref_id']}): {p['ref_dec']} {('(' + p['ref_ts'] + ')') if p['ref_ts'] else ''}\n"
            f"- Kapten Merah ({p['red_name']}): {p['red_dec']} {('(' + p['red_ts'] + ')') if p['red_ts'] else ''}\n"
            f"- Kapten Biru ({p['blue_name']}): {p['blue_dec']} {('(' + p['blue_ts'] + ')') if p['blue_ts'] else ''}\n"
            f"--------------------------------------------------\n"
            f"LOG TERAKHIR:\n{logs_txt}"
        )

        pdf_locked = not state["match_over"]

        def _preview_pdf(_):
            if pdf_locked:
                show_snack("Selesaikan pertandingan terlebih dahulu sebelum mencetak PDF A4.")
                return
            send_bridge("export_pdf_a4", p, immediate=True)

        dlg_prev = ft.AlertDialog(
            modal=True,
            bgcolor="#111827",
            shape=ft.RoundedRectangleBorder(radius=16),
            title=dialog_title(ft.Icons.VISIBILITY, "Preview Berita Acara Resmi", "#F8FAFC"),
            content=ft.Container(
                width=420,
                height=360,
                padding=10,
                border_radius=10,
                bgcolor="#0B1120",
                border=border_all(1, "#26FFFFFF"),
                content=ft.Column(
                    scroll=ft.ScrollMode.AUTO,
                    controls=[ft.Text(preview_body, size=11, font_family="monospace", selectable=True, color="#E2E8F0")],
                ),
            ),
            actions=[
                make_btn("Kembali", lambda _: close_dlg(dlg_prev), bgcolor="#1E293B", border_color="#334155", width=85, height=36)[0],
                make_btn("Sahkan & Arsipkan", lambda _: (close_dlg(dlg_prev), archive_current_match(False)), icon=ft.Icons.FOLDER, bgcolor="#18FFFFFF", border_color="#33FFFFFF", height=36, px=12)[0],
                make_btn(
                    "Cetak PDF A4",
                    _preview_pdf,
                    icon=ft.Icons.PRINT,
                    bgcolor="#334155" if pdf_locked else "#10B981",
                    color="#94A3B8" if pdf_locked else "#052E16",
                    height=36,
                    px=12,
                )[0],
            ],
        )
        open_dlg(dlg_prev)

    # =========================================================================
    # BERITA ACARA & TTD RESMI
    # =========================================================================
    ba_fs_title = ft.Text("BERITA ACARA, CATATAN WASIT & TTD RESMI", size=14.5, weight=ft.FontWeight.W_900, color="#F8FAFC")
    ba_fs_subtitle = ft.Text("", size=11, color="#94A3B8")
    ba_fs_score_summary = ft.Text("", size=12, weight=ft.FontWeight.BOLD, color="#10B981")

    ba_note_tf = ft.TextField(
        label="Catatan Resmi Wasit (Pilih 3 poin cepat di atas atau ketik manual)",
        value="",
        multiline=True,
        min_lines=2,
        max_lines=3,
        dense=True,
        text_size=12.5,
        border_color="#334155",
        focused_border_color="#10B981",
        bgcolor="#0B1120",
    )

    def on_ba_note_change(ev):
        state["ref_note"] = ev.control.value or ""

    ba_note_tf.on_change = on_ba_note_change

    def set_ba_preset_note(txt: str):
        state["ref_note"] = txt
        ba_note_tf.value = txt
        persist_state()
        trigger_sfx("click")
        flush_bridge(do_update=True)

    ba_preset_row = ft.Row(
        spacing=6,
        scroll=ft.ScrollMode.AUTO,
        controls=[
            make_btn("1. Tertib & sah sesuai ORADO", lambda _: set_ba_preset_note("Pertandingan berjalan tertib & sah sesuai regulasi ORADO."), bgcolor="#18FFFFFF", color="#E2E8F0", border_color="#26FFFFFF", height=34, font_size=11)[0],
            make_btn("2. Sah via Batu Beradu", lambda _: set_ba_preset_note("Kemenangan sah melalui perhitungan sistem Batu Beradu."), bgcolor="#18FFFFFF", color="#E2E8F0", border_color="#26FFFFFF", height=34, font_size=11)[0],
            make_btn("3. Disertai sanksi/penalti wasit", lambda _: set_ba_preset_note("Kemenangan set/laga disertai keputusan sanksi/penalti resmi wasit."), bgcolor="#18FFFFFF", color="#E2E8F0", border_color="#26FFFFFF", height=34, font_size=11)[0],
        ],
    )

    ttd_lock_ico = ft.Icon(ft.Icons.LOCK_OUTLINE, size=18, color="#F59E0B")
    ttd_lock_banner_txt = ft.Text(
        "AKSES TANDA TANGAN TERKUNCI — Pertandingan masih berjalan. Selesaikan laga terlebih dahulu untuk membuka kanvas TTD.",
        size=12,
        weight=ft.FontWeight.W_600,
        color="#E2E8F0",
        expand=True,
    )
    ttd_lock_banner = ft.Container(
        padding=pad(12, 9, 12, 9),
        border_radius=10,
        bgcolor="#26F59E0B",
        border=border_all(1, "#66F59E0B"),
        content=ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[ttd_lock_ico, ttd_lock_banner_txt]),
    )

    sig_widgets = {}

    def build_sig_card(role_key: str, role_title: str, accent_hex: str):
        active_path = {"obj": None, "pts": None}
        name_lbl = ft.Text(role_title, size=12, weight=ft.FontWeight.W_700, color="#F8FAFC")
        status_badge_txt = ft.Text("TERKUNCI", size=10, weight=ft.FontWeight.BOLD, color=accent_hex)
        status_badge = ft.Container(
            padding=pad(8, 3, 8, 3),
            border_radius=999,
            bgcolor="#26FFFFFF",
            content=status_badge_txt,
        )

        agree_sel = {"val": None}
        btn_setuju, lbl_setuju, _ = make_btn(
            "Setuju",
            None,
            bgcolor="#18FFFFFF",
            color="#CBD5E1",
            border_color="#26FFFFFF",
            expand=True,
            height=30,
            font_size=11,
            radius=8,
        )
        btn_tidak, lbl_tidak, _ = make_btn(
            "Tidak Setuju",
            None,
            bgcolor="#18FFFFFF",
            color="#CBD5E1",
            border_color="#26FFFFFF",
            expand=True,
            height=30,
            font_size=11,
            radius=8,
        )
        reason_tf = ft.TextField(
            hint_text="Tulis alasan tidak setuju / keberatan...",
            value=state.get(f"{role_key}_reason", ""),
            dense=True,
            text_size=11,
            height=36,
            visible=False,
            border_color="#EF4444",
            focused_border_color="#EF4444",
            bgcolor="#0B1120",
            color="#FFFFFF",
            on_change=lambda e: state.update({f"{role_key}_reason": e.control.value or ""}),
        )

        def set_agree(val: str):
            if not state["match_over"]:
                show_snack("Akses TTD terkunci selama pertandingan masih berjalan.")
                return
            agree_sel["val"] = val
            is_ok = val == "SETUJU"
            is_no = val == "TIDAK SETUJU"
            btn_setuju.bgcolor = "#10B981" if is_ok else "#18FFFFFF"
            lbl_setuju.color = "#052E16" if is_ok else "#CBD5E1"
            btn_tidak.bgcolor = "#EF4444" if is_no else "#18FFFFFF"
            lbl_tidak.color = "#FFFFFF" if is_no else "#CBD5E1"
            reason_tf.visible = is_no
            if is_ok:
                state[f"{role_key}_reason"] = ""
                reason_tf.value = ""
            page.update()

        btn_setuju.on_click = lambda _: set_agree("SETUJU")
        btn_tidak.on_click = lambda _: set_agree("TIDAK SETUJU")

        agree_box = ft.Column(
            spacing=5,
            tight=True,
            visible=False,
            controls=[
                ft.Text("Apakah setuju dengan hasil pertandingan ini?", size=10.5, color="#CBD5E1"),
                ft.Row(spacing=6, controls=[btn_setuju, btn_tidak]),
                reason_tf,
            ],
        )

        canvas_ctrl = cv.Canvas(shapes=[], width=300, height=135)

        def on_pan_start(e: ft.DragStartEvent):
            if not state["match_over"]:
                show_snack("Akses TTD terkunci selama pertandingan masih berjalan.")
                return
            x, y = float(e.local_x), float(e.local_y)
            paint = ft.Paint(
                color="#0F172A",
                stroke_width=3.0,
                style=ft.PaintingStyle.STROKE,
                stroke_cap=ft.StrokeCap.ROUND,
                stroke_join=ft.StrokeJoin.ROUND,
            )
            p_obj = cv.Path(
                elements=[
                    cv.Path.MoveTo(x=x, y=y),
                    cv.Path.LineTo(x=x + 0.5, y=y + 0.5),
                ],
                paint=paint,
            )
            stroke_pts = [[round(x, 1), round(y, 1)]]
            state["sig_strokes"][role_key].append(stroke_pts)
            active_path["obj"] = p_obj
            active_path["pts"] = stroke_pts
            canvas_ctrl.shapes.append(p_obj)
            page.update()

        def on_pan_update(e: ft.DragUpdateEvent):
            if not state["match_over"] or active_path["obj"] is None:
                return
            x, y = float(e.local_x), float(e.local_y)
            active_path["obj"].elements.append(cv.Path.LineTo(x=x, y=y))
            active_path["pts"].append([round(x, 1), round(y, 1)])
            canvas_ctrl.update()

        def on_pan_end(_):
            active_path["obj"] = None
            active_path["pts"] = None

        gesture_box = ft.GestureDetector(
            width=300,
            height=135,
            drag_interval=5,
            on_pan_start=on_pan_start,
            on_pan_update=on_pan_update,
            on_pan_end=on_pan_end,
            content=canvas_ctrl,
        )

        lock_overlay = ft.Container(
            visible=True,
            left=0,
            right=0,
            top=0,
            bottom=0,
            bgcolor="#F20B1120",
            alignment=ft.alignment.center,
            padding=8,
            on_click=lambda _: show_snack("Akses TTD terkunci hingga pertandingan selesai."),
            content=ft.Column(
                tight=True,
                spacing=4,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Icon(ft.Icons.LOCK_OUTLINE, size=22, color="#94A3B8"),
                    ft.Text(
                        "TTD TERKUNCI\n(Terbuka Setelah Laga Selesai)",
                        size=11,
                        weight=ft.FontWeight.W_600,
                        color="#94A3B8",
                        text_align=ft.TextAlign.CENTER,
                    ),
                ],
            ),
        )

        pad_frame = ft.Container(
            height=135,
            border_radius=10,
            bgcolor="#0B1120",
            border=border_all(1, "#26FFFFFF"),
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
            alignment=ft.alignment.center,
            content=ft.Stack(
                expand=True,
                controls=[
                    ft.Container(
                        alignment=ft.alignment.bottom_center,
                        padding=pad(12, 0, 12, 14),
                        content=ft.Column(
                            tight=True,
                            spacing=2,
                            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[
                                ft.Divider(height=1, color="#CBD5E1"),
                                ft.Text("Gores tanda tangan di sini (Jari / Mouse)", size=9.5, color="#94A3B8"),
                            ],
                        ),
                    ),
                    gesture_box,
                    lock_overlay,
                ],
            ),
        )

        ts_lbl = ft.Text("Terkunci hingga pertandingan selesai", size=10, color="#94A3B8")

        def clear_this_sig(_):
            if not state["match_over"]:
                show_snack("Akses TTD terkunci selama pertandingan masih berjalan.")
                return
            state["sig_strokes"][role_key] = []
            state[f"{role_key}_dec"] = "BELUM SAH"
            state[f"{role_key}_ts"] = ""
            canvas_ctrl.shapes.clear()
            canvas_ctrl.update()
            trigger_sfx("click")
            persist_state()
            sync_ba_fullscreen()
            page.update()

        def approve_this_sig(_):
            if not state["match_over"]:
                show_snack("Akses TTD terkunci selama pertandingan masih berjalan.")
                return
            if agree_sel["val"] is None:
                show_snack("Pilih Setuju atau Tidak Setuju terlebih dahulu.")
                return
            if agree_sel["val"] == "TIDAK SETUJU" and not (reason_tf.value or "").strip():
                show_snack("Isi alasan tidak setuju terlebih dahulu.")
                return
            if not state["sig_strokes"][role_key]:
                show_snack("Silakan goreskan tanda tangan pada kotak terlebih dahulu.")
                return
            alasan = (reason_tf.value or "").strip()
            state[f"{role_key}_reason"] = alasan
            if agree_sel["val"] == "SETUJU":
                state[f"{role_key}_dec"] = "SAH (SETUJU)"
            else:
                state[f"{role_key}_dec"] = f"SAH (TIDAK SETUJU: {alasan})"
            state[f"{role_key}_ts"] = format_wib_full()
            trigger_sfx("beep")
            add_log(f"TTD DISAHKAN: {name_lbl.value} ({state[f'{role_key}_ts']})")
            persist_state()
            sync_ba_fullscreen()
            page.update()
            show_snack(f"TTD {name_lbl.value} disahkan.")

        btn_clear, btn_clear_txt, btn_clear_ico = make_btn(
            "Ulang",
            clear_this_sig,
            icon=ft.Icons.BACKSPACE,
            bgcolor="#18FFFFFF",
            color="#CBD5E1",
            border_color="#26FFFFFF",
            expand=True,
            height=35,
            font_size=11,
        )
        btn_sign, btn_sign_txt, btn_sign_ico = make_btn(
            "Sahkan TTD",
            approve_this_sig,
            icon=ft.Icons.CHECK,
            bgcolor="#10B981",
            color="#052E16",
            expand=True,
            height=35,
            font_size=11,
        )

        card = ft.Container(
            expand=True,
            padding=12,
            border_radius=14,
            bgcolor="#18FFFFFF",
            border=border_all(1, "#26FFFFFF"),
            content=ft.Column(
                spacing=8,
                tight=True,
                controls=[
                    ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[name_lbl, status_badge]),
                    agree_box,
                    pad_frame,
                    ts_lbl,
                    ft.Row(spacing=6, controls=[btn_clear, btn_sign]),
                ],
            ),
        )
        sig_widgets[role_key] = {
            "card": card,
            "agree_box": agree_box,
            "pad_frame": pad_frame,
            "name_lbl": name_lbl,
            "status_badge": status_badge,
            "status_badge_txt": status_badge_txt,
            "canvas": canvas_ctrl,
            "lock_overlay": lock_overlay,
            "ts_lbl": ts_lbl,
            "btn_clear": btn_clear,
            "btn_clear_txt": btn_clear_txt,
            "btn_clear_ico": btn_clear_ico,
            "btn_sign": btn_sign,
            "btn_sign_txt": btn_sign_txt,
            "btn_sign_ico": btn_sign_ico,
            "accent_hex": accent_hex,
        }
        return card

    sig_card_ref = build_sig_card("ref", "WASIT UTAMA", "#F59E0B")
    sig_card_red = build_sig_card("red", "KAPTEN MERAH", "#EF4444")
    sig_card_blue = build_sig_card("blue", "KAPTEN BIRU", "#3B82F6")

    sig_cards_host = ft.Container()
    ba_header_host = ft.Container()
    ba_logs_txt = ft.Text("", size=10.5, font_family="monospace", color="#CBD5E1")
    ba_archive_col = ft.Column(tight=True, spacing=5)
    ba_archive_hdr = ft.Text("Arsip Pertandingan Resmi (0)", size=12, weight=ft.FontWeight.BOLD, color="#F8FAFC")

    def rebuild_sig_shapes(role_key: str):
        w = sig_widgets[role_key]
        c_ctrl = w["canvas"]
        c_ctrl.shapes.clear()
        paint = ft.Paint(color="#0F172A", stroke_width=2.8, style=ft.PaintingStyle.STROKE, stroke_cap=ft.StrokeCap.ROUND, stroke_join=ft.StrokeJoin.ROUND)
        for stroke in state["sig_strokes"].get(role_key, []):
            if not stroke:
                continue
            elems = [cv.Path.MoveTo(x=stroke[0][0], y=stroke[0][1])]
            if len(stroke) == 1:
                elems.append(cv.Path.LineTo(x=stroke[0][0] + 0.5, y=stroke[0][1] + 0.5))
            else:
                for pt in stroke[1:]:
                    elems.append(cv.Path.LineTo(x=pt[0], y=pt[1]))
            c_ctrl.shapes.append(cv.Path(elements=elems, paint=paint))

    def close_berita_acara_fullscreen(e=None):
        state["ref_note"] = (ba_note_tf.value or "").strip()
        state["ba_fullscreen_open"] = False
        trigger_sfx("beep")
        persist_state()
        refresh_ui()
        show_snack("Catatan Wasit & TTD tersimpan. Kembali ke Papan Skor.")

    ba_back_btn, _, _ = make_btn("Kembali ke Papan Skor", close_berita_acara_fullscreen, icon=ft.Icons.ARROW_BACK, bgcolor="#18FFFFFF", color="#F8FAFC", border_color="#33FFFFFF", height=38, px=12)

    ba_pdf_btn, ba_pdf_txt, ba_pdf_ico = make_btn("Cetak PDF A4", None, icon=ft.Icons.PRINT, bgcolor="#334155", color="#94A3B8", expand=True, height=40)

    def sync_ba_fullscreen():
        pw = getattr(page, "width", None) or 1024
        is_sig_portrait = pw < 760
        if layout_cache["sig_portrait"] != is_sig_portrait:
            layout_cache["sig_portrait"] = is_sig_portrait
            if is_sig_portrait:
                ba_header_host.content = ft.Column(spacing=6, tight=True, controls=[ft.Column(spacing=2, tight=True, controls=[ba_fs_title, ba_fs_subtitle, ba_fs_score_summary]), ft.Row([ba_back_btn])])
                sig_cards_host.content = ft.Column(spacing=8, tight=True, controls=[sig_card_ref, sig_card_red, sig_card_blue])
            else:
                ba_header_host.content = ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[ft.Column(spacing=2, tight=True, expand=True, controls=[ba_fs_title, ba_fs_subtitle, ba_fs_score_summary]), ba_back_btn])
                sig_cards_host.content = ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.START, controls=[sig_card_ref, sig_card_red, sig_card_blue])

        ba_fs_subtitle.value = f"{state['event_name']} • {state['venue_name']} • {state['table_no']} ({state['stage_name']}) • {state['match_mode']} {state['format']}"
        ba_fs_score_summary.value = f"{state['team_a']} [Set {state['sets_a']} | Poin {state['score_a']}]   VS   {state['team_b']} [Set {state['sets_b']} | Poin {state['score_b']}]   •   Status: {state['status_label']}"
        ba_note_tf.value = state["ref_note"]

        locked = not state["match_over"]

        if locked:
            ba_pdf_btn.bgcolor = "#334155"
            ba_pdf_btn.opacity = 0.55
            ba_pdf_txt.color = "#94A3B8"
            ba_pdf_ico.color = "#94A3B8"
        else:
            ba_pdf_btn.bgcolor = "#10B981"
            ba_pdf_btn.opacity = 1.0
            ba_pdf_txt.color = "#052E16"
            ba_pdf_ico.color = "#052E16"

        if locked:
            ttd_lock_banner.bgcolor = "#26F59E0B"
            ttd_lock_banner.border = border_all(1, "#66F59E0B")
            ttd_lock_ico.name = ft.Icons.LOCK_OUTLINE
            ttd_lock_ico.color = "#F59E0B"
            ttd_lock_banner_txt.color = "#E2E8F0"
            ttd_lock_banner_txt.value = "AKSES TANDA TANGAN TERKUNCI — Pertandingan sedang berjalan. Selesaikan pertandingan terlebih dahulu untuk membuka kanvas TTD."
        else:
            ttd_lock_banner.bgcolor = "#2610B981"
            ttd_lock_banner.border = border_all(1, "#6610B981")
            ttd_lock_ico.name = ft.Icons.LOCK_OPEN
            ttd_lock_ico.color = "#10B981"
            ttd_lock_banner_txt.color = "#E2E8F0"
            ttd_lock_banner_txt.value = "PERTANDINGAN SELESAI — Silakan goreskan tanda tangan Wasit, Kapten Merah & Kapten Biru lalu ketuk Sahkan TTD."

        role_meta = {"ref": f"WASIT: {state['ref_name']} ({state['ref_id']})", "red": f"MERAH: {state['red_name']}", "blue": f"BIRU: {state['blue_name']}"}
        for rk, title_str in role_meta.items():
            w = sig_widgets[rk]
            dec = state[f"{rk}_dec"]
            ts_val = state[f"{rk}_ts"]
            w["name_lbl"].value = title_str
            w["agree_box"].visible = not locked
            w["agree_box"].disabled = locked
            w["lock_overlay"].visible = locked
            w["pad_frame"].bgcolor = "#0B1120" if locked else "#FFFFFF"
            if locked:
                w["status_badge_txt"].value = "TERKUNCI"
                w["status_badge_txt"].color = w["accent_hex"]
                w["status_badge"].bgcolor = "#26FFFFFF"
                w["btn_clear"].bgcolor = "#1E293B"
                w["btn_clear"].opacity = 0.5
                w["btn_clear_txt"].color = "#64748B"
                w["btn_clear_ico"].color = "#64748B"
                w["btn_sign"].bgcolor = "#1E293B"
                w["btn_sign"].opacity = 0.75
                w["btn_sign_txt"].value = "Terkunci"
                w["btn_sign_txt"].color = "#CBD5E1"
                w["btn_sign_ico"].name = ft.Icons.LOCK_OUTLINE
                w["btn_sign_ico"].color = "#CBD5E1"
                w["ts_lbl"].value = "Terkunci hingga pertandingan selesai"
            elif dec.startswith("SAH"):
                w["status_badge_txt"].value = "SAH"
                w["status_badge_txt"].color = "#10B981"
                w["status_badge"].bgcolor = "#2610B981"
                w["btn_clear"].bgcolor = "#18FFFFFF"
                w["btn_clear"].opacity = 1.0
                w["btn_clear_txt"].color = "#CBD5E1"
                w["btn_clear_ico"].color = "#CBD5E1"
                w["btn_sign"].bgcolor = "#10B981"
                w["btn_sign"].opacity = 1.0
                w["btn_sign_txt"].value = "Sudah Sah"
                w["btn_sign_txt"].color = "#052E16"
                w["btn_sign_ico"].name = ft.Icons.CHECK_CIRCLE
                w["btn_sign_ico"].color = "#052E16"
                w["ts_lbl"].value = f"Disahkan: {ts_val}"
            else:
                w["status_badge_txt"].value = "BELUM SAH"
                w["status_badge_txt"].color = "#F59E0B"
                w["status_badge"].bgcolor = "#26F59E0B"
                w["btn_clear"].bgcolor = "#18FFFFFF"
                w["btn_clear"].opacity = 1.0
                w["btn_clear_txt"].color = "#CBD5E1"
                w["btn_clear_ico"].color = "#CBD5E1"
                w["btn_sign"].bgcolor = "#10B981"
                w["btn_sign"].opacity = 1.0
                w["btn_sign_txt"].value = "Sahkan TTD"
                w["btn_sign_txt"].color = "#052E16"
                w["btn_sign_ico"].name = ft.Icons.CHECK
                w["btn_sign_ico"].color = "#052E16"
                w["ts_lbl"].value = "Gores tanda tangan di kotak putih lalu ketuk Sahkan"
            rebuild_sig_shapes(rk)

        ba_logs_txt.value = "\n".join(state["logs"][:12]) if state["logs"] else "Belum ada catatan pertandingan."
        ba_archive_hdr.value = f"Arsip Pertandingan Resmi ({len(state['archive'])})"
        ba_archive_col.controls.clear()
        if not state["archive"]:
            ba_archive_col.controls.append(ft.Text("Belum ada pertandingan tersimpan di Arsip Resmi.", size=11, color="#94A3B8"))
        else:
            for idx, rec in enumerate(state["archive"]):
                txt = (
                    f"#{idx + 1} • {rec['timestamp']} • {rec['table_no']}\n"
                    f"{rec['team_a']} [Set {rec['sets_a']}] ({rec['score_a']}) vs {rec['team_b']} [Set {rec['sets_b']}] ({rec['score_b']})\n"
                    f"{rec['status_label']}"
                )
                ba_archive_col.controls.append(
                    ft.Container(
                        bgcolor="#0B1120",
                        border=border_all(1, "#26FFFFFF"),
                        border_radius=8,
                        padding=7,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Text(txt, size=10.5, expand=True, color="#E2E8F0"),
                                make_btn("PDF A4", lambda _, r=rec: send_bridge("export_pdf_a4", r, immediate=True), icon=ft.Icons.PRINT, bgcolor="#10B981", color="#052E16", height=32, font_size=10.5, px=8)[0],
                            ],
                        ),
                    )
                )

    def open_berita_acara_fullscreen(e=None):
        if is_casual():
            show_snack("Berita Acara & TTD resmi hanya aktif pada Mode Resmi.")
            return
        trigger_sfx("click")
        state["ba_fullscreen_open"] = True
        sync_ba_fullscreen()
        refresh_ui()

    def ba_preview(_):
        state["ref_note"] = (ba_note_tf.value or "").strip()
        persist_state()
        open_preview_berita_acara(build_report_payload())

    def ba_export_pdf(_):
        if not state["match_over"]:
            trigger_sfx("sfx_whistle")
            show_snack("Selesaikan pertandingan & sahkan TTD terlebih dahulu sebelum mencetak PDF A4.")
            return
        state["ref_note"] = (ba_note_tf.value or "").strip()
        persist_state()
        send_bridge("export_pdf_a4", build_report_payload(), immediate=True)
        show_snack("Membuka Berita Acara PDF A4 Resmi...")

    ba_pdf_btn.on_click = ba_export_pdf

    def ba_export_json(_):
        state["ref_note"] = (ba_note_tf.value or "").strip()
        persist_state()
        send_bridge("export_json", {"filename": f"Backup_ORADO_{now_wib().strftime('%Y%m%d_%H%M')}.json", "payload": {"current": build_report_payload(), "archive": state["archive"]}}, immediate=True)
        show_snack("Backup JSON diunduh.")

    def ba_export_csv(_):
        send_bridge("export_csv", {"filename": f"Rekap_Turnamen_ORADO_{now_wib().strftime('%Y%m%d')}.csv", "archive": state["archive"] if state["archive"] else [build_report_payload()]}, immediate=True)
        show_snack("Rekap CSV Turnamen diunduh.")

    def ba_import_json(_):
        send_bridge("import_json_trigger", {}, immediate=True)
        show_snack("Pilih file Backup JSON ORADO untuk memulihkan arsip...")

    fullscreen_ba_overlay = ft.Container(
        visible=False,
        expand=True,
        bgcolor="#0B1120",
        padding=10,
        content=ft.Column(
            expand=True,
            spacing=8,
            controls=[
                ft.Container(padding=pad(14, 10, 14, 10), border_radius=14, bgcolor="#111827", border=border_all(1, "#26FFFFFF"), content=ba_header_host),
                ft.Container(
                    expand=True,
                    padding=14,
                    border_radius=14,
                    bgcolor="#111827",
                    border=border_all(1, "#26FFFFFF"),
                    content=ft.Column(
                        expand=True,
                        spacing=10,
                        scroll=ft.ScrollMode.AUTO,
                        controls=[
                            ft.Text("1. Catatan Resmi Wasit:", size=12.5, weight=ft.FontWeight.BOLD, color="#F8FAFC"),
                            ba_preset_row,
                            ba_note_tf,
                            ft.Divider(height=4, color="#26FFFFFF"),
                            ft.Text("2. Pengesahan & Tanda Tangan Digital (Wasit, Tim Merah & Tim Biru):", size=12.5, weight=ft.FontWeight.BOLD, color="#F8FAFC"),
                            ttd_lock_banner,
                            sig_cards_host,
                            ft.Divider(height=4, color="#26FFFFFF"),
                            ft.Text("3. Log Pertandingan Terakhir:", size=12, weight=ft.FontWeight.BOLD, color="#F8FAFC"),
                            ft.Container(bgcolor="#0B1120", border=border_all(1, "#26FFFFFF"), border_radius=10, padding=8, content=ba_logs_txt),
                            ft.Divider(height=4, color="#26FFFFFF"),
                            ba_archive_hdr,
                            ft.Row(
                                spacing=6,
                                controls=[
                                    make_btn("Backup JSON", ba_export_json, icon=ft.Icons.DOWNLOAD, bgcolor="#18FFFFFF", border_color="#26FFFFFF", expand=True, height=34, font_size=11)[0],
                                    make_btn("Import JSON", ba_import_json, icon=ft.Icons.UPLOAD_FILE, bgcolor="#18FFFFFF", border_color="#26FFFFFF", expand=True, height=34, font_size=11)[0],
                                    make_btn("Rekap CSV", ba_export_csv, icon=ft.Icons.TABLE_CHART, bgcolor="#18FFFFFF", border_color="#26FFFFFF", expand=True, height=34, font_size=11)[0],
                                ],
                            ),
                            ba_archive_col,
                        ],
                    ),
                ),
                ft.Container(
                    padding=pad(12, 8, 12, 8),
                    border_radius=14,
                    bgcolor="#111827",
                    border=border_all(1, "#26FFFFFF"),
                    content=ft.Row(
                        spacing=8,
                        controls=[
                            make_btn("Preview", ba_preview, icon=ft.Icons.VISIBILITY, bgcolor="#18FFFFFF", color="#F8FAFC", border_color="#26FFFFFF", expand=True, height=40)[0],
                            ba_pdf_btn,
                            make_btn("Simpan & Kembali", close_berita_acara_fullscreen, icon=ft.Icons.CHECK, bgcolor="#18FFFFFF", color="#10B981", border_color="#26FFFFFF", expand=True, height=40)[0],
                        ],
                    ),
                ),
            ],
        ),
    )

    def toggle_swap_sides(e=None):
        state["swap_sides"] = not state["swap_sides"]
        trigger_sfx("click")
        pos_msg = "Biru Kiri | Merah Kanan" if state["swap_sides"] else "Merah Kiri | Biru Kanan"
        add_log(f"Posisi Meja ditukar: {pos_msg}")
        persist_state()
        refresh_ui()
        show_snack(f"Posisi Meja: {pos_msg}")

    def toggle_capsule(e=None):
        state["capsule_open"] = not state["capsule_open"]
        trigger_sfx("click")
        refresh_ui()

    def select_team(t: str):
        state["active_team"] = t
        trigger_sfx("click", immediate=False)
        refresh_ui()

    def set_1x(e=None):
        state["x2_mode"] = False
        trigger_sfx("click")
        refresh_ui()

    def toggle_2x(e=None):
        state["x2_mode"] = not state["x2_mode"]
        trigger_sfx("sfx_combo" if state["x2_mode"] else "click", immediate=False)
        if state["x2_mode"]:
            trigger_voice("2x", immediate=True)
        else:
            flush_bridge(do_update=False)
        refresh_ui()

    def toggle_balak50(e=None):
        state["balak50_mode"] = not state["balak50_mode"]
        trigger_sfx("sfx_combo" if state["balak50_mode"] else "click", immediate=False)
        if state["balak50_mode"]:
            trigger_voice("balak50", immediate=True)
        else:
            flush_bridge(do_update=False)
        refresh_ui()

    def _exec_apollo(team: str):
        allowed, reason = can_trigger_apollo_for(team)
        if not allowed:
            show_snack(reason)
            return
        tname = state["team_a"] if team == "A" else state["team_b"]
        save_snapshot(f"APOLLO {tname}")
        if team == "A":
            state["sets_a"] = max(state["sets_a"] + 2, 2)
        else:
            state["sets_b"] = max(state["sets_b"] + 2, 2)
        state["capsule_open"] = False
        state["set_summary"].append(
            f"Set {state['set_no']} (Balak {state['balak_num']}-{state['balak_num']}): {state['team_a']} ({state['score_a']}) vs {state['team_b']} ({state['score_b']}) — {tname} [APOLLO 2 SET]"
        )
        add_log(f"APOLLO! {tname} menang mutlak 2 set langsung")
        record_match_completion(team, "APOLLO 2 SET LANGSUNG")
        persist_state()
        refresh_ui()

    def trigger_apollo(e=None):
        team = state["active_team"]
        allowed, reason = can_trigger_apollo_for(team)
        if not allowed:
            trigger_sfx("sfx_whistle")
            show_snack(reason)
            return
        tname = state["team_a"] if team == "A" else state["team_b"]
        confirm_critical_action(
            title="Konfirmasi Kemenangan APOLLO",
            description=f"Yakin nyatakan APOLLO untuk {tname}?\n{tname} langsung dinyatakan menang mutlak 2 set dan pertandingan selesai.",
            confirm_label="Ya, Sah APOLLO",
            on_confirm=lambda: _exec_apollo(team),
            accent_color="#7C3AED",
        )

    def _exec_7balak(team: str):
        side = visual_side_for_team(team)
        trigger_sfx("sfx_7balak", immediate=False)
        trigger_voice("7balak", immediate=True)
        trigger_fx("meteors_7balak", side)
        trigger_lightning(side)
        apply_points(team, 101, "7 BALAK / SERI 7 BATU", ignore_modifiers=True, instant_win_set=True, allow_apollo=False)

    def trigger_7balak(e=None):
        if state["match_over"]:
            return
        team = state["active_team"]
        tname = state["team_a"] if team == "A" else state["team_b"]
        confirm_critical_action(
            title="Konfirmasi 7 BALAK / SERI 7 BATU",
            description=f"Yakin nyatakan 7 BALAK / 1 SERI BATU LENGKAP untuk {tname}?\n{tname} langsung memenangkan Set {state['set_no']} berjalan (tidak berlaku Apollo).",
            confirm_label="Ya, Sah 1 Set",
            on_confirm=lambda: _exec_7balak(team),
            accent_color="#D97706",
        )

    def do_undo(e=None):
        if not state["history"]:
            show_snack("Tidak ada aksi untuk di-Undo.")
            return
        snap = state["history"].pop()
        undone_desc = snap.pop("desc", "Aksi terakhir")
        state.update(snap)
        trigger_sfx("click")
        add_log(f"UNDO: Membatalkan [{undone_desc}]")
        persist_state()
        refresh_ui()
        show_snack(f"Dibatalkan: {undone_desc}")

    def _exec_reset_match():
        save_snapshot("Reset Skor Laga")
        _reset_match_state_only()
        trigger_sfx("intro")
        add_log("RESET LAGA: Skor, Set & Balak kembali ke 0-0")
        persist_state()
        refresh_ui()

    def reset_match(e=None):
        confirm_critical_action(
            title="Konfirmasi Reset Pertandingan",
            description="Semua skor, set, dan balak pembuka pertandingan saat ini akan dikembalikan ke 0. Lanjutkan?",
            confirm_label="Ya, Reset Laga",
            on_confirm=_exec_reset_match,
            accent_color="#DC2626",
        )

    def one_tap_timer(e=None):
        state["timer_sec"] = state["timer_preset"]
        state["warned_10s"] = False
        state["timer_running"] = True
        trigger_sfx("beep")
        refresh_ui()

    def stop_reset_timer(e=None):
        state["timer_running"] = False
        state["timer_sec"] = state["timer_preset"]
        state["warned_10s"] = False
        trigger_sfx("click")
        refresh_ui()

    def toggle_sound(e=None):
        state["sound_on"] = not state["sound_on"]
        if state["sound_on"]:
            trigger_sfx("sfx_big_score", immediate=False)
            trigger_voice("skor_besar", immediate=True)
            show_snack("Suara Wasit & Efek Bunyi AKTIF")
        else:
            show_snack("Suara DIMATIKAN")
        persist_state()
        refresh_ui()

    def toggle_theme(e=None):
        state["daylight"] = not state["daylight"]
        page.theme_mode = ft.ThemeMode.LIGHT if state["daylight"] else ft.ThemeMode.DARK
        trigger_sfx("click")
        persist_state()
        refresh_ui()

    def toggle_spectator_mode(e=None):
        state["spectator_mode"] = not state.get("spectator_mode", False)
        if state["spectator_mode"]:
            state["capsule_open"] = False
        trigger_sfx("click")
        refresh_ui()

    async def timer_worker():
        while True:
            await asyncio.sleep(1.0)
            if not is_casual() and state["timer_running"] and state["timer_sec"] > 0:
                state["timer_sec"] -= 1
                if state["timer_sec"] == 10 and not state["warned_10s"]:
                    state["warned_10s"] = True
                    trigger_voice("10_detik", immediate=True)
                if 1 <= state["timer_sec"] <= 3:
                    trigger_sfx("tick_321", immediate=True)
                if state["timer_sec"] == 0:
                    state["timer_running"] = False
                    trigger_sfx("sfx_whistle", immediate=False)
                    trigger_voice("waktu_habis", immediate=True)
                    add_log("WAKTU GILIRAN HABIS")
                    persist_state()
                    refresh_ui()
                    open_timeout_violation_dialog()
                    continue

                sec_now = state["timer_sec"]
                run_timer_txt.value = format_clock(sec_now)
                if sec_now <= 10:
                    run_timer_pill.bgcolor = "#DC2626"
                    run_timer_pill.border = border_all(2, "#FCA5A5")
                    run_timer_txt.color = "#FFFFFF"
                else:
                    run_timer_pill.bgcolor = "#059669"
                    run_timer_pill.border = border_all(2, "#6EE7B7")
                    run_timer_txt.color = "#FFFFFF"
                try:
                    run_timer_pill.update()
                except Exception:
                    refresh_ui()

    # =========================================================================
    # HEADER
    # =========================================================================
    domino_left_box, domino_left_dots = make_domino_half(dot_size=5, cell_size=23)
    domino_right_box, domino_right_dots = make_domino_half(dot_size=5, cell_size=23)
    domino_tile_badge = ft.Container(
        on_click=open_balak_dialog,
        ink=True,
        tooltip="Balak Pembuka (bergeser otomatis tiap ronde normal, diam saat pelanggaran)",
        bgcolor="#F8FAFC",
        border_radius=5,
        border=border_all(1.5, "#64748B"),
        padding=pad(3, 2, 3, 2),
        content=ft.Row(
            spacing=3,
            tight=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[domino_left_box, ft.Container(width=1.5, height=20, bgcolor="#64748B"), domino_right_box],
        ),
    )

    event_title_lbl = ft.Text("KEJUARAAN DOMINO ORADO", size=13.5, weight=ft.FontWeight.W_900, color="#F8FAFC", max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
    stage_badge_txt = ft.Text("PENYISIHAN", size=10, weight=ft.FontWeight.W_900, color="#FFFFFF")
    stage_badge_box = ft.Container(
        bgcolor="#0284C7",
        border_radius=5,
        padding=pad(7, 2, 7, 2),
        on_click=open_stage_dialog,
        ink=True,
        tooltip="Klik untuk memilih babak pertandingan",
        content=stage_badge_txt,
    )
    table_badge_txt = ft.Text("MEJA 01 • BO3", size=10, weight=ft.FontWeight.BOLD, color="#FDE047")
    table_badge_box = ft.Container(bgcolor="#1E293B", border=border_all(1, "#475569"), border_radius=5, padding=pad(7, 2, 7, 2), content=table_badge_txt)

    casual_session_txt = ft.Text("SESI: 0 - 0", size=11, weight=ft.FontWeight.W_900, color="#FDE047")
    casual_reset_pill, _, _ = make_btn("Reset", reset_casual_session, icon=ft.Icons.REFRESH, bgcolor="#78350F", color="#FDE047", height=28, font_size=10.5, icon_size=14, radius=6, px=8)
    casual_session_group = ft.Container(
        visible=False,
        padding=pad(8, 2, 4, 2),
        border_radius=999,
        bgcolor="#1C1917",
        border=border_all(1, "#D97706"),
        content=ft.Row(spacing=6, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[ft.Icon(ft.Icons.LOCAL_CAFE, size=14, color="#F59E0B"), casual_session_txt, casual_reset_pill]),
    )

    swap_pill, swap_lbl, swap_ico = make_btn("Tukar", toggle_swap_sides, icon=ft.Icons.SWAP_HORIZ, bgcolor="transparent", color="#E2E8F0", height=32, font_size=11.5, icon_size=15, radius=999, px=10)
    sound_pill, sound_lbl, sound_ico = make_btn("Suara", toggle_sound, icon=ft.Icons.VOLUME_UP, bgcolor="#10B981", color="#052E16", height=32, font_size=11.5, icon_size=15, radius=999, px=10)

    hdr_capsule_settings = ft.Container(
        padding=pad(4, 3, 4, 3),
        border_radius=999,
        bgcolor="#33FFFFFF",
        border=border_all(1, "#40FFFFFF"),
        content=ft.Row(spacing=2, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[swap_pill, sound_pill]),
    )

    sanksi_pill, sanksi_lbl, sanksi_ico = make_btn("Sanksi", open_pelanggaran_dialog, icon=ft.Icons.GAVEL, bgcolor="transparent", color="#93C5FD", height=32, font_size=11.5, icon_size=15, radius=999, px=10)
    ba_pill, ba_lbl, ba_ico = make_btn("B.Acara", open_berita_acara_fullscreen, icon=ft.Icons.ASSIGNMENT, bgcolor="transparent", color="#FDE047", height=32, font_size=11.5, icon_size=15, radius=999, px=10)
    pasal_hdr_pill, pasal_lbl, pasal_ico = make_btn("Pasal", open_pasal_dialog, icon=ft.Icons.MENU_BOOK, bgcolor="transparent", color="#CBD5E1", height=32, font_size=11.5, icon_size=15, radius=999, px=10)
    setup_pill, setup_lbl, setup_ico = make_btn("Menu", open_setup_dialog, icon=ft.Icons.SETTINGS, bgcolor="transparent", color="#CBD5E1", height=32, font_size=11.5, icon_size=15, radius=999, px=10)

    hdr_capsule_actions = ft.Container(
        padding=pad(4, 3, 4, 3),
        border_radius=999,
        bgcolor="#33FFFFFF",
        border=border_all(1, "#40FFFFFF"),
        content=ft.Row(spacing=2, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[sanksi_pill, ba_pill, pasal_hdr_pill, setup_pill]),
    )

    emblem_badge = ft.Container(
        width=40,
        height=40,
        border_radius=9,
        bgcolor="#FFFFFF",
        border=border_all(1.5, "#F59E0B"),
        padding=2,
        alignment=ft.alignment.center,
        content=load_orado_logo_control(),
    )

    top_left_info = ft.Row(
        spacing=9,
        expand=True,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            emblem_badge,
            ft.Column(
                spacing=3,
                tight=True,
                expand=True,
                horizontal_alignment=ft.CrossAxisAlignment.START,
                controls=[
                    ft.Row(spacing=6, scroll=ft.ScrollMode.AUTO, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[event_title_lbl, stage_badge_box, table_badge_box]),
                    domino_tile_badge,
                ],
            ),
        ],
    )

    top_right_controls = ft.Row(
        spacing=8,
        tight=True,
        scroll=ft.ScrollMode.AUTO,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[casual_session_group, hdr_capsule_settings, hdr_capsule_actions],
    )

    top_bar = ft.Container(padding=pad(12, 8, 12, 8), border_radius=16, bgcolor="#B80B111E", border=border_all(1, "#33FFFFFF"))

    # =========================================================================
    # PAPAN SKOR 50/50
    # =========================================================================
    set_badge_a_txt = ft.Text("SET 0", size=13, weight=ft.FontWeight.W_900, color="#FFFFFF")
    set_badge_b_txt = ft.Text("SET 0", size=13, weight=ft.FontWeight.W_900, color="#FFFFFF")

    crit_badge_a = ft.Container(bgcolor="#DC2626", border=border_all(1, "#FCA5A5"), padding=pad(9, 4, 9, 4), border_radius=10, visible=False, content=ft.Row(spacing=4, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[ft.Icon(ft.Icons.WHATSHOT, size=14, color="#FDE047"), ft.Text("KRITIS >= 85", size=11, weight=ft.FontWeight.W_900, color="#FFFFFF")]))
    crit_badge_b = ft.Container(bgcolor="#DC2626", border=border_all(1, "#FCA5A5"), padding=pad(9, 4, 9, 4), border_radius=10, visible=False, content=ft.Row(spacing=4, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[ft.Icon(ft.Icons.WHATSHOT, size=14, color="#FDE047"), ft.Text("KRITIS >= 85", size=11, weight=ft.FontWeight.W_900, color="#FFFFFF")]))

    aktif_badge_a = ft.Container(bgcolor="#991B1B", border=border_all(1.5, "#FCA5A5"), padding=pad(10, 4, 10, 4), border_radius=10, visible=True, content=ft.Row(spacing=5, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[ft.Icon(ft.Icons.CIRCLE, size=9, color="#FDE047"), ft.Text("AKTIF INPUT", size=11, weight=ft.FontWeight.W_900, color="#FFFFFF")]))
    aktif_badge_b = ft.Container(bgcolor="#1E40AF", border=border_all(1.5, "#93C5FD"), padding=pad(10, 4, 10, 4), border_radius=10, visible=False, content=ft.Row(spacing=5, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[ft.Icon(ft.Icons.CIRCLE, size=9, color="#FDE047"), ft.Text("AKTIF INPUT", size=11, weight=ft.FontWeight.W_900, color="#FFFFFF")]))

    team_a_lbl = ft.Text("TIM MERAH", size=24, weight=ft.FontWeight.W_900, color="#FFFFFF", text_align=ft.TextAlign.CENTER)
    roster_a_lbl = ft.Text("Pemain M1 & Pemain M2", size=13, weight=ft.FontWeight.BOLD, color="#FEE2E2", text_align=ft.TextAlign.CENTER)
    score_a_lbl = ft.Text("0", size=135, weight=ft.FontWeight.W_900, color="#FFFFFF")
    sisa_a_lbl = ft.Text("Target 101 · Sisa 101", size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF")
    sisa_a_box = ft.Container(content=sisa_a_lbl, bgcolor="#5C1318", border=border_all(1.5, "#FCA5A5"), padding=pad(18, 6, 18, 6), border_radius=14)

    team_b_lbl = ft.Text("TIM BIRU", size=24, weight=ft.FontWeight.W_900, color="#FFFFFF", text_align=ft.TextAlign.CENTER)
    roster_b_lbl = ft.Text("Pemain B1 & Pemain B2", size=13, weight=ft.FontWeight.BOLD, color="#DBEAFE", text_align=ft.TextAlign.CENTER)
    score_b_lbl = ft.Text("0", size=135, weight=ft.FontWeight.W_900, color="#FFFFFF")
    sisa_b_lbl = ft.Text("Target 101 · Sisa 101", size=13, weight=ft.FontWeight.BOLD, color="#FFFFFF")
    sisa_b_box = ft.Container(content=sisa_b_lbl, bgcolor="#172A56", border=border_all(1.5, "#93C5FD"), padding=pad(18, 6, 18, 6), border_radius=14)

    prog_a_fill = ft.Container(height=10, bgcolor="#FFFFFF", border_radius=5, expand=1, visible=False)
    prog_a_rest = ft.Container(height=10, bgcolor="transparent", expand=100)
    prog_a_track = ft.Container(height=10, border_radius=5, bgcolor="#3B0707", content=ft.Row(spacing=0, controls=[prog_a_fill, prog_a_rest]))

    prog_b_fill = ft.Container(height=10, bgcolor="#FFFFFF", border_radius=5, expand=1, visible=False)
    prog_b_rest = ft.Container(height=10, bgcolor="transparent", expand=100)
    prog_b_track = ft.Container(height=10, border_radius=5, bgcolor="#0A1633", content=ft.Row(spacing=0, controls=[prog_b_fill, prog_b_rest]))

    card_a = ft.Container(
        padding=14,
        border_radius=18,
        gradient=ft.LinearGradient(begin=ft.alignment.top_left, end=ft.alignment.bottom_right, colors=["#DC2626", "#991B1B", "#450A0A"]),
        border=border_all(2.5, "#FFFFFF"),
        content=ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Row(spacing=6, controls=[crit_badge_a]), aktif_badge_a]),
                ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2, tight=True, controls=[team_a_lbl, roster_a_lbl, score_a_lbl, sisa_a_box]),
                prog_a_track,
            ],
        ),
    )

    card_b = ft.Container(
        padding=14,
        border_radius=18,
        gradient=ft.LinearGradient(begin=ft.alignment.top_left, end=ft.alignment.bottom_right, colors=["#2563EB", "#1E3A8A", "#0F172A"]),
        border=border_all(1, "#1E40AF"),
        content=ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, controls=[ft.Row(spacing=6, controls=[crit_badge_b]), aktif_badge_b]),
                ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2, tight=True, controls=[team_b_lbl, roster_b_lbl, score_b_lbl, sisa_b_box]),
                prog_b_track,
            ],
        ),
    )

    panel_a = ft.GestureDetector(expand=True, on_tap=lambda _: select_team("A"), content=card_a)
    panel_b = ft.GestureDetector(expand=True, on_tap=lambda _: select_team("B"), content=card_b)

    center_set_ico = ft.Icon(ft.Icons.EMOJI_EVENTS, size=18, color="#FDE047")
    center_set_txt = ft.Text("SET 0 - 0", size=15, weight=ft.FontWeight.W_900, color="#FDE047")
    center_set_pill = ft.Container(
        bgcolor="#CC0F172A",
        border=border_all(1.8, "#F59E0B"),
        border_radius=999,
        padding=pad(18, 8, 18, 8),
        content=ft.Row(spacing=6, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[center_set_ico, center_set_txt]),
    )
    balak_center_txt = ft.Text("R1 BALAK 0-0", size=10.5, weight=ft.FontWeight.W_800, color="#E2E8F0")
    balak_center_pill = ft.Container(
        bgcolor="#B80F172A",
        border=border_all(1, "#33FFFFFF"),
        border_radius=999,
        padding=pad(10, 3, 10, 3),
        on_click=open_balak_dialog,
        ink=True,
        content=balak_center_txt,
    )
    center_stack = ft.Column(
        tight=True,
        spacing=4,
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[center_set_pill, balak_center_pill],
    )

    cards_host = ft.Container(expand=True)
    arena_stack = ft.Stack(expand=True, alignment=ft.alignment.center, controls=[cards_host, center_stack])

    # =========================================================================
    # BAR BAWAH & LACI INPUT
    # =========================================================================
    x1_pill, x1_txt, _ = make_btn("1x", set_1x, bgcolor="#10B981", color="#052E16", height=32, width=48, font_size=12, radius=999, px=6)
    x2_pill, x2_txt, _ = make_btn("2x Ujung", toggle_2x, bgcolor="transparent", color="#CBD5E1", height=32, px=12, font_size=11.5, radius=999)
    b50_pill, b50_txt, _ = make_btn("+50 Balak", toggle_balak50, bgcolor="transparent", color="#CBD5E1", height=32, px=12, font_size=11.5, radius=999)

    mod_capsule = ft.Container(
        padding=pad(4, 3, 4, 3),
        border_radius=999,
        bgcolor="#18FFFFFF",
        border=border_all(1, "#26FFFFFF"),
        content=ft.Row(spacing=2, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[x1_pill, x2_pill, b50_pill]),
    )

    active_team_dot = ft.Icon(ft.Icons.CIRCLE, size=9, color="#FCA5A5")
    active_team_indicator_txt = ft.Text("TIM MERAH", size=11.5, weight=ft.FontWeight.W_900, color="#FCA5A5", max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
    active_team_indicator = ft.Container(
        height=38,
        padding=pad(14, 0, 14, 0),
        border_radius=999,
        bgcolor="#B8450A0A",
        border=border_all(1.5, "#99F87171"),
        alignment=ft.alignment.center,
        content=ft.Row(spacing=6, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[active_team_dot, active_team_indicator_txt]),
    )

    run_timer_pill, run_timer_txt, _ = make_btn(
        "00:30",
        one_tap_timer,
        icon=None,
        bgcolor="#CC0F172A",
        color="#FFFFFF",
        border_color="#10B981",
        border_width=2,
        height=38,
        width=92,
        font_size=16,
        radius=999,
        px=12,
        tooltip="Klik: Mulai / langsung reset & ulang dari awal",
    )
    stop_timer_pill, _, stop_timer_ico = make_btn(
        "",
        stop_reset_timer,
        icon=ft.Icons.STOP,
        bgcolor="#B81E293B",
        color="#FDE047",
        border_color="#40FFFFFF",
        height=38,
        width=38,
        icon_size=18,
        radius=999,
        px=2,
        tooltip="Hentikan timer (istirahat / protes)",
    )
    timer_row = ft.Row(spacing=8, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[run_timer_pill, stop_timer_pill])

    undo_pill, undo_txt, undo_ico = make_btn("0", do_undo, icon=ft.Icons.UNDO, bgcolor="#B81E293B", color="#E2E8F0", border_color="#40FFFFFF", height=38, font_size=12, icon_size=17, radius=999, px=12, tooltip="Batalkan aksi terakhir")
    capsule_toggle_pill, capsule_toggle_txt, capsule_toggle_ico = make_btn("Input", toggle_capsule, icon=ft.Icons.KEYBOARD_ARROW_UP, bgcolor="#0284C7", color="#FFFFFF", height=38, font_size=12, icon_size=19, radius=999, px=14, tooltip="Buka / Tutup papan input poin")

    bottom_header_host = ft.Container()

    beradu_pill, beradu_lbl, beradu_ico = make_btn("Beradu", open_beradu_dialog, icon=ft.Icons.COMPARE_ARROWS, bgcolor="transparent", color="#38BDF8", height=32, px=12, font_size=11.5, radius=999)
    btn_7balak, b7_lbl, b7_ico = make_btn("7 Balak", trigger_7balak, icon=ft.Icons.STAR_ROUNDED, bgcolor="transparent", color="#F59E0B", height=32, px=12, font_size=11.5, radius=999)
    apollo_pill, apollo_lbl, apollo_ico = make_btn("Apollo", trigger_apollo, icon=ft.Icons.BOLT_ROUNDED, bgcolor="transparent", color="#A78BFA", height=32, px=12, font_size=11.5, radius=999)

    special_capsule = ft.Container(
        padding=pad(4, 3, 4, 3),
        border_radius=999,
        bgcolor="#18FFFFFF",
        border=border_all(1, "#26FFFFFF"),
        content=ft.Row(spacing=2, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[beradu_pill, btn_7balak, apollo_pill]),
    )

    capsule_row_mods = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        wrap=True,
        controls=[mod_capsule, special_capsule],
    )

    quick_pts_list = [5, 10, 15, 20, 25, 30]
    quick_pt_ctrls = []
    for p_val in quick_pts_list:
        qb, qt, _ = make_btn(f"+{p_val}", lambda _, pv=p_val: apply_points(state["active_team"], pv, f"POIN +{pv}"), bgcolor="#DC2626", color="#FFFFFF", border_color="#33FFFFFF", height=42, expand=True, font_size=15, radius=12, px=2)
        quick_pt_ctrls.append((qb, qt))
    capsule_row_quick = ft.Row(spacing=8, controls=[qb for qb, _ in quick_pt_ctrls])

    manual_1_13_ctrls = []
    for m_val in range(1, 14):
        mb, mt, _ = make_btn(f"+{m_val}", lambda _, mv=m_val: apply_points(state["active_team"], mv, f"POIN +{mv}"), bgcolor="#18FFFFFF", color="#E2E8F0", border_color="#26FFFFFF", height=34, expand=True, font_size=12, radius=10, px=2)
        manual_1_13_ctrls.append((mb, mt))

    capsule_row_units_top = ft.Row(spacing=6, controls=[mb for mb, _ in manual_1_13_ctrls])
    capsule_row_units_bot = ft.Row(spacing=6, visible=False, controls=[])
    capsule_row_units = ft.Column(spacing=6, tight=True, controls=[capsule_row_units_top, capsule_row_units_bot])

    typed_pts_tf = ft.TextField(
        hint_text="Ketik poin...",
        border=ft.InputBorder.NONE,
        expand=True,
        dense=True,
        text_size=12.5,
        content_padding=pad(12, 6, 8, 6),
        bgcolor="transparent",
        keyboard_type=ft.KeyboardType.NUMBER,
    )

    def submit_typed_pts(e=None):
        raw = (typed_pts_tf.value or "").strip()
        try:
            v = int(raw)
        except ValueError:
            show_snack("Ketik angka poin bulat (contoh: 17).")
            return
        if v <= 0:
            show_snack("Angka poin harus lebih dari 0.")
            return
        typed_pts_tf.value = ""
        apply_points(state["active_team"], v, f"INPUT KETIK (+{v})")

    typed_pts_tf.on_submit = submit_typed_pts

    btn_add_typed, _, _ = make_btn("", submit_typed_pts, icon=ft.Icons.ADD, bgcolor="#10B981", color="#052E16", width=40, height=34, icon_size=18, radius=9, px=0, tooltip="Tambah poin manual")
    manual_capsule = ft.Container(
        width=210,
        height=40,
        padding=pad(2, 2, 3, 2),
        border_radius=12,
        bgcolor="#18FFFFFF",
        border=border_all(1, "#26FFFFFF"),
        content=ft.Row(spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[typed_pts_tf, btn_add_typed]),
    )

    btn_kalk, kalk_lbl, kalk_ico = make_btn("Kalkulator", open_kalkulator_dialog, icon=ft.Icons.CALCULATE_OUTLINED, bgcolor="#18FFFFFF", color="#E2E8F0", border_color="#26FFFFFF", height=40, font_size=12, px=14, radius=12)
    btn_koreksi, kor_lbl, kor_ico = make_btn("Koreksi", open_koreksi_dialog, icon=ft.Icons.EDIT_OUTLINED, bgcolor="#18FFFFFF", color="#E2E8F0", border_color="#26FFFFFF", height=40, font_size=12, px=14, radius=12)
    btn_reset_laga, rst_lbl, rst_ico = make_btn("Reset", reset_match, icon=ft.Icons.REFRESH_ROUNDED, bgcolor="#18FFFFFF", color="#F87171", border_color="#26FFFFFF", height=40, font_size=12, px=14, radius=12)

    capsule_row_tools_host = ft.Container()
    capsule_drawer = ft.Container(
        visible=False,
        padding=pad(0, 8, 0, 2),
        content=ft.Column(spacing=9, tight=True, controls=[capsule_row_mods, capsule_row_quick, capsule_row_units, capsule_row_tools_host]),
    )
    bottom_deck = ft.Container(
        padding=pad(12, 9, 12, 9),
        border_radius=16,
        bgcolor="#B8090D16",
        border=border_all(1, "#33FFFFFF"),
        content=ft.Column(spacing=6, tight=True, controls=[bottom_header_host, capsule_drawer]),
    )

    main_board_view = ft.Column(expand=True, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[top_bar, arena_stack, bottom_deck])

    aurora_backdrop = ft.Container(
        expand=True,
        padding=8,
        gradient=ft.LinearGradient(
            begin=ft.alignment.top_left,
            end=ft.alignment.bottom_right,
            colors=["#060A12", "#0F172A", "#1E1B4B", "#0B132B"],
        ),
        content=ft.Stack(expand=True, controls=[main_board_view, fullscreen_ba_overlay]),
    )

    def refresh_ui():
        day = state["daylight"]
        if day:
            aurora_backdrop.gradient = ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=["#E2E8F0", "#CBD5E1"],
            )
            page.bgcolor = "#CBD5E1"
        else:
            aurora_backdrop.gradient = ft.LinearGradient(
                begin=ft.alignment.top_left,
                end=ft.alignment.bottom_right,
                colors=["#060A12", "#0F172A", "#1E1B4B", "#0B132B"],
            )
            page.bgcolor = "#060A12"

        if state["ba_fullscreen_open"]:
            main_board_view.visible = False
            fullscreen_ba_overlay.visible = True
            sync_ba_fullscreen()
            flush_bridge(do_update=False)
            page.update()
            return

        main_board_view.visible = True
        fullscreen_ba_overlay.visible = False

        casual = is_casual()
        is_spec = state.get("spectator_mode", False)
        hdr_capsule_actions.visible = not is_spec
        bottom_deck.visible = not is_spec

        b_num = state["balak_num"]
        set_domino_half(domino_left_dots, b_num)
        set_domino_half(domino_right_dots, b_num)

        pw = getattr(page, "width", None) or 1024
        ph = getattr(page, "height", None) or 768

        is_ultra_short_h = ph < 430
        is_compact_h = ph < 540
        is_narrow_w = pw < 860
        is_top_stacked = (pw < 1000) and not is_compact_h
        is_bottom_stacked = (pw < 600) and not is_compact_h
        is_open = state["capsule_open"]

        ordered_cards = [panel_b, panel_a] if state["swap_sides"] else [panel_a, panel_b]
        swap_pill.visible = True

        bars_key = (is_top_stacked, is_bottom_stacked)
        if layout_cache["bars"] != bars_key:
            layout_cache["bars"] = bars_key
            if is_top_stacked:
                top_bar.content = ft.Column(spacing=7, tight=True, controls=[top_left_info, top_right_controls])
            else:
                top_bar.content = ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[top_left_info, top_right_controls])

            if is_bottom_stacked:
                bottom_header_host.content = ft.Column(
                    spacing=8,
                    tight=True,
                    controls=[
                        ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[active_team_indicator, ft.Row(spacing=8, tight=True, controls=[undo_pill, capsule_toggle_pill])]),
                        ft.Row(alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[timer_row]),
                    ],
                )
            else:
                bottom_header_host.content = ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Row(spacing=10, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[active_team_indicator, timer_row]),
                        ft.Row(spacing=10, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[undo_pill, capsule_toggle_pill]),
                    ],
                )

        if layout_cache["tools_narrow"] != is_narrow_w:
            layout_cache["tools_narrow"] = is_narrow_w
            if is_narrow_w:
                capsule_row_tools_host.content = ft.Column(
                    spacing=6,
                    tight=True,
                    controls=[
                        manual_capsule,
                        ft.Row(spacing=6, controls=[btn_kalk, btn_koreksi, btn_reset_laga]),
                    ],
                )
            else:
                capsule_row_tools_host.content = ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        manual_capsule,
                        ft.Row(spacing=8, tight=True, controls=[btn_kalk, btn_koreksi, btn_reset_laga]),
                    ],
                )

        layout_key = (state["swap_sides"],)
        if layout_cache["key"] != layout_key:
            layout_cache["key"] = layout_key
            cards_host.content = ft.Row(expand=True, spacing=8, vertical_alignment=ft.CrossAxisAlignment.STRETCH, controls=ordered_cards)

        aurora_backdrop.padding = 2 if is_ultra_short_h else 8
        main_board_view.spacing = 2 if is_ultra_short_h else 8
        roster_a_lbl.visible = not is_ultra_short_h
        roster_b_lbl.visible = not is_ultra_short_h

        if is_ultra_short_h:
            card_pad = 4
            team_sz, roster_sz = 13, 9
            score_sz = 34 if is_open else 64
            sisa_sz, set_b_sz, c_set_sz = 9, 9, 10
            sisa_pad = pad(8, 2, 8, 2)
            top_bar.padding = pad(6, 2, 6, 2)
            bottom_deck.padding = pad(6, 2, 6, 2)
            balak_center_pill.visible = not is_open
            prog_a_track.visible = False
            prog_b_track.visible = False
            card_a.content.alignment = ft.MainAxisAlignment.CENTER
            card_b.content.alignment = ft.MainAxisAlignment.CENTER
            capsule_drawer.padding = pad(0, 4, 0, 2)
            capsule_drawer.content.spacing = 4
            capsule_row_quick.spacing = 5
            capsule_row_units.spacing = 4
            capsule_row_units_top.spacing = 4
            capsule_row_units_bot.spacing = 4
            for qb, _ in quick_pt_ctrls:
                qb.height = 30
            for mb, _ in manual_1_13_ctrls:
                mb.height = 26
        elif is_compact_h:
            card_pad = 6
            team_sz, roster_sz = 14, 10
            score_sz = 38 if is_open else 56
            sisa_sz, set_b_sz, c_set_sz = 9.5, 10, 11
            sisa_pad = pad(10, 2, 10, 2)
            top_bar.padding = pad(8, 4, 8, 4)
            bottom_deck.padding = pad(8, 4, 8, 4)
            balak_center_pill.visible = not is_open
            prog_a_track.visible = True
            prog_b_track.visible = True
            card_a.content.alignment = ft.MainAxisAlignment.SPACE_BETWEEN
            card_b.content.alignment = ft.MainAxisAlignment.SPACE_BETWEEN
            capsule_drawer.padding = pad(0, 6, 0, 2)
            capsule_drawer.content.spacing = 6
            capsule_row_quick.spacing = 6
            capsule_row_units.spacing = 5
            capsule_row_units_top.spacing = 5
            capsule_row_units_bot.spacing = 5
            for qb, _ in quick_pt_ctrls:
                qb.height = 36
            for mb, _ in manual_1_13_ctrls:
                mb.height = 30
        elif pw >= 1200 and ph >= 650:
            card_pad = 12 if is_open else 18
            team_sz = 22 if is_open else 28
            roster_sz = 12 if is_open else 14
            score_sz = 82 if is_open else 165
            sisa_sz = 11.5 if is_open else 14
            set_b_sz, c_set_sz = 14, 17
            sisa_pad = pad(16, 4, 16, 4) if is_open else pad(22, 7, 22, 7)
            top_bar.padding = pad(12, 8, 12, 8)
            bottom_deck.padding = pad(12, 9, 12, 9)
            balak_center_pill.visible = True
            prog_a_track.visible = True
            prog_b_track.visible = True
            card_a.content.alignment = ft.MainAxisAlignment.SPACE_BETWEEN
            card_b.content.alignment = ft.MainAxisAlignment.SPACE_BETWEEN
            capsule_drawer.padding = pad(0, 8, 0, 2)
            capsule_drawer.content.spacing = 9
            capsule_row_quick.spacing = 8
            capsule_row_units.spacing = 6
            capsule_row_units_top.spacing = 6
            capsule_row_units_bot.spacing = 6
            for qb, _ in quick_pt_ctrls:
                qb.height = 42
            for mb, _ in manual_1_13_ctrls:
                mb.height = 34
        else:
            card_pad = 10 if is_open else 14
            team_sz = 20 if is_open else 24
            roster_sz = 11 if is_open else 13
            score_sz = 68 if is_open else 135
            sisa_sz = 11 if is_open else 13
            set_b_sz, c_set_sz = 13, 15
            sisa_pad = pad(14, 3, 14, 3) if is_open else pad(18, 6, 18, 6)
            top_bar.padding = pad(12, 8, 12, 8)
            bottom_deck.padding = pad(12, 9, 12, 9)
            balak_center_pill.visible = True
            prog_a_track.visible = True
            prog_b_track.visible = True
            card_a.content.alignment = ft.MainAxisAlignment.SPACE_BETWEEN
            card_b.content.alignment = ft.MainAxisAlignment.SPACE_BETWEEN
            capsule_drawer.padding = pad(0, 8, 0, 2)
            capsule_drawer.content.spacing = 9
            capsule_row_quick.spacing = 8
            capsule_row_units.spacing = 6
            capsule_row_units_top.spacing = 6
            capsule_row_units_bot.spacing = 6
            for qb, _ in quick_pt_ctrls:
                qb.height = 42
            for mb, _ in manual_1_13_ctrls:
                mb.height = 34

        card_a.padding = card_pad
        card_b.padding = card_pad
        team_a_lbl.size = team_sz
        team_b_lbl.size = team_sz
        roster_a_lbl.size = roster_sz
        roster_b_lbl.size = roster_sz
        score_a_lbl.size = score_sz
        score_b_lbl.size = score_sz
        sisa_a_lbl.size = sisa_sz
        sisa_b_lbl.size = sisa_sz
        sisa_a_box.padding = sisa_pad
        sisa_b_box.padding = sisa_pad
        set_badge_a_txt.size = set_b_sz
        set_badge_b_txt.size = set_b_sz
        center_set_txt.size = c_set_sz
        center_set_ico.size = c_set_sz + 3

        if is_narrow_w:
            capsule_row_units_top.controls = [mb for mb, _ in manual_1_13_ctrls[:7]]
            capsule_row_units_bot.controls = [mb for mb, _ in manual_1_13_ctrls[7:]]
            capsule_row_units_bot.visible = True
        else:
            capsule_row_units_top.controls = [mb for mb, _ in manual_1_13_ctrls]
            capsule_row_units_bot.visible = False

        glass_bar_bg = "#D9F1F5F9" if day else "#A60B111E"
        glass_bar_bd = "#94A3B8" if day else "#33FFFFFF"
        glass_cap_bg = "#E2E8F0" if day else "#800F172A"
        glass_cap_bd = "#94A3B8" if day else "#38FFFFFF"

        top_bar.bgcolor = glass_bar_bg
        top_bar.border = border_all(1, glass_bar_bd)
        emblem_badge.bgcolor = "#FFFFFF"

        hdr_capsule_settings.bgcolor = glass_cap_bg
        hdr_capsule_settings.border = border_all(1, glass_cap_bd)
        hdr_capsule_actions.bgcolor = glass_cap_bg
        hdr_capsule_actions.border = border_all(1, glass_cap_bd)
        mod_capsule.bgcolor = glass_cap_bg
        mod_capsule.border = border_all(1, glass_cap_bd)
        special_capsule.bgcolor = glass_cap_bg
        special_capsule.border = border_all(1, glass_cap_bd)
        manual_capsule.bgcolor = glass_cap_bg
        manual_capsule.border = border_all(1, glass_cap_bd)

        for ub, ul, ui, ucol in [
            (btn_kalk, kalk_lbl, kalk_ico, "#0F172A" if day else "#E2E8F0"),
            (btn_koreksi, kor_lbl, kor_ico, "#0F172A" if day else "#E2E8F0"),
            (btn_reset_laga, rst_lbl, rst_ico, "#DC2626" if day else "#F87171"),
        ]:
            ub.bgcolor = glass_cap_bg
            ub.border = border_all(1, glass_cap_bd)
            ul.color = ucol
            ui.color = ucol

        beradu_lbl.color = "#0F172A" if day else "#F8FAFC"
        b7_lbl.color = "#0F172A" if day else "#F8FAFC"

        apollo_ok, apollo_reason = can_trigger_apollo_for(state["active_team"])
        apollo_pill.opacity = 1.0 if apollo_ok else 0.38
        apollo_pill.tooltip = "Kemenangan mutlak Apollo (2 set)" if apollo_ok else apollo_reason
        apollo_lbl.color = ("#0F172A" if day else "#F8FAFC") if apollo_ok else "#64748B"
        apollo_ico.color = "#A78BFA" if apollo_ok else "#64748B"

        event_title_lbl.value = "MODE SANTAI — DOMINO 101" if casual else state["event_name"]
        event_title_lbl.color = "#0F172A" if day else "#F8FAFC"
        stage_badge_box.visible = not casual
        stage_badge_txt.value = state["stage_name"]
        table_badge_txt.value = f"{state['match_mode']} • {state['format']}" if casual else f"{state['table_no']} • {state['format']}"
        table_badge_box.bgcolor = "#B3E2E8F0" if day else "#801E293B"
        table_badge_box.border = border_all(1, "#94A3B8" if day else "#475569")
        table_badge_txt.color = "#0F172A" if day else "#FDE047"

        timer_row.visible = not casual
        ba_pill.visible = not casual
        casual_session_group.visible = casual
        casual_session_group.bgcolor = "#CCFFFBEB" if day else "#991C1917"
        casual_session_txt.color = "#B45309" if day else "#FDE047"
        casual_session_txt.value = f"SESI: {state['casual_wins_a']} - {state['casual_wins_b']}"

        swap_lbl.color = "#0F172A" if day else "#E2E8F0"
        swap_ico.color = swap_lbl.color

        sound_pill.bgcolor = "#10B981" if state["sound_on"] else "transparent"
        sound_lbl.value = "Suara" if state["sound_on"] else "Bisu"
        sound_lbl.color = "#052E16" if state["sound_on"] else ("#475569" if day else "#94A3B8")
        sound_ico.name = ft.Icons.VOLUME_UP if state["sound_on"] else ft.Icons.VOLUME_OFF
        sound_ico.color = sound_lbl.color

        for b_lbl, b_ico, dark_col in [(sanksi_lbl, sanksi_ico, "#93C5FD"), (ba_lbl, ba_ico, "#FDE047"), (pasal_lbl, pasal_ico, "#CBD5E1"), (setup_lbl, setup_ico, "#CBD5E1")]:
            b_lbl.color = "#0F172A" if day else dark_col
            b_ico.color = b_lbl.color

        center_set_pill.bgcolor = "#F8FAFC" if day else "#B80F172A"
        center_set_pill.border = border_all(1.8, "#64748B" if day else "#F59E0B")
        center_set_txt.color = "#0F172A" if day else "#FDE047"
        center_set_ico.color = "#0F172A" if day else "#FDE047"
        balak_center_txt.value = f"R{state['round_no']} BALAK {b_num}-{b_num}"
        balak_center_txt.color = "#0F172A" if day else "#E2E8F0"
        balak_center_pill.bgcolor = "#E2E8F0" if day else "#B80F172A"
        balak_center_pill.border = border_all(1, "#94A3B8" if day else "#33FFFFFF")

        bottom_deck.bgcolor = glass_bar_bg
        bottom_deck.border = border_all(1, glass_bar_bd)

        sec_now = state["timer_sec"]
        run_timer_txt.value = format_clock(sec_now)
        is_crit_time = sec_now == 0 or (state["timer_running"] and sec_now <= 10)
        if is_crit_time:
            run_timer_pill.bgcolor = "#DC2626"
            run_timer_pill.border = border_all(2, "#FCA5A5")
            run_timer_txt.color = "#FFFFFF"
        elif state["timer_running"]:
            run_timer_pill.bgcolor = "#059669"
            run_timer_pill.border = border_all(2, "#6EE7B7")
            run_timer_txt.color = "#FFFFFF"
        else:
            run_timer_pill.bgcolor = "#CCFFFFFF" if day else "#990F172A"
            run_timer_pill.border = border_all(2, "#059669" if day else "#10B981")
            run_timer_txt.color = "#0F172A" if day else "#F8FAFC"

        stop_timer_pill.bgcolor = "#CCE2E8F0" if day else "#801E293B"
        stop_timer_pill.border = border_all(1, "#94A3B8" if day else "#40FFFFFF")
        stop_timer_ico.color = "#B45309" if day else "#FDE047"

        undo_pill.bgcolor = "#CCF8FAFC" if day else "#801E293B"
        undo_pill.border = border_all(1, glass_cap_bd)
        undo_txt.color = "#0F172A" if day else "#E2E8F0"
        undo_ico.color = undo_txt.color
        undo_txt.value = str(len(state["history"]))

        for mb, mt in manual_1_13_ctrls:
            mb.bgcolor = "#CCF1F5F9" if day else "#801E293B"
            mb.border = border_all(1, "#CBD5E1" if day else "#26FFFFFF")
            mt.color = "#0F172A" if day else "#E2E8F0"

        typed_pts_tf.color = "#0F172A" if day else "#FFFFFF"

        set_badge_a_txt.value = f"SET {state['sets_a']}"
        set_badge_b_txt.value = f"SET {state['sets_b']}"
        center_set_txt.value = f"SET {state['sets_a']} - {state['sets_b']}"

        crit_badge_a.visible = state["score_a"] >= 85
        crit_badge_b.visible = state["score_b"] >= 85

        team_a_lbl.value = state["team_a"]
        team_b_lbl.value = state["team_b"]

        if state["match_mode"] == "2V2":
            roster_a_lbl.value = f"{state['player_a1']} & {state['player_a2']}"
            roster_b_lbl.value = f"{state['player_b1']} & {state['player_b2']}"
        else:
            roster_a_lbl.value = state["player_a1"]
            roster_b_lbl.value = state["player_b1"]

        score_a_lbl.value = str(state["score_a"])
        score_b_lbl.value = str(state["score_b"])

        rem_a = max(0, 101 - state["score_a"])
        rem_b = max(0, 101 - state["score_b"])
        sisa_a_lbl.value = "Target 101 · Tercapai" if rem_a == 0 else f"Target 101 · Sisa {rem_a}"
        sisa_b_lbl.value = "Target 101 · Tercapai" if rem_b == 0 else f"Target 101 · Sisa {rem_b}"

        pct_a = min(100, int((state["score_a"] / 101) * 100))
        prog_a_fill.visible = pct_a > 0
        prog_a_fill.bgcolor = "#10B981" if state["score_a"] >= 101 else ("#FDE047" if state["score_a"] >= 85 else "#FFFFFF")
        prog_a_fill.expand = max(1, pct_a)
        prog_a_rest.expand = max(1, 100 - pct_a)

        pct_b = min(100, int((state["score_b"] / 101) * 100))
        prog_b_fill.visible = pct_b > 0
        prog_b_fill.bgcolor = "#10B981" if state["score_b"] >= 101 else ("#FDE047" if state["score_b"] >= 85 else "#FFFFFF")
        prog_b_fill.expand = max(1, pct_b)
        prog_b_rest.expand = max(1, 100 - pct_b)

        is_a = state["active_team"] == "A"
        active_border_col = "#0F172A" if day else "#FFFFFF"
        card_a.border = border_all(2.5, active_border_col) if is_a else border_all(1, "#7F1D1D")
        card_b.border = border_all(2.5, active_border_col) if not is_a else border_all(1, "#1E40AF")
        aktif_badge_a.visible = is_a
        aktif_badge_b.visible = not is_a

        q_bg = "#DC2626" if is_a else "#2563EB"
        for qb, qt in quick_pt_ctrls:
            qb.bgcolor = q_bg
            qt.color = "#FFFFFF"

        inactive_fg = "#334155" if day else "#94A3B8"
        x1_pill.bgcolor = "#10B981" if not state["x2_mode"] else "transparent"
        x1_txt.color = "#052E16" if not state["x2_mode"] else inactive_fg
        x2_pill.bgcolor = "#10B981" if state["x2_mode"] else "transparent"
        x2_txt.color = "#052E16" if state["x2_mode"] else inactive_fg
        b50_pill.bgcolor = "#10B981" if state["balak50_mode"] else "transparent"
        b50_txt.color = "#052E16" if state["balak50_mode"] else inactive_fg

        capsule_drawer.visible = is_open
        capsule_toggle_txt.value = "Tutup" if is_open else "Input"
        capsule_toggle_ico.name = ft.Icons.KEYBOARD_ARROW_DOWN if is_open else ft.Icons.KEYBOARD_ARROW_UP
        capsule_toggle_pill.bgcolor = "#F59E0B" if is_open else "#0284C7"
        capsule_toggle_txt.color = "#0F172A" if is_open else "#FFFFFF"
        capsule_toggle_ico.color = capsule_toggle_txt.color

        active_name = state["team_a"] if is_a else state["team_b"]
        short_active = active_name if len(active_name) <= 14 else active_name[:13] + "…"
        active_team_indicator_txt.value = short_active
        if is_a:
            active_team_indicator.bgcolor = "#CCFEE2E2" if day else "#99450A0A"
            active_team_indicator.border = border_all(1.5, "#DC2626" if day else "#B3F87171")
            active_team_indicator_txt.color = "#991B1B" if day else "#FCA5A5"
            active_team_dot.color = "#DC2626" if day else "#F87171"
        else:
            active_team_indicator.bgcolor = "#CCDBEAFE" if day else "#99172554"
            active_team_indicator.border = border_all(1.5, "#2563EB" if day else "#B360A5FA")
            active_team_indicator_txt.color = "#1E40AF" if day else "#93C5FD"
            active_team_dot.color = "#2563EB" if day else "#60A5FA"

        flush_bridge(do_update=False)
        page.update()

    page.on_resize = lambda _: refresh_ui()
    page.add(aurora_backdrop)

    persist_state()
    refresh_ui()
    send_bridge("check_recovery", {}, immediate=True)

    if hasattr(page, "run_task"):
        page.run_task(timer_worker)
    else:
        asyncio.create_task(timer_worker())


ft.app(main, assets_dir="assets")
