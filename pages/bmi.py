import streamlit as st

st.title("BMI 計算器")

height = st.number_input("身高 (cm)", min_value=0.0, step=0.1)
weight = st.number_input("體重 (kg)", min_value=0.0, step=0.1)

if st.button("計算"):
    if height > 0:
        bmi = weight / ((height / 100) ** 2)
        st.write(f"您的 BMI 值為: {bmi:.2f}")
    else:
        st.error("身高必須大於 0")

if st.button("返回主頁"):
    st.switch_page("main.py")
