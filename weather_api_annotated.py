import os  # 환경변수, 파일 경로 및 폴더 처리용 os 모듈을 가져온다.
import requests  # HTTP API 요청을 보내는 requests 라이브러리를 가져온다.
import pandas as pd  # 표 형태 데이터 처리 라이브러리 pandas를 pd로 가져온다.
from datetime import datetime, timedelta  # 날짜·시간 객체와 시간 차이 계산 도구를 가져온다.
from zoneinfo import ZoneInfo  # 지역 시간대를 적용하는 표준 라이브러리를 가져온다.
from dotenv import load_dotenv  # .env 파일에서 환경변수를 읽는 함수를 가져온다.

load_dotenv()  # .env에 저장된 환경변수를 현재 프로세스로 불러온다.
API_KEY = os.getenv("WEATHER_API_KEY")  # 환경변수 WEATHER_API_KEY에서 인증키를 읽는다.
URL = ("https://apis.data.go.kr/1360000/"  # 기상청 단기예보 API의 공통 URL을 지정한다.
       "VilageFcstInfoService_2.0/getVilageFcst")  # 단기예보 조회 경로를 붙여 완전한 URL을 만든다.

def get_base_datetime():  # 현재 시각에 사용 가능한 예보 발표 시각을 계산하는 함수를 정의한다.
    now = datetime.now(ZoneInfo("Asia/Seoul"))  # 한국 시간대를 적용하여 현재 날짜와 시간을 가져온다.
    now -= timedelta(minutes=20)  # 발표 직후 제공 지연을 고려해 현재 시각에서 20분을 뺀다.
    hours = [2, 5, 8, 11, 14, 17, 20, 23]  # 하루 8번의 단기예보 발표 시각을 리스트로 정의한다.
    available = [h for h in hours if h <= now.hour]  # 보정한 현재 시각 이전 또는 같은 시간의 발표 시각만 고른다.
    if available:  # 오늘 선택 가능한 발표 시각이 있는지 확인한다.
        hour = max(available)  # 가장 최근의 발표 시각을 선택한다.
    else:  # 오늘 발표 시각이 아직 없을 때 실행한다.
        now -= timedelta(days=1)  # 날짜를 하루 전으로 이동한다.
        hour = 23  # 전날 마지막 발표 시각인 23시를 선택한다.
    return now.strftime("%Y%m%d"), f"{hour:02d}00"  # 날짜는 YYYYMMDD, 시각은 HH00 문자열로 반환한다.

def get_weather(nx, ny):  # 예보 격자 X와 Y를 받아 예보를 수집하는 함수를 정의한다.
    base_date, base_time = get_base_datetime()  # 앞의 함수를 호출해 최신 발표 날짜와 시각을 얻는다.
    params = {  # 단기예보 API에 전달할 요청 조건을 만든다.
        "serviceKey": API_KEY,  # 환경변수에서 읽은 인증키를 요청에 포함한다.
        "pageNo": 1,  # 첫 페이지를 요청한다. 추가 페이지 처리는 아직 없다.
        "numOfRows": 2000,  # 한 페이지에 최대 2000개 항목을 요청한다.
        "dataType": "JSON",  # 응답 형식을 JSON으로 지정한다.
        "base_date": base_date,  # 예보 발표 날짜를 전달한다.
        "base_time": base_time,  # 예보 발표 시각을 전달한다.
        "nx": nx,  # 예보 격자 X 좌표를 전달한다.
        "ny": ny  # 예보 격자 Y 좌표를 전달한다.
    }  # 요청 조건 또는 딕셔너리 정의를 닫는다.
    response = requests.get(URL, params=params, timeout=30)  # GET 요청을 보내고 최대 30초의 응답 대기 제한을 둔다.
    response.raise_for_status()  # HTTP 오류 상태이면 예외를 발생시킨다.
    data = response.json()["response"]  # JSON 응답에서 response 영역을 가져온다.
    if data["header"]["resultCode"] != "00":  # 기상청 결과 코드가 성공 코드 00인지 검사한다.
        raise RuntimeError(data["header"])  # API 오류 내용을 RuntimeError로 전달한다.
    items = data["body"]["items"]["item"]  # body 내부 예보 항목 목록을 가져온다.
    return pd.DataFrame(items)  # 예보 항목을 DataFrame으로 변환해 반환한다.

if __name__ == "__main__":  # 이 파일을 직접 실행할 때만 아래 저장 작업을 실행한다.
    df = get_weather(60, 127)  # 서울 격자 예시  # 서울 예시 격자 (60, 127)의 예보를 요청한다.
    df.to_csv("weather_forecast.csv", index=False,  # 예보 DataFrame을 CSV로 저장하고 행 인덱스를 제외한다.
              encoding="utf-8-sig")  # CSV의 인코딩을 UTF-8 BOM으로 지정한다.
    print(df.head())  # 수집 결과의 첫 5행을 출력한다.
    print("기상청 예보 데이터 수집 완료")  # 예보 수집 완료 메시지를 출력한다.
