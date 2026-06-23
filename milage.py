import streamlit as st
import pandas as pd
import pydeck as pdk
import math

# 設定網頁標題與配置
st.set_page_config(
    page_title="機場航程地圖",
    page_icon="✈️",
    layout="wide"
)

# ----------------- 輔助函式：計算兩點經緯度距離 (Haversine Formula) -----------------
def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371.0  # 地球半徑 (公里)
    
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = math.sin(delta_phi / 2.0) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * \
        math.sin(delta_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    
    return R * c

# ----------------- 讀取資料 -----------------
try:
    df = pd.read_csv("airports.csv", encoding="utf-8-sig")
    df_map = df.rename(columns={"緯度": "latitude", "經度": "longitude"})
except Exception as e:
    st.error(f"無法讀取 airports.csv: {e}")
    st.stop()

# 取得 TPE 桃園機場的經緯度作為基準點
try:
    tpe_info = df_map[df_map["機場代號"] == "TPE"].iloc[0]
    tpe_lat = tpe_info["latitude"]
    tpe_lon = tpe_info["longitude"]
except IndexError:
    st.error("資料中未包含基準點 TPE 機場！")
    st.stop()

# ----------------- Session State 初始化 -----------------
if "selected_airport" not in st.session_state:
    # 預設選取東京成田 (NRT)
    st.session_state.selected_airport = "NRT"

# ----------------- 側邊欄控制與資訊面板 -----------------
with st.sidebar:
    st.title("✈️ 機場航程資訊")
    
    # 側邊欄選單事件處理：同步下拉選單
    def on_selectbox_change():
        st.session_state.selected_airport = st.session_state.temp_selected_airport

    # 下拉選單選取機場
    selected_code = st.selectbox(
        "請選擇機場 (或直接在地圖上點選)：",
        options=df_map["機場代號"].tolist(),
        index=df_map["機場代號"].tolist().index(st.session_state.selected_airport),
        key="temp_selected_airport",
        on_change=on_selectbox_change
    )
    
    # 取得當前選取的機場資料
    selected_info = df_map[df_map["機場代號"] == st.session_state.selected_airport].iloc[0]
    
    st.write("---")
    st.subheader("📍 選取機場資訊")
    st.metric("機場代號", selected_info["機場代號"])
    st.write(f"**地名**: {selected_info['地名']}")
    st.write(f"**緯度**: {selected_info['latitude']:.4f}")
    st.write(f"**經度**: {selected_info['longitude']:.4f}")
    
    # 計算與 TPE 的距離
    if st.session_state.selected_airport == "TPE":
        st.info("基準點：台北桃園國際機場 (TPE)")
    else:
        distance = calculate_distance(tpe_lat, tpe_lon, selected_info["latitude"], selected_info["longitude"])
        st.metric(
            label="與台北 TPE 的距離",
            value=f"{distance:,.2f} 公里",
            delta=None
        )

# ----------------- 主要地圖區域 -----------------
st.title("🗺️ 機場航程地圖標示")
st.write("點擊地圖上的紅點或使用側邊欄選單，即可計算該機場與台北桃園機場 (TPE) 的距離，並繪製飛行弧線。")

# 動態設定機場標點的顏色與半徑 (基準點 TPE 為金色，選取機場為綠色，其餘為紅色)
def get_color_and_size(row):
    if row["機場代號"] == "TPE":
        return [255, 215, 0, 240], 120000  # 金色 (Gold)
    elif row["機場代號"] == st.session_state.selected_airport:
        return [57, 255, 20, 240], 100000   # 螢光綠 (Neon Green)
    else:
        return [240, 60, 60, 160], 60000    # 紅色

df_map["color"], df_map["radius"] = zip(*df_map.apply(get_color_and_size, axis=1))

# 機場點圖層 (ScatterplotLayer)
airport_layer = pdk.Layer(
    "ScatterplotLayer",
    data=df_map,
    id="airport-layer",
    get_position="[longitude, latitude]",
    get_color="color",
    get_radius="radius",
    pickable=True,
    auto_highlight=True,
)

# 飛行航線圖層 (ArcLayer)
layers = [airport_layer]
if st.session_state.selected_airport != "TPE":
    arc_data = pd.DataFrame([{
        "from_lat": tpe_lat,
        "from_lon": tpe_lon,
        "to_lat": selected_info["latitude"],
        "to_lon": selected_info["longitude"]
    }])
    
    arc_layer = pdk.Layer(
        "ArcLayer",
        data=arc_data,
        id="arc-layer",
        get_source_position="[from_lon, from_lat]",
        get_target_position="[to_lon, to_lat]",
        get_source_color="[255, 215, 0, 200]",  # 金色起點
        get_target_color="[57, 255, 20, 200]",  # 綠色終點
        get_width=4,
        get_height=0.3,  # 降低弧線高度/弧度
    )
    layers.append(arc_layer)

# 設定地圖視角 (根據選取機場與 TPE 的距離，動態計算中心點與縮放比例)
if st.session_state.selected_airport == "TPE":
    map_center_lat = tpe_lat
    map_center_lon = tpe_lon
    zoom = 4.0
else:
    dest_lat = selected_info["latitude"]
    dest_lon = selected_info["longitude"]
    
    # 計算中點
    map_center_lat = (tpe_lat + dest_lat) / 2
    map_center_lon = (tpe_lon + dest_lon) / 2
    
    # 計算最大經緯度差以決定縮放程度
    lat_diff = abs(tpe_lat - dest_lat)
    lon_diff = abs(tpe_lon - dest_lon)
    max_diff = max(lat_diff, lon_diff)
    
    if max_diff < 3:
        zoom = 5.5
    elif max_diff < 6:
        zoom = 4.5
    elif max_diff < 12:
        zoom = 3.8
    elif max_diff < 20:
        zoom = 3.0
    else:
        zoom = 2.2

view_state = pdk.ViewState(
    latitude=map_center_lat,
    longitude=map_center_lon,
    zoom=zoom,
    pitch=30,
)

# 繪製 Pydeck 地圖並捕捉點擊事件
deck = pdk.Deck(
    layers=layers,
    initial_view_state=view_state,
    tooltip={"text": "機場：{地名}\n代號：{機場代號}"}
)

event = st.pydeck_chart(deck, on_select="rerun", selection_mode="single-object")

# ----------------- 地圖點擊事件同步 -----------------
if event and event.selection:
    selected_objs = event.selection.objects.get("airport-layer")
    if selected_objs:
        clicked_code = selected_objs[0]["機場代號"]
        # 如果點選了不同的機場，更新選取狀態並重新載入
        if st.session_state.selected_airport != clicked_code:
            st.session_state.selected_airport = clicked_code
            st.rerun()

# ----------------- 底部資料表 -----------------
st.subheader("📋 機場資料總覽")
st.dataframe(df, width="stretch")
