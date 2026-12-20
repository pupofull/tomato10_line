import os
import random
import pandas as pd
import streamlit as st
from datetime import datetime

# ページ設定
st.set_page_config(page_title="トマト評価（線尺度）", layout="centered")

# 線尺度を再現するためのCSS（数値・目盛り・現在値を隠し、両端に縦線と丸いツマミを表示）
st.markdown("""
<style>
/* スライダーの現在値（上に出る数字）を非表示 */
div[data-testid="stSliderThumbValue"] {
    display: none !important;
}
/* スライダーの最小値・最大値（下の数字）を非表示 */
div[data-testid="stSliderTickBar"] {
    display: none !important;
}
/* スライダーの横棒のスタイル（両端に縦線をつける） */
div[data-baseweb="slider"] > div > div:nth-child(2) {
    height: 4px !important;
    background-color: #333333 !important;
    border-left: 3px solid #333333 !important;
    border-right: 3px solid #333333 !important;
    border-radius: 0px !important;
}
/* ツマミ（○の部分）のスタイル */
div[role="slider"] {
    background-color: #FFFFFF !important;
    border: 3px solid #333333 !important;
    width: 22px !important;
    height: 22px !important;
    box-shadow: none !important;
}
</style>
""", unsafe_allow_html=True)

IMAGE_DIR = "images"
VALID_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")

# 画像リストの取得
def load_images():
    if not os.path.exists(IMAGE_DIR):
        return []
    files = [f for f in os.listdir(IMAGE_DIR) if f.lower().endswith(VALID_EXTS)]
    return files

# セッション状態の初期化（リロードしても順番や記録が消えないようにする）
if "initialized" not in st.session_state:
    images = load_images()
    random.shuffle(images)  # ランダムな順番にする
    st.session_state.images = images
    st.session_state.current_index = 0
    st.session_state.results = []
    st.session_state.participant_id = ""
    st.session_state.started = False
    st.session_state.initialized = True

st.title("トマトの評価（線尺度）")

# 画像フォルダのチェック
if not st.session_state.images:
    st.error(f"'{IMAGE_DIR}' フォルダに画像が見つかりません。画像を入れてから再読み込みしてください。")
    st.stop()

# ---------------------------------------------------------
# 1. 開始画面（被験者IDの入力）
# ---------------------------------------------------------
if not st.session_state.started:
    st.write("表示されるトマトの画像について、直感的に線上の位置を選んで評価してください。")
    st.write(f"全 {len(st.session_state.images)} 枚あります。")
    
    pid = st.text_input("被験者ID（または名前）を入力してください", value=st.session_state.participant_id)
    if st.button("評価を開始する", type="primary"):
        st.session_state.participant_id = pid if pid.strip() else "unknown"
        st.session_state.started = True
        st.rerun()

# ---------------------------------------------------------
# 2. 評価画面（1枚ずつ表示）
# ---------------------------------------------------------
elif st.session_state.current_index < len(st.session_state.images):
    idx = st.session_state.current_index
    total = len(st.session_state.images)
    img_name = st.session_state.images[idx]
    img_path = os.path.join(IMAGE_DIR, img_name)

    # 進捗バー
    st.progress((idx) / total, text=f"進捗: {idx + 1} / {total} 枚目")

    # 画像を表示
    st.image(img_path, use_container_width=True)

    # 質問文（研究内容に合わせて変更してください）
    st.markdown("### このトマトはおいしそうですか？")
    st.write("直感的に感じた場所に **○** を動かしてください。")

    # 線尺度UI（左：いいえ / 中央：スライダー / 右：はい）
    col_left, col_slider, col_right = st.columns([1.2, 6, 1.2])
    with col_left:
        st.markdown("<div style='text-align:right; padding-top:10px; font-weight:bold; font-size:1.1em;'>いいえ</div>", unsafe_allow_html=True)
    with col_slider:
        # 内部では 0.00 〜 100.00 の連続値（0.01刻み）として取得
        # 画面上はCSSで数字を隠しています
        score = st.slider(
            label="線尺度",
            min_value=0.0,
            max_value=100.0,
            value=50.0,
            step=0.01,
            key=f"slider_{idx}",
            label_visibility="collapsed"
        )
    with col_right:
        st.markdown("<div style='text-align:left; padding-top:10px; font-weight:bold; font-size:1.1em;'>はい</div>", unsafe_allow_html=True)

    st.write("")  # 余白

    # 次へボタン
    if st.button("次へ進む", type="primary", use_container_width=True):
        # 結果を記録
        st.session_state.results.append({
            "participant_id": st.session_state.participant_id,
            "order": idx + 1,
            "image_name": img_name,
            "line_scale_score": round(score, 2),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        st.session_state.current_index += 1
        st.rerun()

# ---------------------------------------------------------
# 3. 終了画面（CSV保存）
# ---------------------------------------------------------
else:
    st.success("すべての画像の評価が終了しました！ご協力ありがとうございました。")

    df = pd.DataFrame(st.session_state.results)
    
    # 結果のプレビュー表示
    st.subheader("評価結果の確認")
    st.dataframe(df, use_container_width=True)

    # CSVデータに変換（Excelで文字化けしないように utf-8-sig を指定）
    csv_data = df.to_csv(index=False).encode("utf-8-sig")
    filename = f"tomato_line_{st.session_state.participant_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

    st.download_button(
        label="結果をCSVファイルで保存",
        data=csv_data,
        file_name=filename,
        mime="text/csv",
        type="primary",
        use_container_width=True
    )

    st.write("")
    if st.button("最初からやり直す（別の人で評価する）"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()