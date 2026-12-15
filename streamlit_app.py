"""Streamlit app: play the slingshot game in a browser.

Run locally:   streamlit run streamlit_app.py
Deploy:        share.streamlit.io -> repo ramius-deepseek/slingshot-game,
               main file streamlit_app.py (requirements.txt is picked up).
"""
from __future__ import annotations

import time

import streamlit as st

from game import Game
from levels import LEVELS, SLING_X, SLING_Y
from webui import aim_from_angle_power, draw_scene

SIM_DT = 1 / 60          # physics step
FRAME_SUBSTEPS = 3       # physics steps per rendered frame (3x speed)
MAX_FRAMES = 400         # hard cap for one shot animation

st.set_page_config(page_title="슬링샷 버드", page_icon="🐦", layout="wide")


def get_game() -> Game:
    if "game" not in st.session_state:
        st.session_state.game = Game()
    return st.session_state.game


def render_status(game: Game) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("레벨", f"{game.level_index + 1}. {LEVELS[game.level_index]['name']}")
    c2.metric("점수", f"{game.score:,}")
    c3.metric("남은 새", "🐦" * game.birds_left or "없음")
    c4.metric("남은 돼지", "🐷" * game.world.pigs_left() or "없음")


def run_shot_animation(game: Game, frame_slot) -> None:
    """Advance physics until the turn ends, streaming frames to the UI."""
    for _ in range(MAX_FRAMES):
        for _ in range(FRAME_SUBSTEPS):
            game.update(SIM_DT)
        frame_slot.image(draw_scene(game, show_trajectory=False), width="stretch")
        if game.state != "flying":
            break
        time.sleep(0.03)


def main() -> None:
    st.title("🐦 슬링샷 버드")
    st.caption("앵그리버드 스타일 물리 게임 — 각도와 파워를 조절하고 발사하세요!")
    game = get_game()

    with st.sidebar:
        st.header("레벨")
        level_idx = st.selectbox(
            "레벨 선택", range(len(LEVELS)),
            index=game.level_index,
            format_func=lambda i: f"{i + 1}. {LEVELS[i]['name']}",
        )
        if level_idx != game.level_index:
            game.reset(level_idx)
            st.rerun()
        if st.button("🔄 레벨 재시작", width="stretch"):
            game.reset()
            st.rerun()
        st.divider()
        st.markdown(
            "**게임 규칙**\n"
            "- 새 3마리 안에 돼지를 모두 처치하면 클리어\n"
            "- 유리 < 나무 < 돌 순서로 단단함\n"
            "- 남은 새 1마리당 보너스 10,000점"
        )

    render_status(game)

    if game.state in ("ready", "aiming"):
        c1, c2 = st.columns(2)
        angle = c1.slider("발사 각도 (°)", 5, 80, 35, key="angle")
        power = c2.slider("파워 (%)", 10, 100, 75, key="power")

        # live aim preview: grab at the sling, then drag to pouch position
        game.state = "ready"
        game.begin_aim(SLING_X, SLING_Y)
        game.drag_to(*aim_from_angle_power(angle, power / 100))
        st.image(draw_scene(game), width="stretch")

        if st.button("🚀 발사!", type="primary", width="stretch"):
            if game.release():
                frame_slot = st.empty()
                run_shot_animation(game, frame_slot)
                st.rerun()
    else:
        st.image(draw_scene(game, show_trajectory=False), width="stretch")

    if game.state == "won":
        stars = game.stars()
        st.success(f"🎉 레벨 클리어! {'⭐' * stars}  점수: {game.score:,}")
        if game.has_next_level():
            if st.button("➡️ 다음 레벨", type="primary"):
                game.next_level()
                st.rerun()
        else:
            st.balloons()
            st.info("모든 레벨을 클리어했습니다! 축하합니다 🏆")
    elif game.state == "lost":
        st.error(f"💥 실패! 돼지가 남았습니다. 점수: {game.score:,}")
        if st.button("🔄 다시 도전", type="primary"):
            game.reset()
            st.rerun()


main()