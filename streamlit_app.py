"""Streamlit app: play the slingshot game in a browser with mouse aiming.

Drag the bird on the canvas to aim, release to fire — same as the pygame
desktop version. The canvas is a custom component (frontend/index.html);
physics runs on the Python side and animation frames are sent to the JS.

Run locally:   streamlit run streamlit_app.py
"""
from __future__ import annotations

import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from game import Game
from levels import LEVELS, SLING_X, SLING_Y
from scene import bodies_payload, scene_payload

SIM_DT = 1 / 60
FRAME_SUBSTEPS = 3
MAX_FRAMES = 400

_frontend = components.declare_component(
    "slingshot_canvas", path=str(Path(__file__).parent / "frontend")
)

st.set_page_config(page_title="슬링샷 버드", page_icon="🐦",
                   layout="wide", initial_sidebar_state="collapsed")


def get_game() -> Game:
    if "game" not in st.session_state:
        st.session_state.game = Game()
        st.session_state.last_nonce = None
        st.session_state.pending_frames = []
    return st.session_state.game


def simulate_shot(game: Game) -> list[dict]:
    """Run the turn headlessly, collecting animation frames for the JS side."""
    frames = []
    for _ in range(MAX_FRAMES):
        for _ in range(FRAME_SUBSTEPS):
            game.update(SIM_DT)
        frames.append(bodies_payload(game.world))
        if game.state != "flying":
            break
    return frames


def render_status(game: Game) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("레벨", f"{game.level_index + 1}. {LEVELS[game.level_index]['name']}")
    c2.metric("점수", f"{game.score:,}")
    c3.metric("남은 새", "🐦" * game.birds_left or "없음")
    c4.metric("남은 돼지", "🐷" * game.world.pigs_left() or "없음")


def main() -> None:
    # keep finger drags on the game canvas from scrolling the host page
    st.markdown(
        """<style>
        iframe[title*="slingshot_canvas"] { touch-action: none; }
        @media (max-width: 640px) {
          div[data-testid="stMetricValue"] { font-size: 1.1rem; }
          div[data-testid="stMetricLabel"] { font-size: 0.75rem; }
          .block-container { padding-left: 0.6rem; padding-right: 0.6rem; }
        }
        </style>""",
        unsafe_allow_html=True,
    )
    st.title("🐦 슬링샷 버드")
    st.caption("새를 손가락(마우스)으로 드래그해서 조준하고, 놓으면 발사됩니다!")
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
            st.session_state.pending_frames = []
            st.rerun()
        if st.button("🔄 레벨 재시작", width="stretch"):
            game.reset()
            st.session_state.pending_frames = []
            st.rerun()
        st.divider()
        st.markdown(
            "**조작법**\n"
            "- 새총의 새를 손가락(마우스)으로 누른 채 뒤로 드래그\n"
            "- 흰 점으로 궤적 미리보기\n"
            "- 손을 떼면 발사!\n\n"
            "**게임 규칙**\n"
            "- 새 3마리 안에 돼지를 모두 처치하면 클리어\n"
            "- 유리 < 나무 < 돌 순서로 단단함\n"
            "- 남은 새 1마리당 보너스 10,000점"
        )

    render_status(game)

    payload = scene_payload(game, frames=st.session_state.pending_frames)
    st.session_state.pending_frames = []
    result = _frontend(scene=json.dumps(payload, ensure_ascii=False),
                       key=f"canvas_{game.level_index}", default=None)

    # new drag-release from the canvas -> run the shot on the Python side
    if (result and isinstance(result, dict)
            and result.get("nonce") != st.session_state.last_nonce
            and game.state in ("ready", "aiming")):
        st.session_state.last_nonce = result["nonce"]
        game.state = "ready"
        game.begin_aim(SLING_X, SLING_Y)
        game.drag_to(result["aim_x"], result["aim_y"])
        if game.release():
            st.session_state.pending_frames = simulate_shot(game)
            st.rerun()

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