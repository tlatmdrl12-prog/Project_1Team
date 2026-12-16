import requests  # HTTP API 요청을 보내는 requests 라이브러리를 가져온다.
import pandas as pd  # 표 형태 데이터 처리 라이브러리 pandas를 pd로 가져온다.
import json  # JSON 변환 및 저장용 표준 라이브러리를 가져온다.
import time  # 호출 사이 대기 시간을 제어하는 time 모듈을 가져온다.
from getpass import getpass  # 입력 내용이 화면에 표시되지 않는 인증키 입력 함수를 가져온다.

# 1. 공공데이터포털 일반 인증키(Decoding)
service_key = getpass("API 인증키 입력: ").strip()  # 인증키를 화면에 표시하지 않고 입력받고 양끝 공백을 제거한다.

# 2. API 주소
url = "https://apis.data.go.kr/B551011/KorService2/areaBasedList2"  # 관광공사 지역 기반 관광정보 API 주소를 지정한다.

# 3. 전체 데이터를 저장할 리스트
all_items = []  # 모든 페이지에서 받은 관광지 목록을 담을 빈 리스트를 만든다.

# 4. 1페이지부터 4페이지까지 반복 수집 (4000개) => 1, 14 : 12000개 자료.
for page in range(1, 5):  # 1부터 4까지 네 페이지를 순서대로 요청한다. 5는 포함하지 않는다.

    params = {  # API 요청에 전달할 파라미터 딕셔너리를 만든다.
        "serviceKey": service_key,  # 입력받은 인증키를 요청에 포함한다.
        "MobileOS": "ETC",  # 호출 환경을 ETC로 지정한다.
        "MobileApp": "TravelProject",  # API를 사용하는 앱 이름을 지정한다.
        "numOfRows": 1000,  # 페이지당 최대 1000건을 요청한다. 실제 반환량은 API에 따름.
        "pageNo": page,  # 현재 반복 중인 페이지 번호를 지정한다.
        "contentTypeId": 12,  # 관광지 유형 코드 12만 요청한다.
        "_type": "json"  # 응답 형식을 JSON으로 요청한다.
    }  # 요청 조건 또는 딕셔너리 정의를 닫는다.

    try:  # 오류가 발생할 수 있는 코드를 실행하는 예외 처리 블록을 시작한다.
        response = requests.get(  # HTTP GET 요청을 보내고 응답 객체를 받는다.
            url,  # 앞에서 지정한 API 주소를 전달한다.
            params=params,  # 요청 파라미터를 URL 쿼리로 전달한다.
            timeout=60  # 응답 대기 제한을 60초로 설정한다.
        )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

        response.raise_for_status()  # HTTP 오류 상태이면 예외를 발생시킨다.
        data = response.json()  # JSON 응답을 파이썬 객체로 변환한다.

        # API 응답 확인
        header = data.get("response", {}).get("header", {})  # response 내부 header를 찾고 없으면 빈 딕셔너리를 사용한다.

        if header.get("resultCode") != "0000":  # 관광공사 성공 코드 0000이 아니면 실패로 처리한다.
            print(f"{page}페이지 수집 실패")  # 실패한 페이지 번호를 출력한다.
            print(data)  # 응답 내용을 출력하여 오류 원인을 확인한다.
            break  # 페이지 반복을 종료한다.

        # 관광지 데이터 추출
        body = data["response"]["body"]  # 응답의 body 영역을 가져온다.
        items = body["items"]["item"]  # body 내부의 관광지 레코드 목록을 꺼낸다.

        # 전체 리스트에 추가
        all_items.extend(items)  # 이번 페이지의 레코드를 기존 목록 끝에 추가한다.

        print(f"{page}페이지 수집 완료: {len(items)}건")  # 이번 페이지의 반환 건수를 출력한다.
        print(f"누적 수집: {len(all_items)}건")  # 지금까지 누적된 건수를 출력한다.

        # API 연속 호출 부담 감소
        time.sleep(1)  # 연속 호출 부담을 줄이기 위해 1초 기다린다.

    except (requests.RequestException, ValueError, KeyError, TypeError) as e:  # 네트워크, 값 변환, 키 누락, 자료형 오류를 처리한다.
        print(f"{page}페이지 오류 발생: {e}")  # 페이지 번호와 예외 내용을 출력한다.
        break  # 오류 발생 후 나머지 페이지 수집을 중단한다.

# 5. 수집 데이터가 있는 경우 파일 저장
if all_items:  # 하나 이상의 레코드가 있을 때만 저장을 진행한다.

    # JSON 파일 저장
    with open("GW_places_4000.json", "w", encoding="utf-8") as f:  # UTF-8 JSON 파일을 쓰기 모드로 열고 자동으로 닫는다.
        json.dump(all_items, f, ensure_ascii=False, indent=4)  # 한글을 유지하고 들여쓰기 4칸으로 JSON을 저장한다.

    # DataFrame 변환
    df = pd.DataFrame(all_items)  # 리스트를 표 형태의 Pandas DataFrame으로 변환한다.

    # 전처리하지 않은 원본 CSV 저장
    df.to_csv(  # DataFrame을 CSV로 내보내는 함수를 호출한다.
        "GW_places_4000_raw.csv",  # 전처리 전 원본 CSV의 파일 이름을 지정한다.
        index=False,  # DataFrame 행 인덱스를 CSV에 포함하지 않는다.
        encoding="utf-8-sig"  # 엑셀 한글 호환을 위해 UTF-8 BOM 인코딩을 사용한다.
    )  # 여러 줄에 걸친 함수 호출 또는 표현식을 닫는다.

    print("\n==========================")  # 줄바꿈과 구분선을 출력한다.
    print("데이터 수집 종료")  # 수집 작업 종료 안내를 출력한다.
    print("총 수집 건수:", len(df))  # DataFrame 행 수를 출력한다.
    print("전체 컬럼 수:", len(df.columns))  # DataFrame 컬럼 수를 출력한다.
    print("중복 ID 수:", df["contentid"].duplicated().sum())  # contentid 컬럼에서 중복된 행 수를 계산해 출력한다.
    print("==========================")  # 결과 출력의 끝을 구분선으로 표시한다.

    # 데이터 미리보기
    display(df.head(10))  # 상위 10행을 노트북 display 함수로 표시한다.

else:  # 수집 결과가 비어 있을 때 실행한다.
    print("수집된 데이터가 없습니다.")  # 저장할 데이터가 없다는 메시지를 출력한다.
