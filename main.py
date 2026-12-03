import asyncio
import datetime
import inspect
import json
import time
import flet as ft


# =============================================================================
# HELPER KOMPATIBILITAS LINTAS VERSI FLET
# =============================================================================
def pad(left: float = 0, top: float = 0, right: float = 0, bottom: float = 0):
    return ft.padding.only(left=left, top=top, right=right, bottom=bottom)


def border_all(w: float, color: str):
    return ft.border.all(w, color)


def make_pill(
    label: str,
    on_click,
    bgcolor: str = "#1E293B",
    color: str = "#E2E8F0",
    height: float = 34,
    width: float | None = None,
    expand: bool | int | None = None,
    border_color: str | None = None,
    font_size: float = 12,
    radius: float = 8,
    px: float = 10,
    tooltip: str | None = None,
):
    txt = ft.Text(
        label,
        color=color,
        size=font_size,
        weight=ft.FontWeight.BOLD,
        text_align=ft.TextAlign.CENTER,
        max_lines=1,
        overflow=ft.TextOverflow.ELLIPSIS,
    )
    box = ft.Container(
        content=txt,
        bgcolor=bgcolor,
        height=height,
        width=width,
        expand=expand if expand else None,
        border_radius=radius,
        padding=pad(px, 2, px, 2),
        alignment=ft.alignment.center,
        border=border_all(1, border_color) if border_color else None,
        on_click=on_click,
        tooltip=tooltip,
        ink=True,
    )
    return box, txt


async def _await_coro(coro):
    try:
        await coro
    except Exception as err:
        print("[ASYNC CORO ERR]", err)


BULAN_ID = [
    "",
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
]


def format_wib_full(dt: datetime.datetime | None = None) -> str:
    d = dt or datetime.datetime.now()
    return f"{d.day:02d} {BULAN_ID[d.month]} {d.year}, {d.hour:02d}:{d.minute:02d} WIB"


# =============================================================================
# PASAL-PASAL PENTING REGULASI ORADO DOMINO 101
# =============================================================================
ORADO_PASAL_LIST = [
    (
        "Pasal 1 • Sistem Poin & Target Kemenangan Set (101)",
        "Setiap set dimainkan hingga salah satu tim/pemain mencapai minimal 101 poin. Format pertandingan menggunakan sistem Best of 3 (BO3 - menang 2 set) atau Best of 5 (BO5 - menang 3 set).",
    ),
    (
        "Pasal 2 • Penentuan Balak Pembuka & Urutan Set",
        "Set 1 dimulai dari Balak 0-0 (atau sesuai ketentuan undian meja). Pada set-set berikutnya, balak pembuka bergeser otomatis secara berurutan (0-0 → 1-1 → 2-2 → 3-3 → 4-4 → 5-5 → 6-6).",
    ),
    (
        "Pasal 3 • Kemenangan 2x Ujung & Bonus +50 Balak",
        "Menutup permainan pada kedua ujung terbuka (2x Ujung) menggandakan total sisa batu lawan (x2). Menutup permainan dengan kartu balak sesuai ketentuan meja memberikan tambahan bonus +50 poin.",
    ),
    (
        "Pasal 4 • Kemenangan Khusus: 7 Balak & Apollo",
        "7 Balak (pemain memegang 7 kartu balak sekaligus) langsung mengunci kemenangan set (101 poin). Apollo (kemenangan mutlak khusus sesuai regulasi turnamen ORADO) langsung memenangkan 2 set sekaligus.",
    ),
    (
        "Pasal 5 • Aturan Batu Beradu (Kiri & Kanan)",
        "Jika permainan buntu (tidak ada pemain yang bisa jalan), seluruh sisa mata dihitung: (1) Pemanggil adu < Lawan → Pemanggil menang & mendapat total seluruh sisa mata; (2) Pemanggil adu > Lawan → Pemanggil kalah & Lawan mendapat 2x total seluruh sisa mata; (3) Seri → Poin masuk ke pihak Lawan.",
    ),
    (
        "Pasal 6 • Pelanggaran, Pass Palsu & Sanksi Wasit",
        "Pelanggaran ringan dikenakan peringatan wasit. Kesalahan teknis/pelanggaran urutan dikenakan penalti +11 poin atau +25 poin ke lawan. Pass Palsu (melewatkan giliran padahal memiliki kartu jalan) dikenakan penalti +50 poin ke lawan atau dinyatakan kalah set pada pelanggaran berat.",
    ),
    (
        "Pasal 7 • Pengesahan Berita Acara & Keputusan Wasit",
        "Keputusan wasit di meja bersifat mutlak. Setelah laga usai, Wasit Utama serta Kapten Tim Merah dan Tim Biru membubuhkan catatan resmi dan tanda tangan pengesahan berstempel waktu pada Berita Acara Digital.",
    ),
]


# =============================================================================
# APLIKASI UTAMA ORADO DOMINO 101 (MODE RESMI & MODE SANTAI)
# =============================================================================
def main(page: ft.Page):
    BASE_TITLE = "ORADO Domino 101"
    page.title = BASE_TITLE
    page.padding = 6
    page.spacing = 6
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#060A12"

    def default_state() -> dict:
        return {
            "ui_profile": "official",
            "event_name": "KEJUARAAN DOMINO ORADO",
            "venue_name": "GOR / ARENA UTAMA",
            "table_no": "MEJA 01",
            "stage_name": "PENYISIHAN",
            "match_mode": "2V2",
            "format": "BO3",
            "set_no": 1,
            "round_no": 1,
            "balak_num": 0,
            "active_team": "A",
            "swap_sides": False,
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
            "casual_wins_a": 0,
            "casual_wins_b": 0,
            "x2_mode": False,
            "balak50_mode": False,
            "capsule_open": False,
            "sound_on": True,
            "daylight": False,
            "timer_preset": 30,
            "timer_sec": 30,
            "timer_running": False,
            "warned_10s": False,
            "match_over": False,
            "status_label": "PERTANDINGAN BERJALAN",
            "ref_name": "WASIT UTAMA",
            "ref_id": "WST-001",
            "ref_dec": "BELUM SAH",
            "ref_ts": "",
            "red_name": "KAPTEN MERAH",
            "red_dec": "BELUM SAH",
            "red_ts": "",
            "blue_name": "KAPTEN BIRU",
            "blue_dec": "BELUM SAH",
            "blue_ts": "",
            "ref_note": "Pertandingan berjalan tertib & sah sesuai regulasi ORADO.",
            "sig_ref": "",
            "sig_red": "",
            "sig_blue": "",
            "last_saved": "",
            "history": [],
            "logs": [],
            "set_summary": [],
            "archive": [],
        }

    state = default_state()
    bridge_seq = {"n": 0}
    last_score_tap = {"ts": 0.0}

    def is_casual() -> bool:
        return state["ui_profile"] == "casual"

    def schedule_awaitable(res):
        if not inspect.isawaitable(res):
            return
        try:
            if hasattr(page, "run_task"):
                page.run_task(_await_coro, res)
            else:
                asyncio.create_task(_await_coro(res))
        except Exception as err:
            print("[SCHEDULE TASK ERR]", err)

    def now_str():
        return datetime.datetime.now().strftime("%H:%M:%S")

    def full_timestamp():
        return format_wib_full()

    def add_log(text: str):
        state["logs"].insert(0, f"[{now_str()}] S{state['set_no']}•R{state['round_no']} • {text}")
        if len(state["logs"]) > 100:
            state["logs"].pop()

    # =========================================================================
    # JEMBATAN KE WEB ENGINE (VERSI B: TANPA page.update() DI DALAM send_bridge)
    # =========================================================================
    def send_bridge(cmd: str, data: dict | None = None):
        bridge_seq["n"] += 1
        payload_obj = {"cmd": cmd, "data": data or {}, "seq": bridge_seq["n"]}
        payload_json = json.dumps(payload_obj, separators=(",", ":"))
        payload_lit = json.dumps(payload_json)

        if cmd in ("sfx", "voice"):
            print("[AUDIO PYTHON]", cmd, data or {})

        try:
            page.title = f"ORADO_CMD::{payload_json}"
        except Exception as err:
            print("[BRIDGE TITLE ERR]", err)

        js_snippet = (
            f"try {{"
            f"  var msg = JSON.parse({payload_lit});"
            f"  if (window.oradoBridge) window.oradoBridge(msg);"
            f"}} catch (e) {{ console.error('[ORADO BRIDGE ERROR]', e); }}"
        )
        fn = getattr(page, "run_javascript", None)
        if callable(fn):
            try:
                schedule_awaitable(fn(js_snippet))
            except Exception as err:
                print("[RUN_JS ERR]", err)
        try:
            import js as _pyodide_js

            _pyodide_js.eval(js_snippet)
        except Exception as err:
            print("[PYODIDE JS EVAL ERR]", err)

    def trigger_sfx(key: str):
        if state["sound_on"]:
            send_bridge("sfx", {"key": key})

    def trigger_voice(key: str):
        if state["sound_on"]:
            send_bridge("voice", {"key": key})

    def trigger_fx(fx: str, side: str = "center"):
        send_bridge("visual_fx", {"fx": fx, "side": side})

    def trigger_lightning(side: str = "center"):
        send_bridge("thor_lightning", {"side": side})

    def visual_side_for_team(team: str) -> str:
        if not state["swap_sides"]:
            return "left" if team == "A" else "right"
        return "right" if team == "A" else "left"

    # =========================================================================
    # AUTO-SAVE LENGKAP KE LOCALSTORAGE + INDIKATOR STATUS TERSIMPAN
    # =========================================================================
    def persist_state():
        ts = now_str()
        state["last_saved"] = ts
        save_copy = {k: v for k, v in state.items() if k != "history"}
        send_bridge("autosave_state", {"state": save_copy})

    # =========================================================================
    # DIALOG, KONFIRMASI KRUSIAL & NOTIFIKASI
    # =========================================================================
    def open_dlg(dlg):
        if hasattr(page, "open"):
            page.open(dlg)
        else:
            if dlg not in page.overlay:
                page.overlay.append(dlg)
            dlg.open = True
            page.update()

    def close_dlg(dlg):
        if hasattr(page, "close"):
            try:
                page.close(dlg)
                return
            except Exception:
                pass
        dlg.open = False
        page.update()

    def show_snack(msg: str):
        sb = ft.SnackBar(content=ft.Text(msg, weight=ft.FontWeight.BOLD), duration=2400)
        if hasattr(page, "open"):
            page.open(sb)
        else:
            page.snack_bar = sb
            sb.open = True
            page.update()

    def confirm_critical_action(
        title: str,
        description: str,
        confirm_label: str,
        on_confirm,
        accent_color: str = "#DC2626",
    ):
        trigger_sfx("beep")

        def proceed(_):
            close_dlg(dlg)
            on_confirm()

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text(f"⚠️ {title}", size=16.5, weight=ft.FontWeight.BOLD, color="#FDE047"),
            content=ft.Container(
                width=355,
                padding=10,
                border_radius=10,
                bgcolor="#0F172A",
                border=border_all(1, accent_color),
                content=ft.Text(description, size=13, color="#E2E8F0"),
            ),
            actions=[
                make_pill("Batal", lambda _: close_dlg(dlg), bgcolor="#1E293B", color="#CBD5E1", width=90, height=38)[0],
                make_pill(confirm_label, proceed, bgcolor=accent_color, color="#FFFFFF", width=155, height=38)[0],
            ],
        )
        open_dlg(dlg)

    # =========================================================================
    # ARSIP RESMI & LAPORAN PDF A4 (HANYA UNTUK MODE RESMI)
    # =========================================================================
    def build_report_payload() -> dict:
        return {
            "timestamp": full_timestamp(),
            "event_name": state["event_name"],
            "venue_name": state["venue_name"],
            "table_no": state["table_no"],
            "stage_name": state["stage_name"],
            "match_mode": state["match_mode"],
            "format": state["format"],
            "team_a": state["team_a"],
            "player_a1": state["player_a1"],
            "player_a2": state["player_a2"],
            "team_b": state["team_b"],
            "player_b1": state["player_b1"],
            "player_b2": state["player_b2"],
            "sets_a": state["sets_a"],
            "sets_b": state["sets_b"],
            "score_a": state["score_a"],
            "score_b": state["score_b"],
            "status_label": state["status_label"],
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
            "ref_note": state["ref_note"],
            "sig_ref": state["sig_ref"],
            "sig_red": state["sig_red"],
            "sig_blue": state["sig_blue"],
            "set_summary": list(state["set_summary"]),
            "logs": list(state["logs"][:50]),
        }

    def archive_current_match(silent: bool = False):
        if is_casual():
            return
        rec = build_report_payload()
        state["archive"].insert(0, rec)
        if len(state["archive"]) > 50:
            state["archive"].pop()
        persist_state()
        if not silent:
            show_snack("Pertandingan tersimpan ke Arsip Resmi & Auto-Save.")

    # =========================================================================
    # SAKLAR PROFIL 🏆 RESMI | ☕ SANTAI + MODE SWITCH GUARD
    # =========================================================================
    def _reset_match_state_only():
        old_archive = list(state["archive"])
        keep_cfg = {
            "ui_profile": state["ui_profile"],
            "event_name": state["event_name"],
            "venue_name": state["venue_name"],
            "table_no": state["table_no"],
            "stage_name": state["stage_name"],
            "match_mode": state["match_mode"],
            "format": state["format"],
            "timer_preset": state["timer_preset"],
            "sound_on": state["sound_on"],
            "daylight": state["daylight"],
            "swap_sides": state["swap_sides"],
            "team_a": state["team_a"],
            "player_a1": state["player_a1"],
            "player_a2": state["player_a2"],
            "team_b": state["team_b"],
            "player_b1": state["player_b1"],
            "player_b2": state["player_b2"],
            "casual_wins_a": state["casual_wins_a"],
            "casual_wins_b": state["casual_wins_b"],
            "ref_name": state["ref_name"],
            "ref_id": state["ref_id"],
            "red_name": state["red_name"],
            "blue_name": state["blue_name"],
        }
        state.clear()
        state.update(default_state())
        state.update(keep_cfg)
        state["archive"] = old_archive
        send_bridge("clear_sigs", {})

    def request_switch_profile(target_profile: str):
        if state["ui_profile"] == target_profile:
            return

        target_label = "☕ Mode Santai" if target_profile == "casual" else "🏆 Mode Resmi"
        cur_label = "Mode Santai" if is_casual() else "Mode Resmi"

        is_clean_start = (
            state["score_a"] == 0
            and state["score_b"] == 0
            and state["sets_a"] == 0
            and state["sets_b"] == 0
            and not state["match_over"]
        )

        if is_clean_start:
            state["ui_profile"] = target_profile
            if target_profile == "casual":
                state["timer_running"] = False
            trigger_sfx("beep")
            add_log(f"Profil beralih ke {target_label}")
            persist_state()
            refresh_ui()
            show_snack(f"Beralih ke {target_label} (Target tetap 101).")
            return

        if state["match_over"]:
            trigger_sfx("beep")

            def confirm_switch_after_finish(_):
                close_dlg(dlg)
                state["ui_profile"] = target_profile
                _reset_match_state_only()
                add_log(f"Memulai pertandingan baru di {target_label}")
                persist_state()
                refresh_ui()
                show_snack(f"Pertandingan baru dimulai di {target_label}.")

            dlg = ft.AlertDialog(
                modal=True,
                bgcolor="#161B26",
                title=ft.Text(f"Pindah ke {target_label}?", size=16.5, weight=ft.FontWeight.BOLD, color="#FDE047"),
                content=ft.Container(
                    width=355,
                    padding=10,
                    border_radius=10,
                    bgcolor="#0F172A",
                    border=border_all(1, "#38BDF8"),
                    content=ft.Text(
                        f"Laga {cur_label} telah selesai ({state['team_a']} {state['sets_a']} - {state['sets_b']} {state['team_b']}).\n\n"
                        f"Mulai pertandingan baru dari 0–0 di {target_label}?",
                        size=13,
                        color="#E2E8F0",
                    ),
                ),
                actions=[
                    make_pill("BATAL", lambda _: close_dlg(dlg), bgcolor="#1E293B", color="#CBD5E1", width=95, height=38)[0],
                    make_pill("MULAI BARU", confirm_switch_after_finish, bgcolor="#10B981", color="#052E16", width=130, height=38)[0],
                ],
            )
            open_dlg(dlg)
            return

        trigger_sfx("sfx_whistle")
        show_snack("🔒 Mode terkunci saat laga berjalan! Selesaikan laga atau Reset dulu.")

    def reset_casual_session(e=None):
        def do_reset_casual():
            state["casual_wins_a"] = 0
            state["casual_wins_b"] = 0
            trigger_sfx("beep")
            add_log("Rekap menang sesi nongkrong di-reset ke 0-0")
            persist_state()
            refresh_ui()
            show_snack("Rekap kemenangan sesi nongkrong di-reset.")

        confirm_critical_action(
            title="Reset Sesi Nongkrong",
            description="Kembalikan hitungan menang sesi nongkrong ke 0 - 0? (Skor set yang sedang berjalan tidak akan berubah).",
            confirm_label="Ya, Reset Sesi",
            on_confirm=do_reset_casual,
            accent_color="#D97706",
        )

    # =========================================================================
    # LOGIKA PERTANDINGAN ORADO DOMINO 101 (100% SAMA RESMI & SANTAI)
    # =========================================================================
    def save_snapshot(action_desc: str = "Aksi sebelumnya"):
        state["history"].append(
            {
                "desc": action_desc,
                "score_a": state["score_a"],
                "score_b": state["score_b"],
                "sets_a": state["sets_a"],
                "sets_b": state["sets_b"],
                "casual_wins_a": state["casual_wins_a"],
                "casual_wins_b": state["casual_wins_b"],
                "set_no": state["set_no"],
                "round_no": state["round_no"],
                "balak_num": state["balak_num"],
                "x2_mode": state["x2_mode"],
                "balak50_mode": state["balak50_mode"],
                "match_over": state["match_over"],
                "status_label": state["status_label"],
                "set_summary": list(state["set_summary"]),
            }
        )
        if len(state["history"]) > 50:
            state["history"].pop(0)

    def target_sets() -> int:
        return 3 if state["format"] == "BO5" else 2

    def record_match_completion(winner: str | None, reason: str):
        state["match_over"] = True
        state["timer_running"] = False

        if winner == "A":
            win_team = state["team_a"]
            side = visual_side_for_team("A")
            state["status_label"] = f"JUARA: {win_team} ({reason})"
            if is_casual():
                state["casual_wins_a"] += 1
            else:
                archive_current_match(silent=True)
        elif winner == "B":
            win_team = state["team_b"]
            side = visual_side_for_team("B")
            state["status_label"] = f"JUARA: {win_team} ({reason})"
            if is_casual():
                state["casual_wins_b"] += 1
            else:
                archive_current_match(silent=True)
        else:
            side = "center"
            state["status_label"] = f"LAGA SELESAI SERI ({reason})"
            if not is_casual():
                archive_current_match(silent=True)

        trigger_sfx("sfx_big_score")
        trigger_voice("menang_laga")
        trigger_fx("confetti_grand", side)
        trigger_lightning(side)
        show_winner_summary_dialog()

    def finish_set(winner: str, reason: str, force_match_win: bool = False):
        win_team = state["team_a"] if winner == "A" else state["team_b"]
        side = visual_side_for_team(winner)
        if winner == "A":
            state["sets_a"] += 1
        else:
            state["sets_b"] += 1

        state["set_summary"].append(
            f"Set {state['set_no']} (Balak {state['balak_num']}-{state['balak_num']}): {state['team_a']} ({state['score_a']}) vs {state['team_b']} ({state['score_b']}) — {win_team} [{reason}]"
        )
        add_log(f"SET {state['set_no']} DIMENANGKAN {win_team} ({reason})")

        if force_match_win or state["sets_a"] >= target_sets() or state["sets_b"] >= target_sets():
            record_match_completion(winner, reason)
        else:
            next_balak = (state["balak_num"] + 1) % 7
            state["balak_num"] = next_balak
            state["set_no"] += 1
            state["round_no"] = 1
            state["active_team"] = winner
            state["score_a"] = 0
            state["score_b"] = 0
            state["x2_mode"] = False
            state["balak50_mode"] = False
            state["status_label"] = f"SET {state['set_no']} • PEMBUKA BALAK {next_balak}-{next_balak}"
            add_log(f"LANJUT SET {state['set_no']} • Pembuka otomatis bergeser ke Balak {next_balak}-{next_balak}")
            trigger_sfx("sfx_score_pop")
            trigger_voice(f"balak_{next_balak}")
            trigger_fx("confetti_set", side)

    def apply_points(
        team: str,
        base_pts: int,
        label: str = "POIN",
        ignore_modifiers: bool = False,
        instant_win_set: bool = False,
        advance_round: bool = True,
        auto_close_capsule: bool = True,
    ):
        now_t = time.monotonic()
        if (now_t - last_score_tap["ts"]) < 0.14:
            return
        last_score_tap["ts"] = now_t

        if state["match_over"]:
            show_snack("Laga selesai. Ketuk '+ Laga Baru' untuk mulai pertandingan berikutnya.")
            return

        print("=== SCORE RUNTIME ===")
        print("HANDLER FIRED")
        print("TEAM:", team)
        print("BASE:", base_pts)
        print("STATE BEFORE:", state["score_a"], state["score_b"])

        team_name = state["team_a"] if team == "A" else state["team_b"]
        save_snapshot(f"{team_name} +{base_pts} ({label})")
        side = visual_side_for_team(team)
        pts = int(base_pts)
        notes = []

        if not ignore_modifiers:
            if state["x2_mode"]:
                pts *= 2
                notes.append("2x Ujung")
                state["x2_mode"] = False
            if state["balak50_mode"]:
                pts += 50
                notes.append("+50 Balak")
                state["balak50_mode"] = False

        suffix = f" [{' & '.join(notes)}]" if notes else ""
        if team == "A":
            state["score_a"] += pts
            new_score = state["score_a"]
        else:
            state["score_b"] += pts
            new_score = state["score_b"]

        print("STATE AFTER:", state["score_a"], state["score_b"])
        print(
            f"SKOR UPDATE: {state['team_a']}={state['score_a']} | "
            f"{state['team_b']}={state['score_b']} | INPUT={base_pts} | "
            f"FINAL={pts} | {label}{suffix}"
        )

        add_log(f"{team_name} +{pts} ({label}{suffix}) -> {new_score}")
        if advance_round:
            state["round_no"] += 1

        if auto_close_capsule:
            state["capsule_open"] = False

        if instant_win_set or new_score >= 101:
            finish_set(team, f"{label} ({new_score} poin)")
        else:
            if pts >= 25:
                trigger_sfx("sfx_big_score")
                trigger_voice("skor_besar")
                trigger_fx("gold_nova", side)
                trigger_lightning(side)
            else:
                trigger_sfx("sfx_score_pop")

            if new_score >= 85:
                trigger_voice("kritis")
                trigger_fx("critical_embers", side)

        persist_state()
        print("LABEL BEFORE:", score_a_lbl.value, score_b_lbl.value)
        refresh_ui()
        print("LABEL AFTER:", score_a_lbl.value, score_b_lbl.value)
        print("LABEL IDS:", id(score_a_lbl), id(score_b_lbl))

    # =========================================================================
    # RINGKASAN PEMENANG & MULAI PERTANDINGAN BARU
    # =========================================================================
    def show_winner_summary_dialog():
        if state["sets_a"] > state["sets_b"]:
            win_name = state["team_a"]
            win_col = "#F87171"
        elif state["sets_b"] > state["sets_a"]:
            win_name = state["team_b"]
            win_col = "#60A5FA"
        else:
            win_name = "SERI"
            win_col = "#FDE047"

        sets_detail = "\n".join(state["set_summary"]) if state["set_summary"] else "-"
        casual_line = (
            f"\n☕ Rekap Sesi Nongkrong: {state['team_a']} ({state['casual_wins_a']}) — ({state['casual_wins_b']}) {state['team_b']}"
            if is_casual()
            else ""
        )

        dlg_actions = [
            make_pill("Tutup", lambda _: close_dlg(dlg), width=75, height=36)[0],
            make_pill("+ Laga Baru", lambda _: (close_dlg(dlg), open_new_match_dialog()), bgcolor="#0284C7", color="#FFFFFF", width=115, height=36)[0],
        ]
        if not is_casual():
            dlg_actions.append(
                make_pill("📋 Berita Acara", lambda _: (close_dlg(dlg), open_berita_acara_dialog()), bgcolor="#10B981", color="#06281E", width=128, height=36)[0]
            )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("🏆 PERTANDINGAN SELESAI", size=17, weight=ft.FontWeight.W_900, color="#FDE047"),
            content=ft.Container(
                width=360,
                padding=12,
                border_radius=12,
                bgcolor="#0F172A",
                border=border_all(1.5, "#F59E0B"),
                content=ft.Column(
                    tight=True,
                    spacing=6,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Text("PEMENANG LAGA", size=11.5, color="#94A3B8", weight=ft.FontWeight.BOLD),
                        ft.Text(win_name, size=22, weight=ft.FontWeight.W_900, color=win_col),
                        ft.Text(f"SKOR SET: {state['sets_a']} — {state['sets_b']}", size=16, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
                        ft.Divider(height=6, color="#334155"),
                        ft.Text(sets_detail + casual_line, size=11.5, color="#E2E8F0", text_align=ft.TextAlign.CENTER),
                    ],
                ),
            ),
            actions=dlg_actions,
        )
        open_dlg(dlg)

    def _start_fresh_match(archive_first: bool):
        if archive_first and not is_casual():
            archive_current_match(silent=True)
        _reset_match_state_only()
        add_log(f"PERTANDINGAN BARU DIMULAI ({'Mode Santai' if is_casual() else 'Mode Resmi'} • Balak 0-0)")
        persist_state()
        refresh_ui()
        show_snack("Pertandingan baru siap dimulai!" + (" (Laga lama diarsipkan)" if (archive_first and not is_casual()) else ""))

    def open_new_match_dialog(e=None):
        trigger_sfx("beep")
        if is_casual():
            confirm_critical_action(
                title="Mulai Laga Nongkrong Baru",
                description=(
                    f"Laga saat ini: {state['team_a']} [{state['sets_a']}] ({state['score_a']}) vs {state['team_b']} [{state['sets_b']}] ({state['score_b']}).\n\n"
                    f"Mulai pertandingan baru dari 0–0? (Rekap menang sesi {state['casual_wins_a']} - {state['casual_wins_b']} tetap tersimpan)."
                ),
                confirm_label="Ya, Mulai Baru",
                on_confirm=lambda: _start_fresh_match(False),
                accent_color="#0D9488",
            )
            return

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("🧹 Mulai Pertandingan Baru", size=16.5, weight=ft.FontWeight.BOLD, color="#38BDF8"),
            content=ft.Column(
                tight=True,
                spacing=8,
                width=360,
                controls=[
                    ft.Text(
                        f"Laga saat ini: {state['team_a']} [{state['sets_a']}] ({state['score_a']}) vs {state['team_b']} [{state['sets_b']}] ({state['score_b']}).",
                        size=12.5,
                        color="#E2E8F0",
                    ),
                    ft.Text(
                        "Simpan pertandingan sebelumnya ke arsip resmi sebelum memulai pertandingan baru?",
                        size=12,
                        color="#FDE047",
                        weight=ft.FontWeight.BOLD,
                    ),
                ],
            ),
            actions=[
                make_pill("Kembali", lambda _: close_dlg(dlg), width=82, height=36)[0],
                make_pill("Tanpa Arsip", lambda _: (close_dlg(dlg), _start_fresh_match(False)), bgcolor="#7F1D1D", color="#FCA5A5", width=102, height=36)[0],
                make_pill("Arsipkan & Mulai Baru", lambda _: (close_dlg(dlg), _start_fresh_match(True)), bgcolor="#10B981", color="#06281E", width=165, height=36)[0],
            ],
        )
        open_dlg(dlg)

    # =========================================================================
    # POPUP BATU BERADU, KALKULATOR, BALAK, KOREKSI, PELANGGARAN & SETUP
    # =========================================================================
    def open_beradu_dialog(e=None):
        if state["match_over"]:
            show_snack("Pertandingan sudah selesai.")
            return

        trigger_sfx("sfx_beradu")
        trigger_voice("beradu")
        trigger_lightning("center")
        trigger_fx("beradu_clash", "center")

        caller_state = {"val": state["active_team"]}

        btn_pemanggil_a, lbl_pemanggil_a = make_pill(
            f"Pemanggil: {state['team_a']}", None, bgcolor="#EF4444", color="#FFFFFF", expand=True, height=38, radius=10
        )
        btn_pemanggil_b, lbl_pemanggil_b = make_pill(
            f"Pemanggil: {state['team_b']}", None, bgcolor="#1E293B", color="#94A3B8", expand=True, height=38, radius=10
        )

        hdr_pemanggil = ft.Text(size=12, weight=ft.FontWeight.BOLD, color="#F87171")
        hdr_lawan = ft.Text(size=12, weight=ft.FontWeight.BOLD, color="#60A5FA")
        summary_line1 = ft.Text(size=12.5, weight=ft.FontWeight.BOLD, color="#38BDF8")
        summary_line2 = ft.Text(size=11.5, color="#CBD5E1")

        is_2v2 = state["match_mode"] == "2V2"

        tf_p1 = ft.TextField(label="Pemain Penutup / Pemanggil", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        tf_p2 = ft.TextField(label="Rekan Setim", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER, visible=is_2v2)
        tf_l1 = ft.TextField(label="Lawan Kiri" if is_2v2 else "Lawan", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER)
        tf_l2 = ft.TextField(label="Lawan Kanan", value="0", expand=True, dense=True, keyboard_type=ft.KeyboardType.NUMBER, visible=is_2v2)

        def parse_int(tf: ft.TextField) -> int:
            try:
                return max(0, int((tf.value or "0").strip()))
            except ValueError:
                return 0

        def refresh_beradu_preview(ev=None):
            c = caller_state["val"]
            if c == "A":
                btn_pemanggil_a.bgcolor = "#EF4444"
                lbl_pemanggil_a.color = "#FFFFFF"
                btn_pemanggil_b.bgcolor = "#1E293B"
                lbl_pemanggil_b.color = "#94A3B8"
                hdr_pemanggil.value = f"Tim Pemanggil ({state['team_a']}):"
                hdr_pemanggil.color = "#F87171"
                hdr_lawan.value = f"Tim Lawan Kiri & Kanan ({state['team_b']}):"
                hdr_lawan.color = "#60A5FA"
            else:
                btn_pemanggil_a.bgcolor = "#1E293B"
                lbl_pemanggil_a.color = "#94A3B8"
                btn_pemanggil_b.bgcolor = "#3B82F6"
                lbl_pemanggil_b.color = "#FFFFFF"
                hdr_pemanggil.value = f"Tim Pemanggil ({state['team_b']}):"
                hdr_pemanggil.color = "#60A5FA"
                hdr_lawan.value = f"Tim Lawan Kiri & Kanan ({state['team_a']}):"
                hdr_lawan.color = "#F87171"

            p1 = parse_int(tf_p1)
            p2 = parse_int(tf_p2) if is_2v2 else 0
            l1 = parse_int(tf_l1)
            l2 = parse_int(tf_l2) if is_2v2 else 0
            tot = p1 + p2 + l1 + l2

            if is_2v2:
                summary_line1.value = (
                    f"Pemain Penutup: {p1}\n"
                    f"Lawan Kiri: {l1}\n"
                    f"Lawan Kanan: {l2}"
                )
                summary_line2.value = (
                    f"Total 4 Batu: {p1} + {p2} + {l1} + {l2} = {tot} mata "
                    f"({p1} vs {l1} & {p1} vs {l2})"
                )
            else:
                summary_line1.value = f"Total Batu: {p1} + {l1} = {tot} mata"
                summary_line2.value = f"Adu: Pemanggil ({p1}) vs Lawan ({l1})"
            page.update()

        for tf_item in (tf_p1, tf_p2, tf_l1, tf_l2):
            tf_item.on_change = refresh_beradu_preview

        btn_pemanggil_a.on_click = lambda _: (caller_state.update({"val": "A"}), refresh_beradu_preview())
        btn_pemanggil_b.on_click = lambda _: (caller_state.update({"val": "B"}), refresh_beradu_preview())

        def proses_adu(_):
            p1 = parse_int(tf_p1)
            p2 = parse_int(tf_p2) if is_2v2 else 0
            l1 = parse_int(tf_l1)
            l2 = parse_int(tf_l2) if is_2v2 else 0

            tot = p1 + p2 + l1 + l2
            caller = caller_state["val"]
            other = "B" if caller == "A" else "A"
            close_dlg(dlg)

            if is_2v2:
                cmp_info = f"Penutup {p1} vs Kiri {l1} & Kanan {l2}"
                if (l1 < p1) or (l2 < p1):
                    trigger_voice("beradu_kalah")
                    apply_points(other, tot * 2, f"KALAH ADU 2X ({cmp_info})", ignore_modifiers=True)
                elif (l1 > p1) and (l2 > p1):
                    trigger_voice("beradu_menang")
                    apply_points(caller, tot, f"MENANG ADU ({cmp_info})", ignore_modifiers=True)
                else:
                    trigger_voice("beradu_seri")
                    apply_points(other, p1 + p2, f"BERADU SERI ({cmp_info})", ignore_modifiers=True)
            else:
                if p1 == l1:
                    trigger_voice("beradu_seri")
                    apply_points(other, p1, f"BERADU SERI ({p1}={l1})", ignore_modifiers=True)
                elif p1 < l1:
                    trigger_voice("beradu_menang")
                    apply_points(caller, tot, f"MENANG ADU ({p1} vs {l1})", ignore_modifiers=True)
                else:
                    trigger_voice("beradu_kalah")
                    apply_points(other, tot * 2, f"KALAH ADU 2X ({p1} vs {l1})", ignore_modifiers=True)

        box_pemanggil = ft.Container(
            padding=10,
            border_radius=12,
            bgcolor="#1A1520",
            border=border_all(1, "#7F1D1D"),
            content=ft.Column([hdr_pemanggil, ft.Row([tf_p1, tf_p2], spacing=8)], spacing=6, tight=True),
        )
        box_lawan = ft.Container(
            padding=10,
            border_radius=12,
            bgcolor="#121A2B",
            border=border_all(1, "#1E3A8A"),
            content=ft.Column([hdr_lawan, ft.Row([tf_l1, tf_l2], spacing=8)], spacing=6, tight=True),
        )
        box_summary = ft.Container(
            padding=10,
            border_radius=12,
            bgcolor="#0F1E2E",
            border=border_all(1, "#0284C7"),
            content=ft.Column([summary_line1, summary_line2], spacing=3, tight=True),
        )

        refresh_beradu_preview()

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("⚔ Hitung Batu Beradu (Kiri & Kanan)", size=17, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [ft.Row([btn_pemanggil_a, btn_pemanggil_b], spacing=8), box_pemanggil, box_lawan, box_summary],
                tight=True,
                spacing=9,
                width=390,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                make_pill("Batal", lambda _: close_dlg(dlg), bgcolor="transparent", color="#94A3B8", width=80, height=38)[0],
                make_pill("Hitung & Tambah Poin", proses_adu, bgcolor="#10B981", color="#06281E", width=175, height=38, radius=18)[0],
            ],
        )
        open_dlg(dlg)

    def open_kalkulator_dialog(e=None):
        trigger_sfx("click")
        target_name = state["team_a"] if state["active_team"] == "A" else state["team_b"]
        calc_items = []
        total_lbl = ft.Text("Total Hitungan: 0 poin", size=18, weight=ft.FontWeight.W_900, color="#FDE047")
        detail_lbl = ft.Text("Ketuk angka sisa batu di bawah untuk menjumlahkan:", size=11.5, color="#94A3B8")

        def sync_calc():
            s = sum(calc_items)
            total_lbl.value = f"Total Hitungan: {s} poin"
            detail_lbl.value = " + ".join(str(x) for x in calc_items) if calc_items else "Ketuk angka sisa batu di bawah untuk menjumlahkan:"
            page.update()

        def push_num(n: int):
            calc_items.append(n)
            trigger_sfx("click")
            sync_calc()

        def pop_num(_):
            if calc_items:
                calc_items.pop()
                trigger_sfx("click")
                sync_calc()

        def clear_calc(_):
            calc_items.clear()
            trigger_sfx("click")
            sync_calc()

        def apply_calc(_):
            tot = sum(calc_items)
            if tot <= 0:
                show_snack("Total masih 0 poin.")
                return
            close_dlg(dlg)
            apply_points(state["active_team"], tot, f"KALKULATOR ({'+'.join(str(x) for x in calc_items)})")

        pad_rows = []
        for row_nums in [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]:
            pad_rows.append(
                ft.Row(
                    [
                        make_pill(f"+{n}", lambda _, v=n: push_num(v), bgcolor="#1E293B", border_color="#334155", expand=True, height=38)[0]
                        for n in row_nums
                    ],
                    spacing=6,
                )
            )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text(f"🧮 Kalkulator Sisa Batu → {target_name}", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
                    ft.Container(
                        padding=10,
                        border_radius=10,
                        bgcolor="#0F172A",
                        border=border_all(1, "#334155"),
                        content=ft.Column([total_lbl, detail_lbl], spacing=4, tight=True),
                    ),
                    *pad_rows,
                    ft.Row(
                        [
                            make_pill("Hapus 1", pop_num, bgcolor="#334155", expand=True, height=34)[0],
                            make_pill("Reset 0", clear_calc, bgcolor="#7F1D1D", expand=True, height=34)[0],
                        ],
                        spacing=6,
                    ),
                ],
                tight=True,
                spacing=8,
                width=350,
            ),
            actions=[
                make_pill("Batal", lambda _: close_dlg(dlg), bgcolor="transparent", color="#94A3B8", width=80, height=36)[0],
                make_pill("Tambahkan ke Skor", apply_calc, bgcolor="#10B981", color="#06281E", width=155, height=36)[0],
            ],
        )
        open_dlg(dlg)

    def open_balak_dialog(e=None):
        trigger_sfx("click")

        def pilih_balak(val: int):
            state["balak_num"] = val
            close_dlg(dlg)
            add_log(f"Pembuka Balak {val}-{val} ditetapkan")
            trigger_sfx("beep")
            trigger_voice(f"balak_{val}")
            persist_state()
            refresh_ui()

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("Pilih Balak Pembuka Ronde", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
                    ft.Row(
                        [
                            make_pill(
                                f"BALAK {i}-{i}",
                                lambda _, v=i: pilih_balak(v),
                                bgcolor="#1E293B",
                                color="#FDE047",
                                border_color="#475569",
                                expand=True,
                                height=38,
                            )[0]
                        ]
                    )
                    for i in range(6, -1, -1)
                ],
                tight=True,
                spacing=6,
                width=280,
            ),
            actions=[make_pill("Tutup", lambda _: close_dlg(dlg), width=90, height=34)[0]],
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
                    bgcolor="#0F172A",
                    border=border_all(1, "#334155"),
                    content=ft.Column(
                        spacing=4,
                        tight=True,
                        controls=[
                            ft.Text(judul, size=12.5, weight=ft.FontWeight.BOLD, color="#FDE047"),
                            ft.Text(isi, size=11.5, color="#E2E8F0"),
                        ],
                    ),
                )
            )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("📖 Pasal-Pasal Penting Regulasi ORADO", size=16, weight=ft.FontWeight.BOLD, color="#38BDF8"),
            content=ft.Column(
                pasal_cards,
                tight=True,
                spacing=7,
                width=390,
                height=340,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[make_pill("Tutup", lambda _: close_dlg(dlg), bgcolor="#0284C7", color="#FFFFFF", width=95, height=36)[0]],
        )
        open_dlg(dlg)

    def open_koreksi_dialog(e=None):
        trigger_sfx("click")
        sa_tf = ft.TextField(label=f"Skor {state['team_a']}", value=str(state["score_a"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True)
        sb_tf = ft.TextField(label=f"Skor {state['team_b']}", value=str(state["score_b"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True)
        seta_tf = ft.TextField(label=f"Set {state['team_a']}", value=str(state["sets_a"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True)
        setb_tf = ft.TextField(label=f"Set {state['team_b']}", value=str(state["sets_b"]), keyboard_type=ft.KeyboardType.NUMBER, dense=True)
        reason_tf = ft.TextField(label="Catatan Koreksi", value="Koreksi hitungan batu", dense=True)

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
                    f"• {state['team_a']}: Poin {nsa} | Set {nseta}\n"
                    f"• {state['team_b']}: Poin {nsb} | Set {nsetb}\n"
                    f"Alasan: {rsn}"
                ),
                confirm_label="Ya, Simpan Koreksi",
                on_confirm=commit_koreksi,
                accent_color="#0F766E",
            )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("✎ Koreksi Manual Skor", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [ft.Row([sa_tf, sb_tf], spacing=8), ft.Row([seta_tf, setb_tf], spacing=8), reason_tf],
                tight=True,
                spacing=8,
                width=340,
            ),
            actions=[
                make_pill("Batal", lambda _: close_dlg(dlg), width=85, height=36)[0],
                make_pill("Lanjut Konfirmasi", ask_confirm_koreksi, bgcolor="#10B981", color="#06281E", width=145, height=36)[0],
            ],
        )
        open_dlg(dlg)

    def open_pelanggaran_dialog(e=None):
        if state["match_over"]:
            show_snack("Pertandingan sudah selesai.")
            return
        trigger_sfx("sfx_whistle")

        off_sel = {"val": state["active_team"]}
        btn_oa, lbl_oa = make_pill(f"Pelanggar: {state['team_a']}", None, bgcolor="#EF4444", color="#FFFFFF", expand=True, height=36)
        btn_ob, lbl_ob = make_pill(f"Pelanggar: {state['team_b']}", None, bgcolor="#1E293B", color="#94A3B8", expand=True, height=36)

        def set_off(c: str):
            off_sel["val"] = c
            btn_oa.bgcolor = "#EF4444" if c == "A" else "#1E293B"
            lbl_oa.color = "#FFFFFF" if c == "A" else "#94A3B8"
            btn_ob.bgcolor = "#3B82F6" if c == "B" else "#1E293B"
            lbl_ob.color = "#FFFFFF" if c == "B" else "#94A3B8"
            page.update()

        btn_oa.on_click = lambda _: set_off("A")
        btn_ob.on_click = lambda _: set_off("B")
        set_off(off_sel["val"])

        def eksekusi_hukum(jenis: str, offender: str):
            beneficiary = "B" if offender == "A" else "A"
            off_name = state["team_a"] if offender == "A" else state["team_b"]
            trigger_fx("penalty_transfer", visual_side_for_team(beneficiary))

            if jenis == "ringan":
                trigger_sfx("sfx_whistle")
                trigger_voice("ringan")
                add_log(f"PERINGATAN RINGAN untuk {off_name}")
                persist_state()
                refresh_ui()
            elif jenis == "p11":
                trigger_voice("penalti_11")
                apply_points(beneficiary, 11, f"PENALTI +11 ({off_name})", ignore_modifiers=True, advance_round=False)
            elif jenis == "p25":
                trigger_voice("penalti_25")
                apply_points(beneficiary, 25, f"PENALTI +25 ({off_name})", ignore_modifiers=True, advance_round=False)
            elif jenis == "pass50":
                trigger_voice("pass_palsu_50")
                apply_points(beneficiary, 50, f"PASS PALSU +50 ({off_name})", ignore_modifiers=True, advance_round=False)
            elif jenis == "pass_set":
                save_snapshot(f"Pass Palsu Berat ({off_name})")
                trigger_voice("pass_palsu_kalah")
                finish_set(beneficiary, f"PASS PALSU BERAT ({off_name})")
                persist_state()
                refresh_ui()
            elif jenis == "wo":
                save_snapshot(f"Walkover ({off_name})")
                trigger_voice("wo")
                finish_set(beneficiary, f"WALKOVER ({off_name})", force_match_win=True)
                persist_state()
                refresh_ui()

        def minta_konfirmasi_hukum(jenis: str, label_sanksi: str):
            offender = off_sel["val"]
            off_name = state["team_a"] if offender == "A" else state["team_b"]
            ben_name = state["team_b"] if offender == "A" else state["team_a"]
            close_dlg(dlg)
            confirm_critical_action(
                title="Konfirmasi Sanksi ORADO",
                description=f"Terapkan '{label_sanksi}' kepada pelanggar {off_name}?\nKeuntungan poin/kemenangan akan diberikan kepada {ben_name}.",
                confirm_label="Ya, Sah & Jatuhkan",
                on_confirm=lambda: eksekusi_hukum(jenis, offender),
                accent_color="#DC2626",
            )

        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("⚖ Pelanggaran & Penalti ORADO", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
                    ft.Row([btn_oa, btn_ob], spacing=6),
                    ft.Row([make_pill("Peringatan Ringan", lambda _: minta_konfirmasi_hukum("ringan", "Peringatan Ringan"), expand=True, height=36)[0]]),
                    ft.Row([make_pill("Penalti +11 Poin ke Lawan", lambda _: minta_konfirmasi_hukum("p11", "Penalti +11 Poin"), bgcolor="#991B1B", expand=True, height=36)[0]]),
                    ft.Row([make_pill("Penalti +25 Poin ke Lawan", lambda _: minta_konfirmasi_hukum("p25", "Penalti +25 Poin"), bgcolor="#B91C1C", expand=True, height=36)[0]]),
                    ft.Row([make_pill("Pass Palsu (+50 Poin ke Lawan)", lambda _: minta_konfirmasi_hukum("pass50", "Pass Palsu +50 Poin"), bgcolor="#B45309", expand=True, height=36)[0]]),
                    ft.Row([make_pill("Pass Palsu Berat (Kalah Set)", lambda _: minta_konfirmasi_hukum("pass_set", "Pass Palsu Berat (Kalah Set)"), bgcolor="#DC2626", expand=True, height=36)[0]]),
                    ft.Row([make_pill("Walkover / Diskualifikasi (Kalah Laga)", lambda _: minta_konfirmasi_hukum("wo", "Walkover / Kalah Laga"), bgcolor="#7F1D1D", expand=True, height=36)[0]]),
                ],
                tight=True,
                spacing=6,
                width=340,
            ),
            actions=[make_pill("Tutup", lambda _: close_dlg(dlg), width=90, height=34)[0]],
        )
        open_dlg(dlg)

    def open_setup_dialog(e=None):
        trigger_sfx("click")
        casual = is_casual()

        mode_sel = {"val": state["match_mode"]}
        fmt_sel = {"val": state["format"]}
        dur_sel = {"val": state["timer_preset"]}

        btn_2v2, lbl_2v2 = make_pill("2 VS 2 (Pasangan)", None, expand=True, height=34)
        btn_1v1, lbl_1v1 = make_pill("1 VS 1 (Tunggal)", None, expand=True, height=34)
        btn_bo3, lbl_bo3 = make_pill("BO3 (2 Set)", None, expand=True, height=34)
        btn_bo5, lbl_bo5 = make_pill("BO5 (3 Set)", None, expand=True, height=34)

        dur_pills = {}
        for sec_v, sec_lbl in [(30, "30s"), (45, "45s"), (60, "60s"), (300, "5m")]:
            b, l = make_pill(sec_lbl, None, expand=True, height=32)
            dur_pills[sec_v] = (b, l)

        dur_row = ft.Row([dur_pills[k][0] for k in [30, 45, 60, 300]], spacing=5, visible=not casual)

        ev_tf = ft.TextField(label="Nama Kejuaraan / Event", value=state["event_name"], dense=True, visible=not casual)
        venue_tf = ft.TextField(label="Lokasi / Venue Turnamen", value=state["venue_name"], dense=True, visible=not casual)
        table_tf = ft.TextField(label="Nomor Meja", value=state["table_no"], expand=True, dense=True)
        stage_tf = ft.TextField(label="Babak / Stage", value=state["stage_name"], expand=True, dense=True)
        table_stage_row = ft.Row([table_tf, stage_tf], spacing=6, visible=not casual)

        ta_tf = ft.TextField(label="Nama Tim Merah", value=state["team_a"], dense=True)
        pa1_tf = ft.TextField(label="Pemain M1 (Merah 1)", value=state["player_a1"], expand=True, dense=True)
        pa2_tf = ft.TextField(label="Pemain M2 (Merah 2)", value=state["player_a2"], expand=True, dense=True)
        tb_tf = ft.TextField(label="Nama Tim Biru", value=state["team_b"], dense=True)
        pb1_tf = ft.TextField(label="Pemain B1 (Biru 1)", value=state["player_b1"], expand=True, dense=True)
        pb2_tf = ft.TextField(label="Pemain B2 (Biru 2)", value=state["player_b2"], expand=True, dense=True)

        ref_tf = ft.TextField(label="Nama Wasit Utama", value=state["ref_name"], expand=True, dense=True)
        refid_tf = ft.TextField(label="ID / Lisensi Wasit", value=state["ref_id"], expand=True, dense=True)
        ref_row = ft.Row([ref_tf, refid_tf], spacing=6, visible=not casual)

        red_tf = ft.TextField(label="Kapten Merah", value=state["red_name"], expand=True, dense=True)
        blue_tf = ft.TextField(label="Kapten Biru", value=state["blue_name"], expand=True, dense=True)
        cap_row = ft.Row([red_tf, blue_tf], spacing=6, visible=not casual)

        def sync_setup():
            m = mode_sel["val"]
            btn_2v2.bgcolor = "#10B981" if m == "2V2" else "#1E293B"
            lbl_2v2.color = "#06281E" if m == "2V2" else "#E2E8F0"
            btn_1v1.bgcolor = "#10B981" if m == "1V1" else "#1E293B"
            lbl_1v1.color = "#06281E" if m == "1V1" else "#E2E8F0"
            pa2_tf.visible = m == "2V2"
            pb2_tf.visible = m == "2V2"

            f = fmt_sel["val"]
            btn_bo3.bgcolor = "#38BDF8" if f == "BO3" else "#1E293B"
            lbl_bo3.color = "#06281E" if f == "BO3" else "#E2E8F0"
            btn_bo5.bgcolor = "#38BDF8" if f == "BO5" else "#1E293B"
            lbl_bo5.color = "#06281E" if f == "BO5" else "#E2E8F0"

            for sv, (bc, lc) in dur_pills.items():
                act = dur_sel["val"] == sv
                bc.bgcolor = "#FACC15" if act else "#1E293B"
                lc.color = "#0F172A" if act else "#E2E8F0"

        btn_2v2.on_click = lambda _: (mode_sel.update({"val": "2V2"}), sync_setup(), page.update())
        btn_1v1.on_click = lambda _: (mode_sel.update({"val": "1V1"}), sync_setup(), page.update())
        btn_bo3.on_click = lambda _: (fmt_sel.update({"val": "BO3"}), sync_setup(), page.update())
        btn_bo5.on_click = lambda _: (fmt_sel.update({"val": "BO5"}), sync_setup(), page.update())
        for sv, (bc, _) in dur_pills.items():
            bc.on_click = lambda _, v=sv: (dur_sel.update({"val": v}), sync_setup(), page.update())
        sync_setup()

        def simpan(_):
            state["match_mode"] = mode_sel["val"]
            state["format"] = fmt_sel["val"]
            state["team_a"] = (ta_tf.value or "TIM MERAH").strip().upper()
            state["player_a1"] = (pa1_tf.value or "Pemain M1").strip()
            state["player_a2"] = (pa2_tf.value or "Pemain M2").strip()
            state["team_b"] = (tb_tf.value or "TIM BIRU").strip().upper()
            state["player_b1"] = (pb1_tf.value or "Pemain B1").strip()
            state["player_b2"] = (pb2_tf.value or "Pemain B2").strip()
            if not casual:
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
            add_log(f"Setup Pemain: {state['team_a']} vs {state['team_b']} ({state['match_mode']} • {state['format']})")
            persist_state()
            refresh_ui()

        setup_title = "⚙ Setup Pemain & Format (Mode Santai)" if casual else "⚙ Setup Pertandingan, Wasit & Pemain"
        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text(setup_title, size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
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
                spacing=7,
                width=370,
                height=360 if not casual else 270,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                make_pill("Batal", lambda _: close_dlg(dlg), width=85, height=36)[0],
                make_pill("Simpan", simpan, bgcolor="#10B981", color="#06281E", width=110, height=36)[0],
            ],
        )
        open_dlg(dlg)

    # =========================================================================
    # PREVIEW BERITA ACARA, CATATAN WASIT, GORES TTD & ARSIP
    # =========================================================================
    def open_preview_berita_acara(p: dict):
        trigger_sfx("click")
        sets_txt = "\n".join(p["set_summary"]) if p["set_summary"] else "• Belum ada set selesai"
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
            f"PENGESAHAN & TIMESTAMP:\n"
            f"• Wasit ({p['ref_name']} / ID: {p['ref_id']}): {p['ref_dec']} {('(' + p['ref_ts'] + ')') if p['ref_ts'] else ''}\n"
            f"• Kapten Merah ({p['red_name']}): {p['red_dec']} {('(' + p['red_ts'] + ')') if p['red_ts'] else ''}\n"
            f"• Kapten Biru ({p['blue_name']}): {p['blue_dec']} {('(' + p['blue_ts'] + ')') if p['blue_ts'] else ''}\n"
            f"--------------------------------------------------\n"
            f"LOG TERAKHIR:\n{logs_txt}"
        )

        dlg_prev = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("📄 Preview Berita Acara Resmi", size=16, weight=ft.FontWeight.BOLD, color="#38BDF8"),
            content=ft.Container(
                width=400,
                height=360,
                padding=10,
                border_radius=10,
                bgcolor="#0B0F19",
                border=border_all(1, "#334155"),
                content=ft.Column(
                    scroll=ft.ScrollMode.AUTO,
                    controls=[ft.Text(preview_body, size=11, font_family="monospace", selectable=True, color="#E2E8F0")],
                ),
            ),
            actions=[
                make_pill("Kembali", lambda _: close_dlg(dlg_prev), width=85, height=36)[0],
                make_pill("✓ Sahkan & Arsipkan", lambda _: (close_dlg(dlg_prev), archive_current_match(False)), bgcolor="#0284C7", width=155, height=36)[0],
                make_pill("Cetak PDF A4", lambda _: send_bridge("export_pdf_a4", p), bgcolor="#10B981", color="#06281E", width=115, height=36)[0],
            ],
        )
        open_dlg(dlg_prev)

    def open_berita_acara_dialog(e=None):
        if is_casual():
            show_snack("Berita Acara resmi hanya aktif pada 🏆 Mode Resmi.")
            return
        trigger_sfx("click")

        PRESET_NOTES = [
            "Pertandingan berjalan tertib & sah sesuai regulasi ORADO.",
            "Kemenangan sah melalui perhitungan sistem Batu Beradu.",
            "Kemenangan set/laga disertai keputusan sanksi/penalti resmi wasit.",
        ]
        note_tf = ft.TextField(
            label="Catatan Resmi Wasit (Bisa pilih poin cepat atau ketik manual)",
            value=state["ref_note"],
            multiline=True,
            min_lines=2,
            max_lines=3,
            dense=True,
            text_size=12,
        )

        def set_preset_note(txt: str):
            state["ref_note"] = txt
            note_tf.value = txt
            persist_state()
            trigger_sfx("click")
            page.update()

        note_tf.on_change = lambda ev: state.update({"ref_note": ev.control.value or ""})

        preset_btns = ft.Column(
            spacing=4,
            tight=True,
            controls=[
                make_pill("1. Pertandingan tertib & sah sesuai regulasi ORADO", lambda _: set_preset_note(PRESET_NOTES[0]), bgcolor="#0F172A", color="#CBD5E1", border_color="#334155", height=30, font_size=11)[0],
                make_pill("2. Kemenangan sah melalui sistem Batu Beradu", lambda _: set_preset_note(PRESET_NOTES[1]), bgcolor="#0F172A", color="#CBD5E1", border_color="#334155", height=30, font_size=11)[0],
                make_pill("3. Kemenangan disertai sanksi/penalti resmi wasit", lambda _: set_preset_note(PRESET_NOTES[2]), bgcolor="#0F172A", color="#CBD5E1", border_color="#334155", height=30, font_size=11)[0],
            ],
        )

        btn_ref, lbl_ref = make_pill(f"Wasit: {state['ref_dec']}", None, expand=True, height=33)
        btn_red, lbl_red = make_pill(f"Merah: {state['red_dec']}", None, expand=True, height=33)
        btn_blu, lbl_blu = make_pill(f"Biru: {state['blue_dec']}", None, expand=True, height=33)
        ts_info_txt = ft.Text(size=10.5, color="#94A3B8")

        def sync_signs():
            lbl_ref.value = f"Wasit: {state['ref_dec']}"
            btn_ref.bgcolor = "#059669" if state["ref_dec"] == "SAH ✓" else "#1E293B"
            lbl_ref.color = "#FFFFFF"

            lbl_red.value = f"Merah: {state['red_dec']}"
            btn_red.bgcolor = "#059669" if state["red_dec"] == "SAH ✓" else "#1E293B"
            lbl_red.color = "#FFFFFF"

            lbl_blu.value = f"Biru: {state['blue_dec']}"
            btn_blu.bgcolor = "#059669" if state["blue_dec"] == "SAH ✓" else "#1E293B"
            lbl_blu.color = "#FFFFFF"

            ts_parts = []
            if state["ref_ts"]:
                ts_parts.append(f"Wasit: {state['ref_ts']}")
            if state["red_ts"]:
                ts_parts.append(f"Merah: {state['red_ts']}")
            if state["blue_ts"]:
                ts_parts.append(f"Biru: {state['blue_ts']}")
            ts_info_txt.value = "🕒 " + (" | ".join(ts_parts) if ts_parts else "Ketuk tombol pengesahan / gores TTD untuk merekam timestamp WIB.")

        def toggle_sign(k: str, ts_key: str):
            if state[k] != "SAH ✓":
                state[k] = "SAH ✓"
                state[ts_key] = format_wib_full()
            else:
                state[k] = "BELUM SAH"
                state[ts_key] = ""
            persist_state()
            trigger_sfx("beep")
            sync_signs()
            page.update()

        btn_ref.on_click = lambda _: toggle_sign("ref_dec", "ref_ts")
        btn_red.on_click = lambda _: toggle_sign("red_dec", "red_ts")
        btn_blu.on_click = lambda _: toggle_sign("blue_dec", "blue_ts")
        sync_signs()

        def open_signature_pad(_):
            now_wib = format_wib_full()
            if not state["ref_ts"]:
                state["ref_ts"] = now_wib
            if not state["red_ts"]:
                state["red_ts"] = now_wib
            if not state["blue_ts"]:
                state["blue_ts"] = now_wib
            sync_signs()
            persist_state()
            page.update()
            send_bridge(
                "open_sig_pad",
                {
                    "ref_name": f"{state['ref_name']} ({state['ref_id']})",
                    "red_name": state["red_name"],
                    "blue_name": state["blue_name"],
                    "timestamp_wib": now_wib,
                },
            )
            show_snack("Kanvas Gores TTD dibuka! Silakan gores TTD di layar lalu ketuk Simpan.")

        archive_list_col = ft.Column(tight=True, spacing=5)
        archive_hdr_txt = ft.Text(f"📂 Arsip Pertandingan Resmi ({len(state['archive'])})", size=12, weight=ft.FontWeight.BOLD, color="#38BDF8")

        def rebuild_archive_inline():
            archive_hdr_txt.value = f"📂 Arsip Pertandingan Resmi ({len(state['archive'])})"
            archive_list_col.controls.clear()
            if not state["archive"]:
                archive_list_col.controls.append(ft.Text("Belum ada pertandingan tersimpan di Arsip Resmi.", size=11, color="#94A3B8"))
            else:
                for idx, rec in enumerate(state["archive"]):
                    txt = (
                        f"#{idx + 1} • {rec['timestamp']} • {rec['table_no']}\n"
                        f"{rec['team_a']} [Set {rec['sets_a']}] ({rec['score_a']}) vs {rec['team_b']} [Set {rec['sets_b']}] ({rec['score_b']})\n"
                        f"{rec['status_label']}"
                    )
                    archive_list_col.controls.append(
                        ft.Container(
                            bgcolor="#0B0F19",
                            border=border_all(1, "#334155"),
                            border_radius=8,
                            padding=7,
                            content=ft.Row(
                                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                                controls=[
                                    ft.Text(txt, size=10.5, expand=True, color="#E2E8F0"),
                                    make_pill(
                                        "PDF A4",
                                        lambda _, r=rec: send_bridge("export_pdf_a4", r),
                                        bgcolor="#10B981",
                                        color="#06281E",
                                        width=68,
                                        height=30,
                                        font_size=10.5,
                                    )[0],
                                ],
                            ),
                        )
                    )

        rebuild_archive_inline()

        def do_preview(_):
            state["ref_note"] = (note_tf.value or "").strip()
            persist_state()
            open_preview_berita_acara(build_report_payload())

        def export_pdf(_):
            state["ref_note"] = (note_tf.value or "").strip()
            persist_state()
            send_bridge("export_pdf_a4", build_report_payload())
            show_snack("Membuka Berita Acara PDF A4 Resmi...")

        def export_json_backup(_):
            state["ref_note"] = (note_tf.value or "").strip()
            persist_state()
            send_bridge(
                "export_json",
                {
                    "filename": f"Backup_ORADO_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.json",
                    "payload": {"current": build_report_payload(), "archive": state["archive"]},
                },
            )
            show_snack("Backup JSON diunduh.")

        def export_csv_rekap(_):
            send_bridge(
                "export_csv",
                {
                    "filename": f"Rekap_Turnamen_ORADO_{datetime.datetime.now().strftime('%Y%m%d')}.csv",
                    "archive": state["archive"] if state["archive"] else [build_report_payload()],
                },
            )
            show_snack("Rekap CSV Turnamen diunduh.")

        def import_json_backup(_):
            send_bridge("import_json_trigger", {})
            show_snack("Pilih file Backup JSON ORADO untuk memulihkan arsip...")

        log_preview = "\n".join(state["logs"][:12]) if state["logs"] else "Belum ada catatan pertandingan."
        dlg = ft.AlertDialog(
            modal=True,
            bgcolor="#161B26",
            title=ft.Text("📋 Berita Acara, TTD & Arsip Laga", size=16, weight=ft.FontWeight.BOLD),
            content=ft.Column(
                [
                    ft.Text(f"{state['venue_name']} • {state['table_no']} • {state['stage_name']} ({state['match_mode']} • {state['format']})", size=11.5, weight=ft.FontWeight.BOLD),
                    ft.Text(f"Wasit: {state['ref_name']} (ID: {state['ref_id']})", size=11, color="#38BDF8"),
                    ft.Row(
                        spacing=10,
                        controls=[
                            ft.Text(f"{state['team_a']}: Set {state['sets_a']} ({state['score_a']})", color="#F87171", weight=ft.FontWeight.BOLD, size=12),
                            ft.Text(f"{state['team_b']}: Set {state['sets_b']} ({state['score_b']})", color="#60A5FA", weight=ft.FontWeight.BOLD, size=12),
                        ],
                    ),
                    ft.Text("Catatan Wasit (3 Poin ORADO / Ketik Manual):", size=11.5, weight=ft.FontWeight.BOLD, color="#FDE047"),
                    preset_btns,
                    note_tf,
                    ft.Row([btn_ref, btn_red, btn_blu], spacing=5),
                    ts_info_txt,
                    ft.Row(
                        [
                            make_pill(
                                "✍️ Gores Tanda Tangan Langsung (Sentuh / Mouse)",
                                open_signature_pad,
                                bgcolor="#7C3AED",
                                color="#FFFFFF",
                                expand=True,
                                height=36,
                                font_size=12,
                            )[0]
                        ]
                    ),
                    ft.Container(
                        content=ft.Text(log_preview, size=10.5, selectable=True),
                        bgcolor="#0B0F19",
                        padding=8,
                        border_radius=8,
                        height=80,
                    ),
                    ft.Divider(height=6, color="#334155"),
                    archive_hdr_txt,
                    ft.Row(
                        spacing=5,
                        controls=[
                            make_pill("Backup JSON", export_json_backup, bgcolor="#1E293B", border_color="#475569", expand=True, height=30, font_size=10.5)[0],
                            make_pill("Import JSON", import_json_backup, bgcolor="#1E293B", border_color="#475569", expand=True, height=30, font_size=10.5)[0],
                            make_pill("Rekap CSV", export_csv_rekap, bgcolor="#1E293B", border_color="#475569", expand=True, height=30, font_size=10.5)[0],
                        ],
                    ),
                    archive_list_col,
                ],
                tight=True,
                spacing=6,
                width=410,
                height=400,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                make_pill("Tutup", lambda _: close_dlg(dlg), width=66, height=36)[0],
                make_pill("Preview", do_preview, bgcolor="#0284C7", width=82, height=36)[0],
                make_pill("PDF A4 Resmi", export_pdf, bgcolor="#10B981", color="#06281E", width=116, height=36)[0],
            ],
        )
        open_dlg(dlg)

    # =========================================================================
    # AKSI TOMBOL KONTROL, TUKAR SISI MEJA & BUKA-TUTUP KAPSUL INPUT
    # =========================================================================
    def toggle_swap_sides(e=None):
        state["swap_sides"] = not state["swap_sides"]
        trigger_sfx("click")
        pos_msg = "🔵 Biru Kiri | 🔴 Merah Kanan" if state["swap_sides"] else "🔴 Merah Kiri | 🔵 Biru Kanan"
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
        trigger_sfx("click")
        refresh_ui()

    def set_1x(e=None):
        state["x2_mode"] = False
        trigger_sfx("click")
        refresh_ui()

    def toggle_2x(e=None):
        state["x2_mode"] = not state["x2_mode"]
        trigger_sfx("sfx_combo" if state["x2_mode"] else "click")
        if state["x2_mode"]:
            trigger_voice("2x")
        refresh_ui()

    def toggle_balak50(e=None):
        state["balak50_mode"] = not state["balak50_mode"]
        trigger_sfx("sfx_combo" if state["balak50_mode"] else "click")
        if state["balak50_mode"]:
            trigger_voice("balak50")
        refresh_ui()

    def _exec_apollo(team: str):
        tname = state["team_a"] if team == "A" else state["team_b"]
        save_snapshot(f"APOLLO {tname}")
        if team == "A":
            state["sets_a"] = max(state["sets_a"], 2)
        else:
            state["sets_b"] = max(state["sets_b"], 2)
        state["capsule_open"] = False
        state["set_summary"].append(
            f"Set {state['set_no']} (Balak {state['balak_num']}-{state['balak_num']}): {state['team_a']} ({state['score_a']}) vs {state['team_b']} ({state['score_b']}) — {tname} [APOLLO 2 SET]"
        )
        add_log(f"APOLLO! {tname} menang mutlak 2 set langsung")
        record_match_completion(team, "APOLLO 2 SET LANGSUNG")
        persist_state()
        refresh_ui()

    def trigger_apollo(e=None):
        if state["match_over"]:
            return
        team = state["active_team"]
        tname = state["team_a"] if team == "A" else state["team_b"]
        confirm_critical_action(
            title="Konfirmasi Kemenangan APOLLO",
            description=f"Yakin nyatakan APOLLO untuk {tname}?\n{tname} akan langsung dinyatakan menang mutlak 2 set dan pertandingan selesai.",
            confirm_label="Ya, Sah APOLLO!",
            on_confirm=lambda: _exec_apollo(team),
            accent_color="#9333EA",
        )

    def _exec_7balak(team: str):
        side = visual_side_for_team(team)
        trigger_sfx("sfx_7balak")
        trigger_voice("7balak")
        trigger_fx("meteors_7balak", side)
        trigger_lightning(side)
        apply_points(team, 101, "7 BALAK KUNCI", ignore_modifiers=True, instant_win_set=True)

    def trigger_7balak(e=None):
        if state["match_over"]:
            return
        team = state["active_team"]
        tname = state["team_a"] if team == "A" else state["team_b"]
        confirm_critical_action(
            title="Konfirmasi Kemenangan 7 BALAK",
            description=f"Yakin nyatakan 7 BALAK (Kunci 101 Poin) untuk {tname}?\n{tname} langsung memenangkan Set {state['set_no']} saat ini.",
            confirm_label="Ya, Sah 7 Balak!",
            on_confirm=lambda: _exec_7balak(team),
            accent_color="#D97706",
        )

    def quick_penalty_11(e=None):
        if state["match_over"]:
            return
        team = state["active_team"]
        tname = state["team_a"] if team == "A" else state["team_b"]
        confirm_critical_action(
            title="Konfirmasi Penalti +11 Poin",
            description=f"Berikan penalti +11 poin tambahan kepada {tname}?",
            confirm_label="Ya, Tambah +11",
            on_confirm=lambda: (
                trigger_sfx("sfx_whistle"),
                trigger_voice("penalti_11"),
                apply_points(team, 11, "PENALTI +11", ignore_modifiers=True, advance_round=False, auto_close_capsule=False),
            ),
            accent_color="#B91C1C",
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
        show_snack(f"↩ Dibatalkan: {undone_desc}")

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

    def cycle_timer_preset(e=None):
        presets = [30, 45, 60, 300]
        cur = state["timer_preset"]
        nxt = presets[(presets.index(cur) + 1) % len(presets)] if cur in presets else 30
        state["timer_preset"] = nxt
        state["timer_sec"] = nxt
        state["timer_running"] = False
        state["warned_10s"] = False
        trigger_sfx("click")
        refresh_ui()

    def toggle_timer(e=None):
        if state["timer_sec"] <= 0:
            state["timer_sec"] = state["timer_preset"]
            state["warned_10s"] = False
        state["timer_running"] = not state["timer_running"]
        trigger_sfx("beep" if state["timer_running"] else "click")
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
            trigger_sfx("sfx_big_score")
            trigger_voice("skor_besar")
            show_snack("Suara Wasit & Efek Bunyi AKTIF")
        else:
            show_snack("Suara DIMATIKAN")
        persist_state()
        refresh_ui()

    def toggle_theme(e=None):
        state["daylight"] = not state["daylight"]
        page.theme_mode = ft.ThemeMode.LIGHT if state["daylight"] else ft.ThemeMode.DARK
        page.bgcolor = "#FFFFFF" if state["daylight"] else "#060A12"
        send_bridge("theme", {"daylight": state["daylight"]})
        trigger_sfx("click")
        persist_state()
        refresh_ui()

    async def timer_worker():
        while True:
            await asyncio.sleep(1.0)
            if not is_casual() and state["timer_running"] and state["timer_sec"] > 0:
                state["timer_sec"] -= 1
                if state["timer_sec"] == 10 and not state["warned_10s"]:
                    state["warned_10s"] = True
                    trigger_voice("10_detik")
                if 1 <= state["timer_sec"] <= 3:
                    trigger_sfx("tick_321")
                if state["timer_sec"] == 0:
                    state["timer_running"] = False
                    trigger_sfx("sfx_whistle")
                    trigger_voice("waktu_habis")
                    add_log("WAKTU GILIRAN HABIS")
                    persist_state()
                refresh_ui()

    # =========================================================================
    # KOMPONEN UI UTAMA (ARENA RESPONSIF + SAKLAR 🏆 RESMI | ☕ SANTAI)
    # =========================================================================
    domino_pip_l = ft.Text("0", size=11, weight=ft.FontWeight.W_900, color="#DC2626")
    domino_pip_r = ft.Text("0", size=11, weight=ft.FontWeight.W_900, color="#DC2626")
    domino_tile_badge = ft.Container(
        on_click=open_balak_dialog,
        tooltip="Balak Pembuka (otomatis bergeser tiap ganti set, ketuk untuk ubah manual)",
        bgcolor="#F8FAFC",
        border_radius=4,
        border=border_all(1, "#94A3B8"),
        padding=pad(4, 0, 4, 0),
        height=18,
        content=ft.Row(
            spacing=4,
            tight=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                domino_pip_l,
                ft.Container(width=1, height=12, bgcolor="#94A3B8"),
                domino_pip_r,
            ],
        ),
    )

    live_status_txt = ft.Text(
        "● LIVE — SET 1 — RONDE 1",
        size=11.5,
        weight=ft.FontWeight.W_900,
        color="#10B981",
        max_lines=1,
        overflow=ft.TextOverflow.ELLIPSIS,
    )
    top_round_lbl = ft.Text(size=10.5, weight=ft.FontWeight.BOLD, color="#E2E8F0")
    autosave_lbl = ft.Text(
        "✓ Siap",
        size=10,
        color="#38BDF8",
        weight=ft.FontWeight.BOLD,
        max_lines=1,
        overflow=ft.TextOverflow.ELLIPSIS,
    )

    prof_official_pill, prof_official_txt = make_pill(
        "🏆 Resmi",
        lambda _: request_switch_profile("official"),
        bgcolor="#10B981",
        color="#052E16",
        height=26,
        font_size=10.5,
        radius=6,
        px=7,
        tooltip="Mode Resmi Turnamen ORADO",
    )
    prof_casual_pill, prof_casual_txt = make_pill(
        "☕ Santai",
        lambda _: request_switch_profile("casual"),
        bgcolor="#1E293B",
        color="#94A3B8",
        height=26,
        font_size=10.5,
        radius=6,
        px=7,
        tooltip="Mode Santai Tongkrongan (Aturan tetap 101 ORADO)",
    )
    profile_switcher_box = ft.Container(
        padding=pad(3, 2, 3, 2),
        border_radius=8,
        bgcolor="#0F172A",
        border=border_all(1, "#334155"),
        content=ft.Row(spacing=3, tight=True, controls=[prof_official_pill, prof_casual_pill]),
    )

    casual_session_txt = ft.Text("☕ SESI: 0 - 0", size=10.5, weight=ft.FontWeight.W_900, color="#FDE047")
    casual_reset_pill, _ = make_pill(
        "↻ Reset Sesi",
        reset_casual_session,
        bgcolor="#78350F",
        color="#FDE047",
        height=26,
        font_size=10,
        radius=6,
        px=6,
        tooltip="Reset rekap kemenangan sesi nongkrong",
    )
    casual_session_group = ft.Container(
        visible=False,
        padding=pad(6, 2, 4, 2),
        border_radius=8,
        bgcolor="#1C1917",
        border=border_all(1, "#D97706"),
        content=ft.Row(spacing=5, tight=True, controls=[casual_session_txt, casual_reset_pill]),
    )

    swap_pill, swap_pill_txt = make_pill(
        "⇄ 🔴 Kiri | 🔵 Kanan",
        toggle_swap_sides,
        bgcolor="#1E293B",
        color="#E2E8F0",
        height=28,
        font_size=10.5,
        radius=7,
        px=7,
        tooltip="Tukar Posisi Visual Merah & Biru sesuai meja",
    )

    preset_pill, preset_pill_txt = make_pill("30s", cycle_timer_preset, bgcolor="#1E293B", color="#CBD5E1", height=28, width=40, font_size=11, radius=7, px=4)
    run_timer_pill, run_timer_txt = make_pill("▶ 30s", toggle_timer, bgcolor="#22C55E", color="#052E16", height=28, width=58, font_size=11, radius=7, px=4)
    stop_timer_pill, _ = make_pill("■", stop_reset_timer, bgcolor="#F59E0B", color="#451A03", height=28, width=28, font_size=11, radius=7, px=2)
    pen11_pill, _ = make_pill("+11", quick_penalty_11, bgcolor="#7F1D1D", color="#FCA5A5", border_color="#B91C1C", height=28, width=36, font_size=11, radius=7, px=4)

    timer_group = ft.Container(
        padding=pad(4, 3, 4, 3),
        border_radius=9,
        bgcolor="#0F172A",
        border=border_all(1, "#1E293B"),
        content=ft.Row(spacing=4, tight=True, controls=[preset_pill, run_timer_pill, stop_timer_pill, pen11_pill]),
    )

    sound_pill, sound_pill_txt = make_pill("🔊", toggle_sound, bgcolor="#10B981", color="#052E16", height=30, width=30, font_size=12, radius=7, px=2, tooltip="Suara Wasit")
    theme_pill, theme_pill_txt = make_pill("☀", toggle_theme, bgcolor="#1E293B", color="#FDE047", height=30, width=30, font_size=12, radius=7, px=2, tooltip="Mode Siang / Malam")
    sanksi_pill, _ = make_pill("⚖", open_pelanggaran_dialog, bgcolor="#1E293B", color="#93C5FD", height=30, width=30, font_size=12, radius=7, px=2, tooltip="Pelanggaran & Penalti ORADO")
    ba_pill, _ = make_pill("📋", open_berita_acara_dialog, bgcolor="#1E293B", color="#FDE047", height=30, width=30, font_size=12, radius=7, px=2, tooltip="Berita Acara, TTD & Arsip Laga")
    pasal_hdr_pill, _ = make_pill("📖", open_pasal_dialog, bgcolor="#1E293B", color="#CBD5E1", height=30, width=30, font_size=12, radius=7, px=2, tooltip="Pasal-Pasal Penting ORADO")
    setup_pill, _ = make_pill("⚙", open_setup_dialog, bgcolor="#1E293B", color="#CBD5E1", height=30, width=30, font_size=12, radius=7, px=2, tooltip="Setup Pemain & Format")

    emblem_badge = ft.Container(
        width=34,
        height=34,
        border_radius=8,
        bgcolor="#0F172A",
        border=border_all(1, "#F59E0B"),
        padding=2,
        alignment=ft.alignment.center,
        content=ft.Image(
            src="icon.png",
            width=28,
            height=28,
            fit=ft.ImageFit.CONTAIN,
            error_content=ft.Text("ORADO", size=8, weight=ft.FontWeight.W_900, color="#FDE047"),
        ),
    )

    top_bar = ft.Container(
        padding=pad(8, 4, 8, 4),
        border_radius=10,
        bgcolor="#0B111E",
        border=border_all(1, "#1E293B"),
        content=ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(
                    spacing=8,
                    expand=True,
                    controls=[
                        emblem_badge,
                        ft.Column(
                            spacing=2,
                            tight=True,
                            expand=True,
                            controls=[
                                live_status_txt,
                                ft.Row(
                                    spacing=6,
                                    tight=True,
                                    controls=[
                                        domino_tile_badge,
                                        ft.GestureDetector(on_tap=open_balak_dialog, content=top_round_lbl),
                                        autosave_lbl,
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),
                ft.Row(
                    spacing=4,
                    tight=True,
                    controls=[
                        profile_switcher_box,
                        casual_session_group,
                        swap_pill,
                        timer_group,
                        sound_pill,
                        theme_pill,
                        sanksi_pill,
                        ba_pill,
                        pasal_hdr_pill,
                        setup_pill,
                    ],
                ),
            ],
        ),
    )

    set_badge_a_txt = ft.Text("SET 0", size=11, weight=ft.FontWeight.BOLD, color="#FFFFFF")
    set_badge_b_txt = ft.Text("SET 0", size=11, weight=ft.FontWeight.BOLD, color="#FFFFFF")

    crit_badge_a = ft.Container(
        content=ft.Text("🔥 KRITIS ≥85", size=10.5, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
        bgcolor="#DC2626",
        padding=pad(8, 3, 8, 3),
        border_radius=10,
        visible=False,
    )
    crit_badge_b = ft.Container(
        content=ft.Text("🔥 KRITIS ≥85", size=10.5, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
        bgcolor="#DC2626",
        padding=pad(8, 3, 8, 3),
        border_radius=10,
        visible=False,
    )

    aktif_badge_a = ft.Container(
        bgcolor="#991B1B",
        border=border_all(1, "#FCA5A5"),
        padding=pad(9, 3, 9, 3),
        border_radius=10,
        visible=True,
        content=ft.Text("● AKTIF INPUT", size=10.5, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
    )
    aktif_badge_b = ft.Container(
        bgcolor="#1E40AF",
        border=border_all(1, "#93C5FD"),
        padding=pad(9, 3, 9, 3),
        border_radius=10,
        visible=False,
        content=ft.Text("● AKTIF INPUT", size=10.5, weight=ft.FontWeight.BOLD, color="#FFFFFF"),
    )

    team_a_lbl = ft.Text("TIM MERAH", size=18, weight=ft.FontWeight.W_900, color="#FFFFFF")
    roster_a_lbl = ft.Text("Pemain M1 & Pemain M2", size=11, color="#FECACA")
    score_a_lbl = ft.Text("0", size=90, weight=ft.FontWeight.W_900, color="#FFFFFF")
    sisa_a_lbl = ft.Text("Sisa 101 poin lagi", size=12, weight=ft.FontWeight.BOLD, color="#FFFFFF")

    team_b_lbl = ft.Text("TIM BIRU", size=18, weight=ft.FontWeight.W_900, color="#FFFFFF")
    roster_b_lbl = ft.Text("Pemain B1 & Pemain B2", size=11, color="#BFDBFE")
    score_b_lbl = ft.Text("0", size=90, weight=ft.FontWeight.W_900, color="#FFFFFF")
    sisa_b_lbl = ft.Text("Sisa 101 poin lagi", size=12, weight=ft.FontWeight.BOLD, color="#FFFFFF")

    print("SCORE LABEL CREATED:", id(score_a_lbl), id(score_b_lbl))

    prog_a_fill = ft.Container(height=4, bgcolor="#FFFFFF", border_radius=2, expand=1, visible=False)
    prog_a_rest = ft.Container(height=4, bgcolor="transparent", expand=100)
    prog_a_track = ft.Container(
        height=4,
        border_radius=2,
        bgcolor="#450A0A",
        content=ft.Row(spacing=0, controls=[prog_a_fill, prog_a_rest]),
    )

    prog_b_fill = ft.Container(height=4, bgcolor="#FFFFFF", border_radius=2, expand=1, visible=False)
    prog_b_rest = ft.Container(height=4, bgcolor="transparent", expand=100)
    prog_b_track = ft.Container(
        height=4,
        border_radius=2,
        bgcolor="#0F172A",
        content=ft.Row(spacing=0, controls=[prog_b_fill, prog_b_rest]),
    )

    card_a = ft.Container(
        expand=True,
        padding=12,
        border_radius=16,
        gradient=ft.LinearGradient(
            begin=ft.alignment.top_left,
            end=ft.alignment.bottom_right,
            colors=["#B91C1C", "#7F1D1D", "#450A0A"],
        ),
        border=border_all(2.5, "#FFFFFF"),
        on_click=lambda _: select_team("A"),
        content=ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row(
                            spacing=6,
                            controls=[
                                ft.Container(
                                    content=set_badge_a_txt,
                                    bgcolor="#7F1D1D",
                                    border=border_all(1, "#F87171"),
                                    padding=pad(9, 3, 9, 3),
                                    border_radius=10,
                                ),
                                crit_badge_a,
                            ],
                        ),
                        aktif_badge_a,
                    ],
                ),
                ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=2,
                    tight=True,
                    controls=[
                        team_a_lbl,
                        roster_a_lbl,
                        score_a_lbl,
                        ft.Container(
                            content=sisa_a_lbl,
                            bgcolor="#5C1318",
                            border=border_all(1, "#991B1B"),
                            padding=pad(16, 5, 16, 5),
                            border_radius=12,
                        ),
                    ],
                ),
                prog_a_track,
            ],
        ),
    )

    card_b = ft.Container(
        expand=True,
        padding=12,
        border_radius=16,
        gradient=ft.LinearGradient(
            begin=ft.alignment.top_left,
            end=ft.alignment.bottom_right,
            colors=["#1D4ED8", "#1E3A8A", "#0F172A"],
        ),
        border=border_all(1.5, "#1E40AF"),
        on_click=lambda _: select_team("B"),
        content=ft.Column(
            expand=True,
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Row(
                            spacing=6,
                            controls=[
                                ft.Container(
                                    content=set_badge_b_txt,
                                    bgcolor="#1E3A8A",
                                    border=border_all(1, "#60A5FA"),
                                    padding=pad(9, 3, 9, 3),
                                    border_radius=10,
                                ),
                                crit_badge_b,
                            ],
                        ),
                        aktif_badge_b,
                    ],
                ),
                ft.Column(
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=2,
                    tight=True,
                    controls=[
                        team_b_lbl,
                        roster_b_lbl,
                        score_b_lbl,
                        ft.Container(
                            content=sisa_b_lbl,
                            bgcolor="#172A56",
                            border=border_all(1, "#1D4ED8"),
                            padding=pad(16, 5, 16, 5),
                            border_radius=12,
                        ),
                    ],
                ),
                prog_b_track,
            ],
        ),
    )

    center_set_txt = ft.Text("🏆 SET 0 - 0", size=12, weight=ft.FontWeight.W_900, color="#FDE047")
    center_set_pill = ft.Container(
        bgcolor="#111827",
        border=border_all(1.5, "#F59E0B"),
        border_radius=14,
        padding=pad(12, 5, 12, 5),
        content=center_set_txt,
    )

    cards_row = ft.Row(
        expand=True,
        spacing=8,
        vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[card_a, card_b],
    )
    cards_col = ft.Column(
        expand=True,
        spacing=8,
        visible=False,
        controls=[card_a, card_b],
    )

    arena_stack = ft.Stack(
        expand=True,
        controls=[
            cards_row,
            cards_col,
            ft.Container(
                alignment=ft.alignment.center,
                content=center_set_pill,
            ),
        ],
    )

    # =========================================================================
    # KAPSUL INPUT POIN (TERTUTUP RAPI -> KETUK ▲ UNTUK BUKA -> OTOMATIS TUTUP)
    # =========================================================================
    sel_a_pill, sel_a_txt = make_pill("✓ TIM MERAH", lambda _: select_team("A"), bgcolor="#EF4444", color="#FFFFFF", height=34, px=12)
    sel_b_pill, sel_b_txt = make_pill("TIM BIRU", lambda _: select_team("B"), bgcolor="#111827", color="#94A3B8", height=34, px=12)

    x1_pill, x1_txt = make_pill("1x", set_1x, bgcolor="#10B981", color="#052E16", height=34, width=40)
    x2_pill, x2_txt = make_pill("2x Ujung", toggle_2x, bgcolor="#111827", color="#CBD5E1", height=34, px=10)
    b50_pill, b50_txt = make_pill("+50 Balak", toggle_balak50, bgcolor="#111827", color="#CBD5E1", height=34, px=10)

    deck_hint_txt = ft.Text(
        "🎯 TIM MERAH • Ketuk ▲ untuk input poin",
        size=11.5,
        color="#94A3B8",
        weight=ft.FontWeight.BOLD,
        max_lines=1,
        overflow=ft.TextOverflow.ELLIPSIS,
    )
    deck_hint_box = ft.GestureDetector(on_tap=toggle_capsule, content=deck_hint_txt)

    new_match_pill, _ = make_pill("+ Laga Baru", open_new_match_dialog, bgcolor="#0F3D3E", color="#5EEAD4", border_color="#0D9488", height=34, px=10, tooltip="Mulai Pertandingan Baru")
    undo_pill, undo_txt = make_pill("↩ (0)", do_undo, bgcolor="#1E293B", color="#E2E8F0", border_color="#334155", height=34, px=11)
    capsule_toggle_pill, capsule_toggle_txt = make_pill(
        "▲",
        toggle_capsule,
        bgcolor="#0284C7",
        color="#FFFFFF",
        height=34,
        width=42,
        font_size=13,
        tooltip="Buka / Tutup Kapsul Input Poin",
    )

    bottom_row_1 = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.Row(
                spacing=6,
                tight=True,
                controls=[sel_a_pill, sel_b_pill, x1_pill, x2_pill, b50_pill, deck_hint_box],
            ),
            ft.Row(
                spacing=6,
                tight=True,
                controls=[new_match_pill, undo_pill, capsule_toggle_pill],
            ),
        ],
    )

    quick_pts_list = [5, 10, 15, 20, 25, 30]
    quick_pt_ctrls = []
    for p_val in quick_pts_list:
        qb, qt = make_pill(
            f"+{p_val}",
            lambda _, pv=p_val: apply_points(state["active_team"], pv, f"POIN +{pv}"),
            bgcolor="#EF4444",
            color="#FFFFFF",
            height=40,
            expand=True,
            font_size=14,
            radius=9,
        )
        quick_pt_ctrls.append((qb, qt))

    beradu_pill, _ = make_pill(
        "⚔ Beradu",
        open_beradu_dialog,
        bgcolor="#0284C7",
        color="#FFFFFF",
        height=40,
        px=13,
        font_size=12.5,
        radius=9,
    )
    apollo_pill, _ = make_pill(
        "🚀 Apollo",
        trigger_apollo,
        bgcolor="#A855F7",
        color="#FFFFFF",
        height=40,
        px=13,
        font_size=12.5,
        radius=9,
    )

    capsule_row_quick = ft.Row(
        spacing=6,
        controls=[
            *[qb for qb, _ in quick_pt_ctrls],
            beradu_pill,
            apollo_pill,
        ],
    )

    manual_1_13_ctrls = []
    for m_val in range(1, 14):
        mb, mt = make_pill(
            f"+{m_val}",
            lambda _, mv=m_val: apply_points(state["active_team"], mv, f"POIN +{mv}"),
            bgcolor="#1E293B",
            color="#E2E8F0",
            border_color="#334155",
            height=34,
            expand=True,
            font_size=12,
            radius=7,
            px=2,
        )
        manual_1_13_ctrls.append((mb, mt))

    capsule_row_units_top = ft.Row(
        spacing=4,
        controls=[mb for mb, _ in manual_1_13_ctrls],
    )
    capsule_row_units_bot = ft.Row(
        spacing=4,
        visible=False,
        controls=[],
    )
    capsule_row_units = ft.Column(
        spacing=4,
        tight=True,
        controls=[capsule_row_units_top, capsule_row_units_bot],
    )

    typed_pts_tf = ft.TextField(
        hint_text="Ketik poin...",
        width=115,
        height=34,
        dense=True,
        text_size=12.5,
        content_padding=pad(8, 4, 8, 4),
        bgcolor="#0F172A",
        border_color="#38BDF8",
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

    capsule_row_tools = ft.Row(
        spacing=6,
        controls=[
            typed_pts_tf,
            make_pill("+ Tambah", submit_typed_pts, bgcolor="#10B981", color="#06281E", width=86, height=34, font_size=11.5)[0],
            make_pill("🧮 Kalkulator", open_kalkulator_dialog, bgcolor="#0F3D3E", color="#5EEAD4", expand=True, height=34, font_size=11.5)[0],
            make_pill("★ 7 Balak", trigger_7balak, bgcolor="#78350F", color="#FDE047", expand=True, height=34, font_size=11.5)[0],
            make_pill("✎ Koreksi", open_koreksi_dialog, bgcolor="#0F766E", color="#FFFFFF", expand=True, height=34, font_size=11.5)[0],
            make_pill("🔄 Reset", reset_match, bgcolor="#7F1D1D", color="#FCA5A5", expand=True, height=34, font_size=11.5)[0],
        ],
    )

    capsule_drawer = ft.Container(
        visible=False,
        padding=pad(0, 4, 0, 0),
        content=ft.Column(
            spacing=6,
            tight=True,
            controls=[
                capsule_row_quick,
                capsule_row_units,
                capsule_row_tools,
            ],
        ),
    )

    bottom_deck = ft.Container(
        padding=pad(6, 5, 6, 5),
        border_radius=12,
        bgcolor="#090D16",
        border=border_all(1, "#1E293B"),
        content=ft.Column(spacing=4, tight=True, controls=[bottom_row_1, capsule_drawer]),
    )

    # =========================================================================
    # SINKRONISASI TAMPILAN UI (OFFICIAL VS CASUAL, HP/DESKTOP & MODE SIANG)
    # =========================================================================
    def refresh_ui():
        day = state["daylight"]
        casual = is_casual()
        b_num = state["balak_num"]
        domino_pip_l.value = str(b_num) if b_num > 1 else ("•" if b_num == 1 else "0")
        domino_pip_r.value = str(b_num) if b_num > 1 else ("•" if b_num == 1 else "0")

        pw = getattr(page, "width", None) or 1024
        is_mobile = pw < 680
        ordered_cards = [card_b, card_a] if state["swap_sides"] else [card_a, card_b]

        swap_pill.visible = not is_mobile
        deck_hint_box.visible = not is_mobile

        if is_mobile:
            cards_row.visible = False
            cards_col.visible = True
            cards_col.controls = ordered_cards
            score_a_lbl.size = 64
            score_b_lbl.size = 64
            capsule_row_units_top.controls = [mb for mb, _ in manual_1_13_ctrls[:7]]
            capsule_row_units_bot.controls = [mb for mb, _ in manual_1_13_ctrls[7:]]
            capsule_row_units_bot.visible = True
        else:
            cards_col.visible = False
            cards_row.visible = True
            cards_row.controls = ordered_cards
            score_a_lbl.size = 90
            score_b_lbl.size = 90
            capsule_row_units_top.controls = [mb for mb, _ in manual_1_13_ctrls]
            capsule_row_units_bot.visible = False

        page.bgcolor = "#FFFFFF" if day else "#060A12"
        top_bar.bgcolor = "#FFFFFF" if day else "#0B111E"
        top_bar.border = border_all(1.5, "#CBD5E1") if day else border_all(1, "#1E293B")
        top_round_lbl.color = "#0F172A" if day else "#E2E8F0"
        emblem_badge.bgcolor = "#FFFFFF" if day else "#0F172A"

        profile_switcher_box.bgcolor = "#F1F5F9" if day else "#0F172A"
        profile_switcher_box.border = border_all(1, "#CBD5E1") if day else border_all(1, "#334155")
        prof_official_pill.bgcolor = "#10B981" if not casual else "transparent"
        prof_official_txt.color = "#052E16" if not casual else ("#475569" if day else "#94A3B8")
        prof_casual_pill.bgcolor = "#F59E0B" if casual else "transparent"
        prof_casual_txt.color = "#451A03" if casual else ("#475569" if day else "#94A3B8")

        timer_group.visible = not casual
        ba_pill.visible = not casual
        casual_session_group.visible = casual
        casual_session_group.bgcolor = "#FFFBEB" if day else "#1C1917"
        casual_session_txt.color = "#B45309" if day else "#FDE047"
        casual_session_txt.value = f"☕ SESI: {state['casual_wins_a']} - {state['casual_wins_b']}"

        swap_pill.bgcolor = "#F1F5F9" if day else "#1E293B"
        swap_pill.border = border_all(1, "#CBD5E1") if day else border_all(1, "#334155")
        swap_pill_txt.color = "#0F172A" if day else "#E2E8F0"
        swap_pill_txt.value = "⇄ 🔵 Kiri | 🔴 Kanan" if state["swap_sides"] else "⇄ 🔴 Kiri | 🔵 Kanan"

        timer_group.bgcolor = "#F8FAFC" if day else "#0F172A"
        timer_group.border = border_all(1, "#CBD5E1") if day else border_all(1, "#1E293B")
        preset_pill.bgcolor = "#E2E8F0" if day else "#1E293B"
        preset_pill_txt.color = "#0F172A" if day else "#CBD5E1"

        for hdr_btn in (sanksi_pill, ba_pill, pasal_hdr_pill, setup_pill):
            hdr_btn.bgcolor = "#F1F5F9" if day else "#1E293B"
            hdr_btn.border = border_all(1, "#CBD5E1") if day else None
            hdr_btn.content.color = "#0F172A" if day else hdr_btn.content.color

        theme_pill.bgcolor = "#E2E8F0" if day else "#1E293B"
        theme_pill_txt.value = "🌙" if day else "☀"
        theme_pill_txt.color = "#0F172A" if day else "#FDE047"

        center_set_pill.bgcolor = "#FFFFFF" if day else "#111827"
        center_set_pill.border = border_all(1.5, "#D97706" if day else "#F59E0B")
        center_set_txt.color = "#B45309" if day else "#FDE047"

        bottom_deck.bgcolor = "#FFFFFF" if day else "#090D16"
        bottom_deck.border = border_all(1.5, "#CBD5E1") if day else border_all(1, "#1E293B")
        deck_hint_txt.color = "#334155" if day else "#94A3B8"

        undo_pill.bgcolor = "#F1F5F9" if day else "#1E293B"
        undo_pill.border = border_all(1, "#CBD5E1") if day else border_all(1, "#334155")
        undo_txt.color = "#0F172A" if day else "#E2E8F0"

        for mb, mt in manual_1_13_ctrls:
            mb.bgcolor = "#F1F5F9" if day else "#1E293B"
            mb.border = border_all(1, "#CBD5E1") if day else border_all(1, "#334155")
            mt.color = "#0F172A" if day else "#E2E8F0"

        typed_pts_tf.bgcolor = "#FFFFFF" if day else "#0F172A"
        typed_pts_tf.color = "#0F172A" if day else "#FFFFFF"

        if casual:
            if state["match_over"]:
                live_status_txt.value = f"✓ LAGA SANTAI SELESAI • SET {state['sets_a']}-{state['sets_b']}"
                live_status_txt.color = "#D97706" if day else "#FDE047"
            else:
                live_status_txt.value = f"☕ MODE SANTAI • TARGET 101 • SET {state['set_no']} R{state['round_no']}"
                live_status_txt.color = "#D97706" if day else "#FBBF24"
        else:
            if state["match_over"]:
                live_status_txt.value = f"✓ MATCH SELESAI • {state['table_no']} • {state['format']}"
                live_status_txt.color = "#D97706" if day else "#FDE047"
            else:
                live_status_txt.value = f"● LIVE — SET {state['set_no']} — RONDE {state['round_no']} ({state['table_no']} • {state['format']})"
                live_status_txt.color = "#059669" if day else "#10B981"

        top_round_lbl.value = f"BALAK {b_num}-{b_num}"
        autosave_lbl.value = f"✓ Tersimpan {state['last_saved']}" if state["last_saved"] else "✓ Siap"
        autosave_lbl.color = "#0284C7" if day else "#38BDF8"

        preset_pill_txt.value = f"{state['timer_preset']}s" if state["timer_preset"] < 60 else f"{state['timer_preset'] // 60}m"
        run_timer_txt.value = f"⏸ {state['timer_sec']}s" if state["timer_running"] else f"▶ {state['timer_sec']}s"
        run_timer_pill.bgcolor = "#F59E0B" if state["timer_running"] else "#22C55E"

        sound_pill_txt.value = "🔊" if state["sound_on"] else "🔇"
        sound_pill.bgcolor = "#10B981" if state["sound_on"] else ("#CBD5E1" if day else "#475569")

        set_badge_a_txt.value = f"SET {state['sets_a']}"
        set_badge_b_txt.value = f"SET {state['sets_b']}"
        center_set_txt.value = f"🏆 SET {state['sets_a']} - {state['sets_b']}"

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
        score_a_lbl.color = "#0F172A" if day else "#FFFFFF"
        score_b_lbl.color = "#0F172A" if day else "#FFFFFF"

        print(
            "UI SCORE DEBUG:",
            "state_a=", state["score_a"],
            "state_b=", state["score_b"],
            "label_a=", score_a_lbl.value,
            "label_b=", score_b_lbl.value,
            "label_a_id=", id(score_a_lbl),
            "label_b_id=", id(score_b_lbl),
        )

        rem_a = max(0, 101 - state["score_a"])
        rem_b = max(0, 101 - state["score_b"])
        sisa_a_lbl.value = "Mencapai 101 Poin!" if rem_a == 0 else f"Sisa {rem_a} poin lagi"
        sisa_b_lbl.value = "Mencapai 101 Poin!" if rem_b == 0 else f"Sisa {rem_b} poin lagi"
        sisa_a_lbl.color = "#0F172A" if day else "#FFFFFF"
        sisa_b_lbl.color = "#0F172A" if day else "#FFFFFF"

        pct_a = min(100, int((state["score_a"] / 101) * 100))
        prog_a_fill.visible = pct_a > 0
        prog_a_fill.expand = max(1, pct_a)
        prog_a_rest.expand = max(1, 100 - pct_a)

        pct_b = min(100, int((state["score_b"] / 101) * 100))
        prog_b_fill.visible = pct_b > 0
        prog_b_fill.expand = max(1, pct_b)
        prog_b_rest.expand = max(1, 100 - pct_b)

        is_a = state["active_team"] == "A"
        card_a.border = border_all(2.5, "#FFFFFF" if not day else "#FACC15") if is_a else border_all(1.5, "#7F1D1D")
        card_b.border = border_all(2.5, "#FFFFFF" if not day else "#FACC15") if not is_a else border_all(1.5, "#1E40AF")
        aktif_badge_a.visible = is_a
        aktif_badge_b.visible = not is_a

        inactive_pill_bg = "#F1F5F9" if day else "#111827"
        inactive_pill_fg = "#334155" if day else "#94A3B8"

        sel_a_txt.value = f"✓ {state['team_a']}" if is_a else state["team_a"]
        sel_a_pill.bgcolor = "#EF4444" if is_a else inactive_pill_bg
        sel_a_txt.color = "#FFFFFF" if is_a else inactive_pill_fg

        sel_b_txt.value = f"✓ {state['team_b']}" if not is_a else state["team_b"]
        sel_b_pill.bgcolor = "#2563EB" if not is_a else inactive_pill_bg
        sel_b_txt.color = "#FFFFFF" if not is_a else inactive_pill_fg

        q_bg = "#EF4444" if is_a else "#2563EB"
        for qb, qt in quick_pt_ctrls:
            qb.bgcolor = q_bg
            qt.color = "#FFFFFF"

        x1_pill.bgcolor = "#10B981" if not state["x2_mode"] else inactive_pill_bg
        x1_txt.color = "#052E16" if not state["x2_mode"] else inactive_pill_fg

        x2_pill.bgcolor = "#F59E0B" if state["x2_mode"] else inactive_pill_bg
        x2_txt.color = "#0F172A" if state["x2_mode"] else inactive_pill_fg

        b50_pill.bgcolor = "#059669" if state["balak50_mode"] else inactive_pill_bg
        b50_txt.color = "#FFFFFF" if state["balak50_mode"] else inactive_pill_fg

        is_open = state["capsule_open"]
        capsule_drawer.visible = is_open
        capsule_toggle_txt.value = "▼" if is_open else "▲"
        capsule_toggle_pill.bgcolor = "#F59E0B" if is_open else "#0284C7"

        active_name = state["team_a"] if is_a else state["team_b"]
        mode_parts = ["2x Ujung" if state["x2_mode"] else "1x"]
        if state["balak50_mode"]:
            mode_parts.append("+50 Balak")
        aksi_hint = "Pilih/ketik poin di bawah (otomatis tutup)" if is_open else "Ketuk ▲ untuk buka kapsul poin"
        deck_hint_txt.value = f"🎯 {active_name} • {' + '.join(mode_parts)} • {aksi_hint}"

        undo_txt.value = f"↩ ({len(state['history'])})"

        page.update()

    page.on_resize = lambda _: refresh_ui()

    page.add(
        ft.Column(
            expand=True,
            spacing=6,
            controls=[
                top_bar,
                arena_stack,
                bottom_deck,
            ],
        )
    )

    add_log("Papan Skor Resmi ORADO Domino 101 siap.")
    persist_state()
    refresh_ui()
    send_bridge("check_recovery", {})

    if hasattr(page, "run_task"):
        page.run_task(timer_worker)
    else:
        asyncio.create_task(timer_worker())


ft.app(main, assets_dir="assets")
