# NEO Nexus Architecture

This document explains the structure of `neo_nexus/app.py` and details two core implementation aspects:
1) Session State management logic
2) UI partial refresh mechanism

## File Structure

- Imports: Streamlit, asyncio, aiohttp, numpy/pandas, Plotly, dotenv, local graph utilities (`neo_nexus/app.py:3–15`)
- Page config: `st.set_page_config(...)` sets title, icon, and layout (`neo_nexus/app.py:21`)
- Global styles: Neon cyberpunk CSS injected via `st.markdown` style block (`neo_nexus/app.py:23–95`)
- Data: `ASSET_DB` contains asset metadata and default wallets (`neo_nexus/app.py:103`)
- Data fetching: `async def get_prices()` returns demo prices (`neo_nexus/app.py:110–117`)
- Charts: `create_dynamic_chart(...)` builds a compact Plotly chart (`neo_nexus/app.py:119–140`)
- Header UI: `render_header(placeholder)` renders title and daily recovered value (`neo_nexus/app.py:145–160`)
- Audit panel: `async def render_audit_content(...)` displays asset analysis and advisory (`neo_nexus/app.py:164–288`)
- Asset card: `async def render_asset_card(...)` displays each asset card and interactions (`neo_nexus/app.py:290–329`)
- Main: `async def main()` bootstraps session state, header, cards, and footer (`neo_nexus/app.py:333–349`)
- Entrypoint: `if __name__ == "__main__": asyncio.run(main())` (`neo_nexus/app.py:350–351`)

## Session State Management Logic

The app uses `st.session_state` as a cross-interaction store to ensure deterministic UI behavior across reruns.

- Initialization (idempotent guards):
  - `active_asset`: currently expanded asset card (`neo_nexus/app.py:334`)
  - `run_audit`: whether on-chain audit is triggered for NEO (`neo_nexus/app.py:335`)
  - `total_recovered`: cumulative value recovered by optimization (`neo_nexus/app.py:336`)
  - `neo_result`: cached graph engine output for NEO wallet (`neo_nexus/app.py:337`)

- Trigger and cache flow:
  - When the user activates the NEO audit, the app computes `target_wallet`, sets `run_audit = True`, resets `neo_result = None`, and forces a rerun (`neo_nexus/app.py:321–326`).
  - On the next render, the audit coroutine fetches graph output if `neo_result` is `None`, then caches it in `session_state` (`neo_nexus/app.py:177–184, 181–182`).
  - Subsequent renders read `neo_result` to avoid repeated calls and stabilize UI (`neo_nexus/app.py:242–247`).

- Dynamic per-asset flags:
  - For advisory actions, a symbol-scoped flag `fix_state_key = f"fix_{asset['symbol']}"` is used to mark risk fixed or yield activated (`neo_nexus/app.py:207–214, 226–233, 281`).
  - When optimization is executed, the app increments `total_recovered` and sets the per-asset flag to `True` (`neo_nexus/app.py:265, 281`).
  - The header is explicitly refreshed to reflect the new `total_recovered` (`neo_nexus/app.py:284`).

- Active card tracking:
  - Clicking a card toggles `active_asset` to control expansion state (`neo_nexus/app.py:296–324`).

Design principles:
- All state keys are guarded by existence checks to avoid `KeyError` on first load.
- Expensive calls are memoized in `session_state` to stabilize visuals and avoid repeat fetches.
- Fine-grained flags allow independent control of per-asset UI without polluting global state.

## UI Partial Refresh Mechanism

Streamlit’s rerun model is leveraged with scoped placeholders and explicit rerun semantics.

- Placeholders:
  - `header_placeholder = st.empty()` creates a top-level container reserved for the header (`neo_nexus/app.py:341, 347`).
  - `render_header(header_placeholder)` re-renders only the header within its container, leaving other parts intact (`neo_nexus/app.py:145–160, 348`).
  - `metrics_placeholder = st.empty()` is used to isolate metrics within the audit panel (`neo_nexus/app.py:215, 219–226`).
  - Usage of `with placeholder.container():` confines updates to a specific region (`neo_nexus/app.py:147–160, 220`).

- Scoped refresh:
  - After state changes (e.g., yield optimization), the code calls `render_header(header_placeholder)` to refresh the top KPIs without redrawing the whole page (`neo_nexus/app.py:284`).
  - Metrics are repainted inside `metrics_placeholder.container()` to reflect updated loss or income while preserving surrounding layout (`neo_nexus/app.py:219–233`).

- Progress UI:
  - `with st.spinner(...):` shows a transient loader only while the graph invocation runs (`neo_nexus/app.py:178–183`).
  - `with st.status(..., expanded=True):` presents step-by-step execution logs during optimization, scoped to that block (`neo_nexus/app.py:268–278`).

- Controlled rerun:
  - `st.rerun()` forces an immediate rerender after button interactions that modify `session_state` (`neo_nexus/app.py:324, 326`).
  - Because placeholders are stable across reruns (when referenced by variables), targeted regions can be redrawn without reassembling all UI.

- Styling consistency:
  - Neon cyberpunk styles are injected once at the top via `st.markdown(..., unsafe_allow_html=True)` and reused via class names (e.g., `cyber-card`, `symbol-text`, `sub-text`) (`neo_nexus/app.py:24–95, 299–309`).
  - This avoids recomputing styles and maintains consistent rendering during partial updates.

## Execution Flow Overview

1. Configure page and inject styles.
2. Initialize session state keys.
3. Build header placeholder and render header.
4. Fetch prices and render asset cards:
   - Each card controls its own interactions, updates session state, and can trigger audit/optimization.
   - Partial UI sections refresh via scoped placeholders and rerun semantics.
5. Render audit panel when applicable, using cached results in session state.
6. Footer branding.

## Key References

- Session keys: `neo_nexus/app.py:334–337`
- Audit trigger and cache: `neo_nexus/app.py:177–184, 181–182`
- Per-asset state flags: `neo_nexus/app.py:207–214, 226–233, 281`
- Header placeholder and refresh: `neo_nexus/app.py:147–160, 341, 347–348, 284`
- Metrics placeholder: `neo_nexus/app.py:215, 219–226`
- Rerun control: `neo_nexus/app.py:324, 326`
- Status and spinner blocks: `neo_nexus/app.py:178–183, 268–278`
- Asset card expansion: `neo_nexus/app.py:296–324`

---
*Documentation generated by Trae AI based on source code analysis.*