# ============================================================================
#  STEP 3. 관광지에 위도·경도 붙이기 → 가장 가까운 기상 관측소 고르기
# ============================================================================
#  읽는 파일 : 3_결과/2_관광지_사진비율.csv
#              1_원본/관광공사_관광지정보_좌표.csv   (관광지 이름과 좌표)
#              1_원본/관광지좌표_수정.csv            (사람이 직접 고친 좌표)
#              1_원본/기상청_관측지점정보.csv        (관측소 위치)
#              1_원본/기상청_일별날씨_2021-2025.csv  (어느 관측소에 기록이 있는지 보려고)
#  만드는 파일: 3_결과/3_관광지_위치_관측소.csv
#              (2_관광지_사진비율 + lat, lon, xy_source, station_id, station_name, station_km)
#
#  [실행] 2_코드 폴더에서:  python 3_위치_관측소.py
# ============================================================================

import math                 # 수학 계산 (거리 계산에 씀)
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(__file__).parent.parent / "1_원본"
AFTER = Path(__file__).parent.parent / "3_결과"

spots = pd.read_csv(AFTER / "2_관광지_사진비율.csv")


# ============================================================================
# ① 관광공사 관광지 정보(좌표 있음) 읽기
# ============================================================================
# keep_default_na=False : 분류코드 'NA'(자연)가 빈칸으로 바뀌지 않게
places = pd.read_csv(DATA / "관광공사_관광지정보_좌표.csv", dtype=str, keep_default_na=False)
places["lat"] = pd.to_numeric(places["mapy"], errors="coerce")   # 위도 (글자 → 숫자)
places["lon"] = pd.to_numeric(places["mapx"], errors="coerce")   # 경도

# 지역 코드 → 지역 이름  (12 = 전남광주통합특별시라서 광주·전남을 한 묶음으로)
CODE = {"11": "서울", "26": "부산", "27": "대구", "28": "인천", "30": "대전", "31": "울산",
        "36110": "세종", "41": "경기", "51": "강원", "43": "충북", "44": "충남", "52": "전북",
        "12": "전남광주", "47": "경북", "48": "경남", "50": "제주"}
places["area"] = places["lDongRegnCd"].map(CODE)

# 이름 비교는 띄어쓰기를 없앤 이름(key)으로
places["key"] = places["title"].str.replace(" ", "")

# 반복문에서 쓰기 편하게 리스트로 꺼내 두기
place_area = list(places["area"])
place_key = list(places["key"])
place_lat = list(places["lat"])
place_lon = list(places["lon"])


# ============================================================================
# ② 관광지마다 좌표 찾기
# ============================================================================
def find_coord(spot_key, spot_area):
    """관광지 이름(key)과 지역으로 좌표를 찾아서 [위도, 경도, 찾은 방법] 을 돌려줌

    1순위: 같은 지역 + 이름이 똑같음
    2순위: 같은 지역 + 한쪽 이름이 다른 쪽에 들어 있음 → 그중 가장 짧은(=가장 비슷한) 이름
    """
    # 1순위
    for j in range(len(place_key)):
        if place_area[j] == spot_area and place_key[j] == spot_key:
            return [place_lat[j], place_lon[j], "이름 같음"]

    # 2순위
    best_j = -1                 # 아직 못 찾음
    best_len = 9999             # 지금까지 가장 짧은 이름의 길이
    for j in range(len(place_key)):
        k = place_key[j]
        if place_area[j] != spot_area:          # 다른 지역이면 건너뛰기
            continue
        if len(k) < 2:                          # 한 글자짜리 이름은 건너뛰기
            continue
        if spot_key in k or k in spot_key:      # 한쪽이 다른 쪽에 들어 있으면
            if len(k) < best_len:               # 지금까지보다 짧으면 바꾸기
                best_j = j
                best_len = len(k)
    if best_j >= 0:
        return [place_lat[best_j], place_lon[best_j], "이름 포함"]

    return [np.nan, np.nan, "못 찾음"]          # 끝까지 못 찾음


lat_list = []
lon_list = []
source_list = []
for i in spots.index:                                    # 관광지 한 곳씩
    spot_key = spots.loc[i, "spot"].replace(" ", "")
    spot_area = spots.loc[i, "region"]
    if spot_area == "광주" or spot_area == "전남":       # 광주·전남은 한 묶음
        spot_area = "전남광주"

    result = find_coord(spot_key, spot_area)
    lat_list.append(result[0])
    lon_list.append(result[1])
    source_list.append(result[2])

spots["lat"] = lat_list
spots["lon"] = lon_list
spots["xy_source"] = source_list


# ============================================================================
# ②-1 사람이 고친 표로 덮어쓰기 (1_원본/관광지좌표_수정.csv)
# ============================================================================
#   gw_title 칸에 글자가 있으면 → 관광정보에서 그 이름의 좌표를
#   gw_title 칸이 비어 있으면  → lat·lon 칸에 적힌 값을 그대로
fix = pd.read_csv(DATA / "관광지좌표_수정.csv")
for i in fix.index:
    spot = fix.loc[i, "spot"]
    gw_title = fix.loc[i, "gw_title"]
    target = spots["spot"] == spot                      # 고칠 관광지 줄 (True/False)

    if isinstance(gw_title, str):                       # 글자가 들어 있으면
        found = places[places["title"] == gw_title]
        spots.loc[target, "lat"] = found["lat"].iloc[0]
        spots.loc[target, "lon"] = found["lon"].iloc[0]
        spots.loc[target, "xy_source"] = "손검토(관광정보)"
    else:                                               # 비어 있으면
        spots.loc[target, "lat"] = fix.loc[i, "lat"]
        spots.loc[target, "lon"] = fix.loc[i, "lon"]
        spots.loc[target, "xy_source"] = "손검토(직접 입력)"

# 그래도 좌표가 없으면 시·도청 위치로 임시로 채우기
CENTER = {"서울": [37.566, 126.978], "부산": [35.180, 129.075], "대구": [35.871, 128.601],
          "인천": [37.456, 126.705], "광주": [35.160, 126.851], "대전": [36.350, 127.385],
          "울산": [35.539, 129.311], "세종": [36.480, 127.289], "경기": [37.275, 127.009],
          "강원": [37.885, 127.730], "충북": [36.635, 127.491], "충남": [36.659, 126.673],
          "전북": [35.820, 127.109], "전남": [34.816, 126.463], "경북": [36.576, 128.506],
          "경남": [35.238, 128.692], "제주": [33.489, 126.498]}
for i in spots.index:
    if pd.isna(spots.loc[i, "lat"]):                    # 위도가 비어 있으면
        region = spots.loc[i, "region"]
        spots.loc[i, "lat"] = CENTER[region][0]
        spots.loc[i, "lon"] = CENTER[region][1]
        spots.loc[i, "xy_source"] = "시도청(임시)"


# ============================================================================
# ③ 가장 가까운 기상 관측소
# ============================================================================
st = pd.read_csv(DATA / "기상청_관측지점정보.csv", encoding="cp949")   # 기상청 파일은 cp949 인코딩
st = st[st["종료일"].isna()]                     # '종료일'이 비어 있다 = 지금도 운영 중

# 날씨 파일에 실제로 기록이 있는 관측소만 남기기
weather_ids = pd.read_csv(DATA / "기상청_일별날씨_2021-2025.csv", encoding="cp949",
                          usecols=["지점"])["지점"].unique()
st = st[st["지점"].isin(weather_ids)]
st = st.drop_duplicates("지점")                  # 같은 관측소가 두 번 나오면 하나만
st = st[["지점", "지점명", "위도", "경도"]]

station_id_list = list(st["지점"])
station_name_list = list(st["지점명"])
station_lat_list = list(st["위도"])
station_lon_list = list(st["경도"])


def distance_km(lat1, lon1, lat2, lon2):
    """두 위치(위도·경도) 사이 거리(km) — 지구를 공 모양으로 보고 계산 (하버사인 공식)"""
    lat1 = math.radians(lat1)       # 각도(도) → 라디안으로 바꾸기
    lon1 = math.radians(lon1)
    lat2 = math.radians(lat2)
    lon2 = math.radians(lon2)
    a = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))     # 6371 = 지구 반지름(km)


near_id = []
near_name = []
near_km = []
for i in spots.index:                                   # 관광지 한 곳씩
    best_k = 0
    best_d = 999999
    for k in range(len(station_id_list)):               # 관측소 하나씩 거리 재 보기
        d = distance_km(spots.loc[i, "lat"], spots.loc[i, "lon"],
                        station_lat_list[k], station_lon_list[k])
        if d < best_d:                                  # 더 가까우면 바꾸기
            best_d = d
            best_k = k
    near_id.append(station_id_list[best_k])
    near_name.append(station_name_list[best_k])
    near_km.append(round(best_d, 1))

spots["station_id"] = near_id
spots["station_name"] = near_name
spots["station_km"] = near_km


# ============================================================================
# 저장 + 확인
# ============================================================================
spots.to_csv(AFTER / "3_관광지_위치_관측소.csv", index=False, encoding="utf-8-sig")

print("좌표 찾은 방법:", spots["xy_source"].value_counts().to_dict())
print("쓸 수 있는 관측소:", len(st), "곳 / 관광지가 연결된 관측소:", spots["station_id"].nunique(), "곳")
print("관측소까지 거리 중간값:", spots["station_km"].median(), "km")
