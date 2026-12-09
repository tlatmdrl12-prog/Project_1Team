import requests
import json
import time
import os

from getpass import getpass
from urllib.parse import unquote

# ==========================================
# 1. 기본 설정
# ==========================================

SERVICE_KEY = '4faba1ed37f62f9c1752dcf9d3de21a68b008872d852636dc83addabd93276d1'

TARGET = 4000
PAGE_SIZE = 100

SAVE_DIR = "travel_data"
os.makedirs(SAVE_DIR, exist_ok=True)

session = requests.Session()

# ==========================================
# 2. API 요청 공통 함수
# ==========================================

def request_api(url, params):

    params = params.copy()
    params["serviceKey"] = SERVICE_KEY

    for attempt in range(3):

        try:
            response = session.get(
                url,
                params=params,
                timeout=60
            )

            if response.status_code != 200:
                raise RuntimeError(
                    f"HTTP 오류: {response.status_code}"
                )

            try:
                data = response.json()

            except ValueError:
                raise RuntimeError(
                    "JSON 응답 아님: "
                    + response.text[:300]
                )

            result = data.get("response", {})
            header = result.get("header", {})

            code = str(header.get(
                "resultCode",
                data.get("resultCode", "")
            ))

            # 관광공사와 기상청 성공 코드 모두 허용
            if code not in ("0000", "00", "0"):

                message = header.get(
                    "resultMsg",
                    data.get("resultMsg", "알 수 없는 오류")
                )

                raise RuntimeError(
                    f"API 오류 {code}: {message}"
                )

            body = result.get("body", {})
            items = body.get("items", {})

            if isinstance(items, dict):
                items = items.get("item", [])

            if isinstance(items, dict):
                items = [items]

            if not isinstance(items, list):
                items = []

            return items

        except (requests.RequestException,
                RuntimeError) as e:

            print(f"요청 실패 ({attempt + 1}/3): {e}")
            time.sleep(2 ** (attempt + 1))

    return None


# ==========================================
# 3. JSON 저장 함수
# ==========================================

def save_json(filename, records):

    path = os.path.join(SAVE_DIR, filename)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(
            records,
            f,
            ensure_ascii=False,
            indent=4
        )


# ==========================================
# 4. 페이지 반복 수집 함수
# ==========================================

def collect_data(name, url, params,
                 filename, id_fields,
                 target=TARGET):

    records = []
    seen = set()
    page = 1

    print(f"\n===== {name} 수집 시작 =====")

    while len(records) < target:

        request_params = params.copy()

        request_params["numOfRows"] = PAGE_SIZE
        request_params["pageNo"] = page

        items = request_api(url, request_params)

        if not items:
            print("추가 데이터 없음 또는 API 오류")
            break

        before = len(records)

        for item in items:

            # 페이지 간 중복 수집 방지
            record_id = tuple(
                str(item.get(field, ""))
                for field in id_fields
            )

            if record_id not in seen:

                seen.add(record_id)
                records.append(item)

            if len(records) >= target:
                break

        print(
            f"{name} | {page}페이지 | "
            f"누적 {len(records)}/{target}건"
        )

        # 매 페이지마다 중간 저장
        save_json(filename, records)

        # 동일 페이지 반복 응답 방지
        if len(records) == before:
            print("새로운 데이터가 없어 종료합니다.")
            break

        page += 1
        time.sleep(0.5)

    save_json(filename, records)

    print(f"{name} 수집 종료: {len(records)}건")

    return records


# ==========================================
# 5. 관광사진 정보 4,000건
# ==========================================

photo_url = (
    "https://apis.data.go.kr/B551011/"
    "PhotoGalleryService1/galleryList1"
)

photo_params = {
    "MobileOS": "ETC",
    "MobileApp": "TravelProject",
    "arrange": "A",
    "_type": "json"
}

photos = collect_data(
    name="관광사진",
    url=photo_url,
    params=photo_params,
    filename="GW_photo_4000.json",
    id_fields=["galContentId"]
)


# ==========================================
# 6. 국문 관광지 정보 4,000건
# ==========================================

place_url = (
    "https://apis.data.go.kr/B551011/"
    "KorService2/areaBasedList2"
)

place_params = {
    "MobileOS": "ETC",
    "MobileApp": "TravelProject",
    "contentTypeId": "12",
    "arrange": "A",
    "_type": "json"
}

places = collect_data(
    name="국문 관광지",
    url=place_url,
    params=place_params,
    filename="GW_places_4000.json",
    id_fields=["contentid"]
)


# ==========================================
# 7. 기상청 ASOS 일자료 4,000건
# ==========================================

weather_url = (
    "https://apis.data.go.kr/1360000/"
    "AsosDalyInfoService/getWthrDataList"
)

# 전국 주요 기상관측소 10개
stations = {
    "108": "서울",
    "112": "인천",
    "119": "수원",
    "101": "춘천",
    "105": "강릉",
    "133": "대전",
    "143": "대구",
    "156": "광주",
    "159": "부산",
    "184": "제주"
}

weather_records = []

for station_id, station_name in stations.items():

    weather_params = {
        "dataType": "JSON",
        "dataCd": "ASOS",
        "dateCd": "DAY",
        "startDt": "20240101",
        "endDt": "20250203",
        "stnIds": station_id
    }

    station_data = collect_data(
        name=f"기상자료({station_name})",
        url=weather_url,
        params=weather_params,
        filename=f"ASOS_{station_id}.json",
        id_fields=["stnId", "tm"],
        target=400
    )

    weather_records.extend(station_data)

    save_json(
        "ASOS_weather_4000.json",
        weather_records
    )

    time.sleep(1)


# ==========================================
# 8. 최종 수집 결과
# ==========================================

print("\n==============================")
print("전체 데이터 수집 결과")
print("==============================")

results = {
    "관광사진": len(photos),
    "국문 관광지": len(places),
    "기상청 일자료": len(weather_records)
}

for name, count in results.items():

    status = "완료" if count == TARGET else "미완료"

    print(f"{name}: {count:,}건 [{status}]")

print(f"총합: {sum(results.values()):,}건")
print(f"저장 위치: {SAVE_DIR}")

# ==========================================
# 9. ZIP 파일 생성
# ==========================================

import zipfile

main_files = [
    "GW_photo_4000.json",
    "GW_places_4000.json",
    "ASOS_weather_4000.json"
]

with zipfile.ZipFile(
    "travel_data_12000.zip",
    "w",
    zipfile.ZIP_DEFLATED
) as z:

    for filename in main_files:

        path = os.path.join(SAVE_DIR, filename)

        if os.path.exists(path):
            z.write(path, arcname=filename)

print("ZIP 파일 생성 완료")

# Google Colab 자동 다운로드
try:
    from google.colab import files
    files.download("travel_data_12000.zip")

except ImportError:
    print("현재 작업 폴더에서 ZIP 파일을 확인하세요.")