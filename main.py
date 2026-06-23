import streamlit as st

# 設定網頁標題與圖示
st.set_page_config(
    page_title="Streamlit 專案模板",
    page_icon="🚀",
    layout="centered"
)

# 網頁標題
st.title("歡迎使用 Streamlit！ 🚀")

# 簡單的介紹
st.write("這是一個新建立的 `main.py` 檔案。你可以開始在此編輯並建立你的網頁應用程式。")

# 互動元件範例
name = st.text_input("請輸入你的名字：", placeholder="例如：Jeff")

if name:
    st.success(f"哈囉 {name}！祝你今天寫程式順利！ ✨")

# 按鈕切換到 bmi.py
if st.button("打開 BMI 計算器"):
    st.switch_page("pages/bmi.py")


# 側邊欄
with st.sidebar:
    st.header("關於此專案")
    st.write("工作資料夾：`stcourse2`")
    st.info("這是一個由 AI 協助建立的初始 Streamlit 樣板。")
