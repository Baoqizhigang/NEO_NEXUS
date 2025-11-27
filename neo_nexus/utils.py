def show_project_info():
    with st.sidebar:
        st.markdown(
            """
            <div class="cyber-card" style="padding:16px; margin-bottom:12px;">
                <div class="symbol-text">ABOUT</div>
                <div class="sub-text">Version <span style="color:#00f3ff">v1.0</span></div>
                <div class="sub-text">Developer <span style="color:#ff00cc">Qiao Liu</span></div>
                <div class="sub-text">
                    <a href="https://github.com/qiao-liu/NEO_NEXUS" target="_blank"
                       style="color:#00f3ff; text-decoration:none;">GitHub ↗</a>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )