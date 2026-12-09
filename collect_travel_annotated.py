# ============================================================================
# ============================================================================
# ============================================================================
# ============================================================================

import requests  # HTTP API 요청을 보내는 requests 라이브러리를 가져온다.
import json  # JSON 변환 및 저장용 표준 라이브러리를 가져온다.
import time  # 호출 사이 대기 시간을 제어하는 time 모듈을 가져온다.
import os  # 환경변수, 파일 경로 및 폴더 처리용 os 모듈을 가져온다.

from getpass import getpass  # 입력 내용이 화면에 표시되지 않는 인증키 입력 함수를 가져온다.
from urllib.parse import unquote  # URL 인코딩 해제 함수를 가져온다. 이 원본에서는 사용하지 않는다.

# ==========================================
# 1. 기본 설정
# ==========================================

SERVICE_KEY = getpass("API 인증키 입력: ").strip()  # 노출된 원본 인증키 대신 실행 시 인증키를 안전하게 입력받는다.

TARGET = 4000  # 각 데이터 종류의 목표 수집량을 4000건으로 설정한다.
PAGE_SIZE = 100  # 한 페이지의 요청 건수를 100건으로 설정한다.

SAVE_DIR = "travel_data"  # 결과 JSON을 저장할 폴더 이름을 지정한다.
os.makedirs(SAVE_DIR, exist_ok=True)  # 저장 폴더가 없으면 만들고, 이미 있어도 오류를 내지 않는다.

session = requests.Session()  # 연결을 재사용하는 HTTP 세션을 만든다.

# ==========================================
# 2. API 요청 공통 함수
# ==========================================

def request_api(url, params):  # API 주소와 요청 조건을 받는 공통 요청 함수를 정의한다.

    params = params.copy()  # 호출자가 전달한 딕셔너리를 변경하지 않도록 복사한다.
    params["serviceKey"] = SERVICE_KEY  # 복사한 파라미터에 인증키를 추가한다.

    for attempt in range(3):  # 최대 세 번 요청을 시도한다. attempt는 0부터 2까지이다.

        try:  # 오류가 발생할 수 있는 코드를 실행하는 예외 처리 블록을 시작한다.
            response = session.get(  # 세션을 이용해 HTTP GET 요청을 보낸다.
                url,  # 요청할 API 주소를 전달한다.
                params=params,  # 요청 파라미터 딕셔너리를 전달한다.
                timeout=60  # 응답 대기 제한을 60초로 설정한다.
            )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

            if response.status_code != 200:  # HTTP 상태 코드가 200이 아닌지 검사한다.
                raise RuntimeError(  # HTTP 실패를 RuntimeError 예외로 전달한다.
                    f"HTTP 오류: {response.status_code}"  # 오류 메시지에 실제 HTTP 상태 코드를 넣는다.
                )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

            try:  # 오류가 발생할 수 있는 코드를 실행하는 예외 처리 블록을 시작한다.
                data = response.json()  # 응답 본문을 JSON 객체로 변환한다.

            except ValueError:  # JSON으로 변환할 수 없는 경우를 처리한다.
                raise RuntimeError(  # JSON 형식 오류를 RuntimeError로 전달한다.
                    "JSON 응답 아님: "  # JSON이 아니라는 안내 문자열을 만든다.
                    + response.text[:300]  # 응답 본문의 앞 300자만 오류 메시지에 붙인다.
                )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

            result = data.get("response", {})  # 응답의 response 영역을 가져오고 없으면 빈 딕셔너리를 사용한다.
            header = result.get("header", {})  # response의 header 영역을 가져온다.

            code = str(header.get(  # 성공 여부를 비교하기 위해 결과 코드를 문자열로 변환한다.
                "resultCode",  # header 안의 resultCode를 우선 찾는다.
                data.get("resultCode", "")  # header에 코드가 없으면 최상위 resultCode를 사용한다.
            ))  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

            # 관광공사와 기상청 성공 코드 모두 허용
            if code not in ("0000", "00", "0"):  # 관광공사와 기상청에서 사용하는 성공 코드 후보를 검사한다.

                message = header.get(  # 실패 응답에 포함된 오류 메시지를 조회한다.
                    "resultMsg",  # header 안의 resultMsg를 우선 사용한다.
                    data.get("resultMsg", "알 수 없는 오류")  # 없으면 최상위 메시지 또는 기본 오류 문구를 사용한다.
                )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

                raise RuntimeError(  # API 자체 오류를 RuntimeError로 전달한다.
                    f"API 오류 {code}: {message}"  # 결과 코드와 메시지를 결합하여 오류 원인을 남긴다.
                )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

            body = result.get("body", {})  # 응답에서 body 영역을 찾는다.
            items = body.get("items", {})  # body에서 items 영역을 가져온다.

            if isinstance(items, dict):  # items가 딕셔너리인지 확인한다.
                items = items.get("item", [])  # items 안의 item 목록을 꺼낸다.

            if isinstance(items, dict):  # 단일 레코드가 딕셔너리 형태인지 확인한다.
                items = [items]  # 단일 레코드를 길이 1의 리스트로 변환한다.

            if not isinstance(items, list):  # 최종 items가 리스트가 아닌 경우를 확인한다.
                items = []  # 예상 형식이 아니면 빈 리스트로 처리한다.

            return items  # 정상 응답의 레코드 목록을 반환한다.

        except (requests.RequestException,  # HTTP 요청 관련 예외를 잡는 except 절을 시작한다.
                RuntimeError) as e:  # RuntimeError도 함께 처리하고 예외를 e에 담는다.

            print(f"요청 실패 ({attempt + 1}/3): {e}")  # 몇 번째 시도에서 실패했는지와 오류 메시지를 출력한다.
            time.sleep(2 ** (attempt + 1))  # 2초, 4초, 8초로 대기 시간을 늘린다. 마지막 실패 후에도 기다린다.

    return None  # 세 번 모두 실패하면 None을 반환한다.


# ==========================================
# 3. JSON 저장 함수
# ==========================================

def save_json(filename, records):  # 파일 이름과 레코드 목록을 받는 JSON 저장 함수를 정의한다.

    path = os.path.join(SAVE_DIR, filename)  # 저장 폴더와 파일 이름을 운영체제에 맞게 결합한다.

    with open(path, "w", encoding="utf-8") as f:  # UTF-8 파일을 쓰기 모드로 열어 기존 내용을 덮어쓴다.
        json.dump(  # JSON 직렬화 및 파일 저장을 시작한다.
            records,  # 저장할 레코드 목록을 전달한다.
            f,  # 열어 둔 파일 객체를 전달한다.
            ensure_ascii=False,  # 한글을 유니코드 이스케이프 대신 실제 문자로 저장한다.
            indent=4  # JSON을 4칸 들여쓰기로 읽기 쉽게 저장한다.
        )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.


# ==========================================
# 4. 페이지 반복 수집 함수
# ==========================================

def collect_data(name, url, params,  # 데이터 종류, API 주소, 요청 조건을 받는 수집 함수를 시작한다.
                 filename, id_fields,  # 저장 파일 이름과 중복 판별에 사용할 키 목록을 받는다.
                 target=TARGET):  # 수집 목표의 기본값을 TARGET으로 지정한다.

    records = []  # 수집된 레코드를 담을 빈 리스트를 만든다.
    seen = set()  # 이미 본 식별자를 저장할 집합을 만든다.
    page = 1  # 첫 요청 페이지를 1로 설정한다.

    print(f"\n===== {name} 수집 시작 =====")  # 데이터 종류와 수집 시작 메시지를 출력한다.

    while len(records) < target:  # 누적 건수가 목표 미만인 동안 페이지 수집을 반복한다.

        request_params = params.copy()  # 공통 요청 조건을 복사한다.

        request_params["numOfRows"] = PAGE_SIZE  # 페이지 크기를 공통 설정값으로 지정한다.
        request_params["pageNo"] = page  # 현재 요청할 페이지 번호를 지정한다.

        items = request_api(url, request_params)  # 공통 API 함수로 요청하여 레코드를 받는다.

        if not items:  # 응답이 None이거나 빈 리스트인지 확인한다.
            print("추가 데이터 없음 또는 API 오류")  # 추가 레코드가 없거나 오류가 났음을 출력한다.
            break  # 페이지 반복을 중단한다.

        before = len(records)  # 이번 페이지 처리 전 누적 건수를 기록한다.

        for item in items:  # 반환된 레코드를 하나씩 순회한다.

            # 페이지 간 중복 수집 방지
            record_id = tuple(  # 여러 식별 필드를 조합해 튜플 키를 만들기 시작한다.
                str(item.get(field, ""))  # 각 필드의 값을 문자열로 바꾸고 없으면 빈 문자열을 쓴다.
                for field in id_fields  # 지정한 모든 식별 필드를 순서대로 적용한다.
            )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

            if record_id not in seen:  # 이미 수집한 식별자가 아닌지 검사한다.

                seen.add(record_id)  # 새 식별자를 집합에 등록한다.
                records.append(item)  # 새 레코드를 결과 리스트에 추가한다.

            if len(records) >= target:  # 목표 건수에 도달했는지 확인한다.
                break  # 레코드 반복을 중단해 목표 건수를 넘지 않게 한다.

        print(  # 현재 수집 진행 상황을 출력하기 시작한다.
            f"{name} | {page}페이지 | "  # 데이터 이름과 페이지 번호를 표시한다.
            f"누적 {len(records)}/{target}건"  # 현재 누적 건수와 목표 건수를 표시한다.
        )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

        # 매 페이지마다 중간 저장
        save_json(filename, records)  # 매 페이지 처리 후 전체 누적 결과를 JSON에 덮어쓴다.

        # 동일 페이지 반복 응답 방지
        if len(records) == before:  # 이번 페이지에서 신규 레코드가 없었는지 확인한다.
            print("새로운 데이터가 없어 종료합니다.")  # 중복 응답으로 더 이상 수집할 수 없다는 메시지를 출력한다.
            break  # 동일 페이지가 반복되는 경우 무한 반복을 방지한다.

        page += 1  # 다음 요청의 페이지 번호를 1 증가시킨다.
        time.sleep(0.5)  # 다음 API 호출 전 0.5초 기다린다.

    save_json(filename, records)  # 반복 종료 후 최종 레코드를 JSON 파일에 저장한다.

    print(f"{name} 수집 종료: {len(records)}건")  # 데이터 종류와 최종 수집 건수를 출력한다.

    return records  # 수집 레코드 리스트를 호출한 쪽으로 반환한다.


# ==========================================
# 5. 관광사진 정보 4,000건
# ==========================================

photo_url = (  # 관광사진 API URL 문자열을 구성하기 시작한다.
    "https://apis.data.go.kr/B551011/"  # 공공데이터포털 관광공사 API의 공통 주소를 지정한다.
    "PhotoGalleryService1/galleryList1"  # 관광사진 갤러리 목록 조회 경로를 이어 붙인다.
)  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

photo_params = {  # 관광사진 API의 요청 조건 딕셔너리를 만든다.
    "MobileOS": "ETC",  # 호출 환경을 ETC로 지정한다.
    "MobileApp": "TravelProject",  # 앱 이름을 TravelProject로 지정한다.
    "arrange": "A",  # 정렬 옵션 A를 요청한다. 정확한 의미는 API 명세 확인이 필요하다.
    "_type": "json"  # JSON 응답을 요청한다.
}  # 요청 조건 또는 딕셔너리 정의를 닫는다.

photos = collect_data(  # 공통 수집 함수를 실행하고 관광사진 목록을 photos에 저장한다.
    name="관광사진",  # 진행 로그에 표시할 이름을 관광사진으로 설정한다.
    url=photo_url,  # 관광사진 API 주소를 전달한다.
    params=photo_params,  # 관광사진 요청 조건을 전달한다.
    filename="GW_photo_4000.json",  # 관광사진 결과 JSON 이름을 지정한다.
    id_fields=["galContentId"]  # galContentId를 중복 판별 키로 사용한다.
)  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.


# ==========================================
# 6. 국문 관광지 정보 4,000건
# ==========================================

place_url = (  # 국문 관광지 API URL 문자열을 구성하기 시작한다.
    "https://apis.data.go.kr/B551011/"  # 관광공사 API의 공통 주소를 지정한다.
    "KorService2/areaBasedList2"  # 국문 지역 기반 관광정보 목록 조회 경로를 붙인다.
)  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

place_params = {  # 국문 관광지 API 요청 조건을 만든다.
    "MobileOS": "ETC",  # 호출 환경을 ETC로 지정한다.
    "MobileApp": "TravelProject",  # 앱 이름을 TravelProject로 지정한다.
    "contentTypeId": "12",  # 관광지 유형 코드 12를 지정한다.
    "arrange": "A",  # 정렬 옵션 A를 요청한다.
    "_type": "json"  # JSON 응답을 요청한다.
}  # 요청 조건 또는 딕셔너리 정의를 닫는다.

places = collect_data(  # 공통 수집 함수로 관광지를 수집해 places에 저장한다.
    name="국문 관광지",  # 진행 로그에 표시할 데이터 이름을 지정한다.
    url=place_url,  # 국문 관광지 API 주소를 전달한다.
    params=place_params,  # 국문 관광지 요청 조건을 전달한다.
    filename="GW_places_4000.json",  # 관광지 결과 JSON 이름을 지정한다.
    id_fields=["contentid"]  # contentid를 관광지 중복 판별 키로 지정한다.
)  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.


# ==========================================
# 7. 기상청 ASOS 일자료 4,000건
# ==========================================

weather_url = (  # ASOS 일자료 조회 API 주소를 구성하기 시작한다.
    "https://apis.data.go.kr/1360000/"  # 공공데이터포털 기상청 API 공통 주소를 지정한다.
    "AsosDalyInfoService/getWthrDataList"  # 종관기상관측 일자료 조회 경로를 붙인다.
)  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

# 전국 주요 기상관측소 10개
stations = {  # 관측소 ID와 표시용 지역명을 연결한 딕셔너리를 만든다.
    "108": "서울",  # 서울 관측소 ID 108을 등록한다.
    "112": "인천",  # 인천 관측소 ID 112를 등록한다.
    "119": "수원",  # 수원 관측소 ID 119를 등록한다.
    "101": "춘천",  # 춘천 관측소 ID 101을 등록한다.
    "105": "강릉",  # 강릉 관측소 ID 105를 등록한다.
    "133": "대전",  # 대전 관측소 ID 133을 등록한다.
    "143": "대구",  # 대구 관측소 ID 143을 등록한다.
    "156": "광주",  # 광주 관측소 ID 156을 등록한다.
    "159": "부산",  # 부산 관측소 ID 159를 등록한다.
    "184": "제주"  # 제주 관측소 ID 184를 등록한다.
}  # 요청 조건 또는 딕셔너리 정의를 닫는다.

weather_records = []  # 모든 관측소의 일자료를 합칠 빈 리스트를 만든다.

for station_id, station_name in stations.items():  # 관측소 ID와 지역명을 한 쌍씩 꺼내 반복한다.

    weather_params = {  # 현재 관측소에 대한 일자료 API 요청 조건을 만든다.
        "dataType": "JSON",  # 응답 형식을 JSON으로 지정한다.
        "dataCd": "ASOS",  # 자료 종류를 ASOS로 지정한다.
        "dateCd": "DAY",  # 시간 단위를 일(DAY)로 지정한다.
        "startDt": "20240101",  # 수집 시작일을 2024년 1월 1일로 지정한다.
        "endDt": "20250203",  # 수집 종료일을 2025년 2월 3일로 지정한다.
        "stnIds": station_id  # 현재 반복 중인 관측소 ID를 요청한다.
    }  # 요청 조건 또는 딕셔너리 정의를 닫는다.

    station_data = collect_data(  # 현재 관측소의 일자료를 공통 함수로 수집한다.
        name=f"기상자료({station_name})",  # 로그에 현재 관측소의 지역명을 넣는다.
        url=weather_url,  # ASOS 일자료 API 주소를 전달한다.
        params=weather_params,  # 현재 관측소의 요청 조건을 전달한다.
        filename=f"ASOS_{station_id}.json",  # 관측소 ID가 포함된 개별 JSON 파일 이름을 지정한다.
        id_fields=["stnId", "tm"],  # 관측소 ID와 관측일을 조합해 중복을 판별한다.
        target=400  # 관측소별 목표를 400건으로 제한한다.
    )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

    weather_records.extend(station_data)  # 현재 관측소의 자료를 전체 기상자료 목록에 추가한다.

    save_json(  # 지금까지 합친 기상자료를 JSON으로 저장한다.
        "ASOS_weather_4000.json",  # 통합 ASOS 결과 파일 이름을 지정한다.
        weather_records  # 누적 기상자료 목록을 전달한다.
    )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

    time.sleep(1)  # 다음 관측소 요청 전 1초 기다린다.


# ==========================================
# 8. 최종 수집 결과
# ==========================================

print("\n==============================")  # 결과 표시 앞에 줄바꿈과 구분선을 출력한다.
print("전체 데이터 수집 결과")  # 전체 데이터 수집 결과 제목을 출력한다.
print("==============================")  # 제목 아래 구분선을 출력한다.

results = {  # 데이터 종류별 수집 건수를 담는 딕셔너리를 만든다.
    "관광사진": len(photos),  # 관광사진 리스트의 길이를 기록한다.
    "국문 관광지": len(places),  # 국문 관광지 리스트의 길이를 기록한다.
    "기상청 일자료": len(weather_records)  # 통합 ASOS 자료의 길이를 기록한다.
}  # 요청 조건 또는 딕셔너리 정의를 닫는다.

for name, count in results.items():  # 데이터 종류와 수집 건수를 하나씩 순회한다.

    status = "완료" if count == TARGET else "미완료"  # 건수가 목표와 같으면 완료, 아니면 미완료로 표시한다.

    print(f"{name}: {count:,}건 [{status}]")  # 데이터 이름과 천 단위 구분 건수, 완료 상태를 출력한다.

print(f"총합: {sum(results.values()):,}건")  # 세 종류의 건수를 합해 전체 건수를 출력한다.
print(f"저장 위치: {SAVE_DIR}")  # 결과 파일이 저장된 폴더 이름을 출력한다.

# ==========================================
# 9. ZIP 파일 생성
# ==========================================

import zipfile  # ZIP 압축 파일 생성용 표준 라이브러리를 가져온다.

main_files = [  # ZIP에 넣을 주요 결과 파일 목록을 만든다.
    "GW_photo_4000.json",  # 관광사진 JSON을 압축 대상에 등록한다.
    "GW_places_4000.json",  # 국문 관광지 JSON을 압축 대상에 등록한다.
    "ASOS_weather_4000.json"  # 통합 ASOS JSON을 압축 대상에 등록한다.
]  # 리스트 정의를 닫는다.

with zipfile.ZipFile(  # ZIP 파일을 열고 블록이 끝나면 자동으로 닫는다.
    "travel_data_12000.zip",  # 생성할 ZIP 파일 이름을 지정한다.
    "w",  # 쓰기 모드로 새 ZIP을 만들거나 기존 파일을 덮어쓴다.
    zipfile.ZIP_DEFLATED  # DEFLATE 압축 방식을 사용한다.
) as z:  # 열린 ZIP 파일 객체를 z라는 이름으로 사용한다.

    for filename in main_files:  # 압축 대상 파일 이름을 하나씩 꺼낸다.

        path = os.path.join(SAVE_DIR, filename)  # 저장 폴더와 파일 이름을 결합해 실제 경로를 구한다.

        if os.path.exists(path):  # 해당 파일이 존재하는지 확인한다.
            z.write(path, arcname=filename)  # 존재하는 파일을 ZIP에 추가하고 내부 이름을 지정한다.

print("ZIP 파일 생성 완료")  # ZIP 파일 생성 작업 완료 메시지를 출력한다.

# Google Colab 자동 다운로드
try:  # 오류가 발생할 수 있는 코드를 실행하는 예외 처리 블록을 시작한다.
    from google.colab import files  # Google Colab 환경에서 다운로드 모듈을 가져온다.
    files.download("travel_data_12000.zip")  # 생성된 ZIP을 브라우저에서 다운로드하도록 요청한다.

except ImportError:  # Colab 모듈을 가져올 수 없는 일반 파이썬 환경을 처리한다.
    print("현재 작업 폴더에서 ZIP 파일을 확인하세요.")  # 현재 작업 폴더에서 ZIP을 확인하라는 메시지를 출력한다.
