"""관광지 추가정보 수집. 모든 경로는 이 코드 파일 기준."""
import argparse, hashlib, json, math, os, re, time
from datetime import datetime, timedelta, date
from pathlib import Path
from zoneinfo import ZoneInfo
import pandas as pd
from urllib.request import Request, urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parent                # 코드 폴더 (2_코드/추가수집)
TEAM = Path(__file__).resolve().parents[2]                # E:\team_project (2_코드/추가수집 의 두 단계 위)
IN = TEAM / "1_원본" / "추가수집_입력"
RAW = TEAM / "1_원본" / "API_캐시"
OUT = TEAM / "3_결과" / "추가수집_결과"
for p in (IN, RAW, OUT):
    p.mkdir(parents=True, exist_ok=True)
# 환경변수가 .env보다 우선. 비밀키를 로그에 출력하지 않는다.
env_path = ROOT / ".env"
if env_path.exists():
    for line in env_path.read_text(encoding="utf-8-sig").splitlines():
        if line.strip() and not line.lstrip().startswith("#") and "=" in line:
            name,value=line.split("=",1)
            os.environ.setdefault(name.strip(),value.strip().strip('"').strip("'"))
KST = ZoneInfo("Asia/Seoul")
TOUR = "https://apis.data.go.kr/B551011/"
WEATHER = "https://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/"
BUDGET = 100
CALLS = 0

# ── 서비스별 하루 호출 한도 ─────────────────────────────────────────────
# 공공데이터포털 개발계정은 서비스마다 하루 1,000회(기상청 단기예보 10,000회).
# 오늘 쓴 횟수를 1_원본/API_캐시/_daily_calls.json에 기록해, 한도에 닿으면 호출하지 않고 멈춘다.
# 받은 응답은 캐시에 남으므로 다음 날 같은 명령을 다시 실행하면 이어서 받는다.
# 여유분(SAFETY)은 브라우저 테스트 등 다른 곳에서 쓴 호출을 위한 몫. 한도가 다르면 .env에 QUOTA_서비스이름=숫자 로 지정.
DAILY_QUOTA = {"VilageFcstInfoService_2.0": 10000, "naver_trend": 1500}   # 네이버 검색어트렌드: 월 5만 → 하루 약 1,600
DEFAULT_QUOTA = 1000
SAFETY = 30
USAGE_FILE = RAW / "_daily_calls.json"

def service_of(url):
    """호출 주소에서 한도가 따로 매겨지는 서비스 이름을 뽑는다."""
    if "naverapihub" in url or "openapi.naver.com" in url: return "naver_trend"
    if "dapi.kakao.com" in url: return "kakao"
    m = re.search(r"apis?\.data\.go\.kr/(?:B551011/|1360000/|openapi/)?([^/?]+)", url)
    return m.group(1) if m else "기타"

def quota_of(service):
    env = os.getenv("QUOTA_" + re.sub(r"[^0-9A-Za-z_]", "_", service), "").strip()
    return int(env) if env.isdigit() else DAILY_QUOTA.get(service, DEFAULT_QUOTA)

def usage_today():
    today = datetime.now(KST).strftime("%Y-%m-%d")
    try: data = json.loads(USAGE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError): data = {}
    return today, {today: data.get(today, {})}   # 지난 날짜 기록은 버린다

def use_quota(service):
    """한도 안이면 1회 기록, 넘으면 예외."""
    today, data = usage_today()
    used = data[today].get(service, 0)
    if used >= quota_of(service) - SAFETY:
        raise RuntimeError(f"오늘 {service} 하루 한도 도달({used}회) → 내일 같은 명령으로 이어서 받기")
    data[today][service] = used + 1
    USAGE_FILE.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

def mark_exhausted(service):
    """API가 직접 '한도 초과'를 알려 오면 오늘은 그 서비스를 더 부르지 않는다."""
    today, data = usage_today()
    data[today][service] = quota_of(service)
    USAGE_FILE.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

def print_usage():
    today, data = usage_today()
    if not data[today]: return
    print(f"\n[{today} 서비스별 사용량 / 한도]")
    for svc, n in sorted(data[today].items()):
        print(f"  {svc}: {n} / {quota_of(svc)}")
REFRESH = False
ERRORS = []


def now():
    return datetime.now(KST).isoformat(timespec="seconds")

def read_csv(path):
    """한글 공공 CSV 인코딩 대응, 코드의 앞자리 0 유지."""
    for enc in ("utf-8-sig", "cp949", "euc-kr"):
        try:
            return pd.read_csv(path, encoding=enc, dtype=str, keep_default_na=False)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"CSV 인코딩 확인: {path.name}")

def save(name, rows, columns=None):
    frame = pd.DataFrame(rows)
    if frame.empty and columns:
        frame = pd.DataFrame(columns=columns)
    elif frame.empty and len(frame.columns) == 0:
        frame = pd.DataFrame(columns=["spot_id", "status"])
    (OUT / name).parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUT / name, index=False, encoding="utf-8-sig")
    print(f"{name}: {len(frame)}행")
    return frame

def key(name, fallback=None):
    val = os.getenv(name, "").strip() or (os.getenv(fallback, "").strip() if fallback else "")
    if not val:
        raise RuntimeError(f".env에 {name} 설정 필요")
    return val

def request_json(url, params=None, *, headers=None, body=None, secret_key=None, ttl=86400):
    """키 제외한 요청 식별자로 응답 캐싱. 키·URL 오류문은 출력하지 않음."""
    global CALLS
    params = dict(params or {})
    public = {"url":url,"params":params,"body":body}
    h = hashlib.sha256(json.dumps(public, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    cache = RAW / (h + ".json")
    if not REFRESH and cache.exists() and time.time()-cache.stat().st_mtime < ttl:
        return json.loads(cache.read_text(encoding="utf-8"))["response"]
    if CALLS >= BUDGET:
        raise RuntimeError("API 호출 예산 초과: --budget 조정 또는 나중에 재실행")
    service = service_of(url)
    use_quota(service)
    CALLS += 1
    if secret_key:
        params["serviceKey"] = secret_key
    try:
        query = urlencode(params)
        target = url + ("?" + query if query else "")
        hdr = dict(headers or {})
        rawbody = None
        if body is not None:
            hdr["Content-Type"] = "application/json; charset=utf-8"
            rawbody = json.dumps(body, ensure_ascii=False).encode("utf-8")
        with urlopen(Request(target, data=rawbody, headers=hdr), timeout=35) as resp:
            text = resp.read().decode("utf-8-sig", errors="replace")
            if "LIMITED_NUMBER_OF_SERVICE_REQUESTS" in text:   # 공공데이터포털 한도 초과는 XML로 옴
                mark_exhausted(service)
                raise RuntimeError(f"오늘 {service} 하루 한도 초과 → 내일 이어서 받기")
            try:
                data = json.loads(text)
            except ValueError:
                raise RuntimeError("JSON 아닌 응답: 승인 또는 API 상세기능 확인") from None
    except HTTPError as exc:
        if exc.code == 429:
            mark_exhausted(service)
            raise RuntimeError(f"오늘 {service} 하루 한도 초과(HTTP 429) → 내일 이어서 받기") from None
        raise RuntimeError(f"HTTP {exc.code}; 승인/키/호출량 확인") from None
    except (URLError, TimeoutError, OSError):
        raise RuntimeError("네트워크 요청 실패") from None
    # 공공 API는 HTTP 200에서도 오류 코드를 반환할 수 있다.
    header = data.get("response", data).get("header", {})
    code = str(header.get("resultCode", "00"))
    if code == "22":   # LIMITED_NUMBER_OF_SERVICE_REQUESTS_EXCEEDS
        mark_exhausted(service)
        raise RuntimeError(f"오늘 {service} 하루 한도 초과(결과코드 22) → 내일 이어서 받기")
    if code not in {"00", "0", "0000", "03"}:
        raise RuntimeError(f"공공 API 결과코드 {code}; 서비스 승인/파라미터 확인")
    if "errorCode" in data or "error" in data or "OpenAPI_ServiceResponse" in data:
        raise RuntimeError("API 오류 응답")
    if ttl > 0: cache.write_text(json.dumps({"request":public,"collected_at":now(),"response":data},ensure_ascii=False),encoding="utf-8")
    time.sleep(0.15)
    return data

def items(data):
    # 대부분 {"response":{"body":...}} 형태지만 표준데이터 API는 {"header":..,"body":..}로 바로 온다.
    body = data.get("response", data).get("body", {})
    if not isinstance(body, dict):
        return [], 0
    obj = body.get("items") or {}
    rows = obj.get("item", []) if isinstance(obj, dict) else obj
    if isinstance(rows, dict): rows = [rows]
    if not isinstance(rows, list): rows = []
    try: total = int(body.get("totalCount", len(rows)))
    except (TypeError,ValueError): total = len(rows)
    return rows, total

def public_pages(service, operation, params, api_key, ttl=86400, rows=100, max_pages=100):
    """페이지 순회. 최대 페이지를 넘으면 조용히 잘라내지 않고 중단."""
    result = []
    for page in range(1,max_pages+1):
        query = {"MobileOS":"ETC","MobileApp":"TravelTeam","_type":"json","numOfRows":rows,"pageNo":page,**params}
        payload = request_json(TOUR+service+"/"+operation,query,secret_key=api_key,ttl=ttl)
        batch,total = items(payload)
        result.extend(batch)
        if not batch or len(result)>=total:
            return result
    raise RuntimeError("페이지 한도 도달: 조회 범위를 줄이세요")

def normal(s):
    return re.sub(r"[^0-9a-z가-힣]", "", str(s).lower())

def haversine(lat1,lon1,lat2,lon2):
    a,b,c,d = map(math.radians,map(float,(lat1,lon1,lat2,lon2)))
    h = math.sin((c-a)/2)**2+math.cos(a)*math.cos(c)*math.sin((d-b)/2)**2
    return 6371*2*math.asin(math.sqrt(min(1,h)))

def master(limit=None):
    d=read_csv(IN/"spots.csv")
    if d.spot_id.duplicated().any(): raise ValueError("spots.csv spot_id 중복")
    return d.head(limit) if limit else d

def report(task, ident, msg):
    ERRORS.append({"task":task,"id":str(ident),"message":str(msg),"time":now()})
    print(f"[{task}] {ident}: {msg}")

def match_candidates(spot, candidates):
    names = {normal(spot["spot"]), normal(spot.get("found_title",""))} - {""}
    found = []
    for c in candidates:
        if normal(c.get("title","")) not in names: continue
        try: km=haversine(spot["lat"],spot["lon"],c["mapy"],c["mapx"])
        except (ValueError,KeyError,TypeError): continue
        if km <= 2: found.append((km,c))
    found.sort(key=lambda x:x[0])
    ids={str(c.get("contentid","")) for _,c in found}
    if len(ids)==1 and "" not in ids:
        return found[0][1],round(found[0][0],3),"matched"
    if found: return {},None,"ambiguous"
    # 정확히 같은 이름이 없을 때만: 이름이 서로 포함되고(예: '순천만습지' ↔ '순천만습지(순천만자연생태공원)')
    # 1km 안에 있는 후보가 딱 하나면 연결. match_basis 열로 구분되니 나중에 검수 가능.
    near=[]
    for c in candidates:
        t=normal(c.get("title",""))
        if not t or not any(len(n)>=3 and (n in t or t in n) for n in names): continue
        try: km=haversine(spot["lat"],spot["lon"],c["mapy"],c["mapx"])
        except (ValueError,KeyError,TypeError): continue
        if km<=1: near.append((km,c))
    near.sort(key=lambda x:x[0])
    if len({str(c.get("contentid","")) for _,c in near})==1 and near[0][1].get("contentid"):
        return near[0][1],round(near[0][0],3),"matched"
    return {},None,"unmatched"

def prepare(limit=None, online=False):
    source=read_csv(IN/"tourapi_reference.csv")
    groups={}
    for row in source.to_dict("records"):
        groups.setdefault(normal(row["title"]),[]).append(row)
    result=[]
    for s in master(limit).to_dict("records"):
        candidates=[]
        for name in {normal(s["spot"]),normal(s.get("found_title",""))}:
            candidates.extend(groups.get(name,[]))
        c,dist,status=match_candidates(s,candidates)
        basis="기준표 같은 이름" if status=="matched" else ""
        if status=="unmatched" and online:
            # 이름이 길면 검색이 안 될 수 있어 원래 이름 → 검토된 다른 이름 순서로 검색
            for word in dict.fromkeys(w for w in [s["spot"],s.get("found_title","")] if w):
                try:
                    candidates=public_pages("KorService2","searchKeyword2",{"keyword":word},key("TOUR_API_KEY"),rows=100,max_pages=5,ttl=30*86400)
                    c,dist,status=match_candidates(s,candidates)
                except RuntimeError as e:
                    report("match",s["spot_id"],e); break
                if status=="matched":
                    basis="온라인 검색"+("(같은 이름)" if normal(c.get("title",""))==normal(s["spot"]) or normal(c.get("title",""))==normal(s.get("found_title","")) else "(이름 일부+1km, 검수 권장)")
                    break
        result.append({**s,"content_id":c.get("contentid",""),"content_type_id":c.get("contenttypeid",""),
            "matched_title":c.get("title",""),"address":c.get("addr1",""),"ldong_regn":c.get("lDongRegnCd",""),
            "ldong_signgu":c.get("lDongSignguCd",""),"distance_km":dist,"match_status":status,"match_basis":basis})
    # 손으로 찾은 매핑(1_원본/추가수집_입력/manual_mapping.csv)이 있으면 자동 매칭 결과 대신 그 값을 쓴다.
    # 00_prepare.py를 다시 실행해도 직접 찾아 넣은 content_id가 지워지지 않게 하려는 것.
    manual_path=IN/"manual_mapping.csv"
    if manual_path.exists():
        manual={r["spot_id"]:r for r in read_csv(manual_path).to_dict("records") if r.get("content_id","").strip()}
        for row in result:
            r=manual.get(str(row["spot_id"]))
            if not r: continue
            if r["content_id"].strip()=="-":   # '-' = 맞는 항목이 없다고 확인함 → 자동 매칭 결과도 지우고 미매칭으로
                for col in ["content_id","content_type_id","matched_title","address","ldong_regn","ldong_signgu","distance_km"]:
                    row[col]=""
                row["match_basis"]=r.get("match_basis",""); row["match_status"]="unmatched"
                continue
            for col in ["content_id","content_type_id","matched_title","address","ldong_regn","ldong_signgu","distance_km","match_basis"]:
                row[col]=r.get(col,"")
            row["match_status"]="matched"
        print(f"수동 매핑 적용: {len(manual)}곳 (1_원본/추가수집_입력/manual_mapping.csv)")
    d=save("00_spot_mapping.csv",result)
    print(d.match_status.value_counts().to_string())
    print("수동 검수: 매칭 실패/중복 행의 content_id, content_type_id 및 match_status=matched를 직접 입력")

def mapped(limit):
    p=OUT/"00_spot_mapping.csv"
    if not p.exists(): raise RuntimeError("먼저 python collector.py prepare 실행")
    d=read_csv(p)
    d=d[(d.match_status=="matched") & (d.content_id!="")]
    return d.head(limit) if limit else d

def select_spots(task, limit, services, output):
    for _,_,_,k in services: key(k,"TOUR_API_KEY")
    rows=[]
    for s in mapped(limit).to_dict("records"):
        row={"spot_id":s["spot_id"],"content_id":s["content_id"],"spot":s["spot"],"collected_at":now()}
        ok=0
        for service,op,params,k in services:
            try:
                query={"contentId":s["content_id"]}
                if params: query["contentTypeId"]=s["content_type_id"]
                vals=public_pages(service,op,query,key(k,"TOUR_API_KEY"),ttl=7*86400)
                # 원본 응답 그대로 저장; 중복/유형마다 다른 필드 보존.
                row[op+"_json"]=json.dumps(vals,ensure_ascii=False)
                row[op+"_status"]="ok" if vals else "no_data"
                if vals:
                    ok+=1
                    if len(vals)==1:
                        for field,value in vals[0].items():
                            row[op+"_"+field]=value if not isinstance(value,(dict,list)) else json.dumps(value,ensure_ascii=False)
            except RuntimeError as e:
                row[op+"_status"]="error"
                report(task,s["spot_id"],e)
        row["status"]="ok" if ok==len(services) else "partial" if ok else "no_verified_data"
        rows.append(row)
    save(output,rows,["spot_id","status"])

def details(limit):
    select_spots("detail",limit,[("KorService2","detailCommon2",False,"TOUR_API_KEY"),("KorService2","detailIntro2",True,"TOUR_API_KEY"),("KorService2","detailInfo2",True,"TOUR_API_KEY")],"02_tour_detail.csv")

def accessibility(limit):
    select_spots("accessibility",limit,[("KorWithService2","detailWithTour2",False,"ACCESS_API_KEY")],"06_accessibility.csv")

def pet(limit):
    select_spots("pet",limit,[("KorPetTourService2","detailPetTour2",False,"PET_API_KEY")],"07_pet_travel.csv")

def grid(lat,lon):
    """기상청 DFS Lambert 격자 변환."""
    re_=6371.00877/5.; slat1=math.radians(30); slat2=math.radians(60)
    olon=math.radians(126); olat=math.radians(38)
    sn=math.log(math.cos(slat1)/math.cos(slat2))/math.log(math.tan(math.pi/4+slat2/2)/math.tan(math.pi/4+slat1/2))
    sf=math.tan(math.pi/4+slat1/2)**sn*math.cos(slat1)/sn
    ro=re_*sf/math.tan(math.pi/4+olat/2)**sn
    ra=re_*sf/math.tan(math.pi/4+math.radians(float(lat))/2)**sn
    theta=(math.radians(float(lon))-olon)*sn
    return math.floor(ra*math.sin(theta)+43+0.5),math.floor(ro-ra*math.cos(theta)+136+0.5)

def weather(limit):
    # 발표 후 15분 여유. 02,05,08,11,14,17,20,23시 기준.
    current=datetime.now(KST)-timedelta(minutes=15)
    hour=max((h for h in (2,5,8,11,14,17,20,23) if h<=current.hour),default=None)
    if hour is None: current-=timedelta(days=1);hour=23
    key("WEATHER_API_KEY","TOUR_API_KEY")
    rows=[]; bygrid={}
    for s in master(limit).to_dict("records"):
        try:
            nx,ny=grid(s["lat"],s["lon"])
            g=(nx,ny)
            if g not in bygrid:
                # 발표 시각에 따라 1,000행을 넘을 수 있어 페이지를 끝까지 넘겨 받는다.
                vals=[]
                for page in range(1,6):
                    data=request_json(WEATHER+"getVilageFcst",{"pageNo":page,"numOfRows":1000,"dataType":"JSON","base_date":current.strftime("%Y%m%d"),"base_time":f"{hour:02d}00","nx":nx,"ny":ny},secret_key=key("WEATHER_API_KEY","TOUR_API_KEY"),ttl=3*3600)
                    batch,total=items(data)
                    vals.extend(batch)
                    if not batch or len(vals)>=total: break
                bygrid[g]=vals
            for v in bygrid[g]:
                rows.append({"spot_id":s["spot_id"],"nx":nx,"ny":ny,**v,"collected_at":now()})
        except (RuntimeError,ValueError) as e: report("weather",s["spot_id"],e)
    save("04_weather_forecast.csv",rows,["spot_id","nx","ny","fcstDate","fcstTime","category","fcstValue"])
    save("04_weather_daily.csv",weather_daily(rows),WEATHER_DAILY_COLUMNS)

WEATHER_DAILY_COLUMNS=["spot_id","fcst_date","min_temp","max_temp","max_rain_prob","rain_expected","sky","collected_at"]

def weather_daily(rows):
    """시간별 예보(긴 형식)를 관광지+날짜 한 행으로 요약. 값이 없으면 빈칸(NULL).
    rain_expected: 강수형태(PTY)가 0이 아니거나 강수확률 60% 이상이면 Y. 비 예보 시 실내 대체 추천용."""
    if not rows: return []
    d=pd.DataFrame(rows)
    d["value"]=pd.to_numeric(d["fcstValue"],errors="coerce")
    out=[]
    for (sid,day),g in d.groupby(["spot_id","fcstDate"],sort=True):
        def pick(category,how):
            v=g.loc[g.category==category,"value"].dropna()
            if v.empty: return None
            return float(v.min() if how=="min" else v.max())
        tmp_min=pick("TMN","min"); tmp_max=pick("TMX","max")
        if tmp_min is None: tmp_min=pick("TMP","min")   # 최저/최고 항목이 없는 날은 시간별 기온으로 대체
        if tmp_max is None: tmp_max=pick("TMP","max")
        pop=pick("POP","max"); pty=pick("PTY","max"); sky=pick("SKY","max")
        if pop is None and pty is None: rain=""
        else: rain="Y" if (pty or 0)>0 or (pop or 0)>=60 else "N"
        out.append({"spot_id":sid,"fcst_date":day,"min_temp":tmp_min,"max_temp":tmp_max,"max_rain_prob":pop,
            "rain_expected":rain,"sky":{1:"맑음",3:"구름많음",4:"흐림"}.get(int(sky),"") if sky is not None else "",
            "collected_at":g["collected_at"].iloc[0]})
    return out

def concentration(limit):
    """관광지 집중률(향후 30일 상대 예측값).
    지역코드는 00_fill_concentration_codes.py가 채운 법정동 코드(예: areaCd=51, signguCd=51130).
    관광지명(tAtsNm)은 선택값이라 시군구 단위로 한 번만 조회한 뒤, 응답의 관광지명과 우리 관광지명을 비교해 연결한다."""
    p=IN/"concentration_codes.csv"
    codes=read_csv(p)
    if not ((codes.areaCd!="") & (codes.signguCd!="")).any(): raise RuntimeError("먼저 python 00_fill_concentration_codes.py 실행")
    api_key=key("CONCENTRATION_API_KEY","TOUR_API_KEY")
    codes=codes.head(limit) if limit else codes
    codes=codes[(codes.areaCd!="") & (codes.signguCd!="")]
    rows=[]; region_all=[]; missing=[]   # missing: 집중률을 못 찾은 관광지 → 아래에서 같은 지역 평균으로 채움
    for (area,signgu),group in codes.groupby(["areaCd","signguCd"],sort=False):
        try:
            vals=public_pages("TatsCnctrRateService","tatsCnctrRatedList",{"areaCd":area,"signguCd":signgu},api_key,ttl=86400,rows=1000)
        except RuntimeError as e:
            for s in group.to_dict("records"):
                report("concentration",s["spot_id"],f"{e} → 평균으로 채우지 않음, 다시 실행하면 이어서 받음")
            continue
        for v in vals: region_all.append({"query_areaCd":area,"query_signguCd":signgu,**v,"collected_at":now()})
        for s in group.to_dict("records"):
            mine={normal(n) for n in [s["tAtsNm"],*s.get("alt_names","").split("|")] if normal(n)}
            hits=[]
            for v in vals:
                theirs=normal(v.get("tAtsNm",""))
                if not theirs: continue
                if theirs in mine: hits.append(("exact",v))
                elif any(len(m)>=2 and len(theirs)>=2 and (m in theirs or theirs in m) for m in mine): hits.append(("partial",v))
            if any(kind=="exact" for kind,_ in hits): hits=[h for h in hits if h[0]=="exact"]
            names={v.get("tAtsNm","") for _,v in hits}
            if not hits:
                missing.append((s,area,signgu,"응답에 같은 이름 없음" if vals else "이 시군구 응답 0건"))
                continue
            status="name_exact" if hits[0][0]=="exact" and len(names)==1 else "review_required"
            for kind,v in hits:
                rows.append({"spot_id":s["spot_id"],"query_spot_name":s["tAtsNm"],"query_areaCd":area,"query_signguCd":signgu,"match_status":status,**v,"fill_source":"원본","collected_at":now()})
    rows.extend(fill_concentration(missing,region_all))
    save("01_concentration_region_all.csv",region_all,["query_areaCd","query_signguCd"])
    save("01_tour_concentration.csv",rows,["spot_id","query_spot_name","match_status"])

def fill_concentration(missing,region_all):
    """집중률이 없는 관광지를 같은 지역 관광지들의 날짜별 평균으로 채운다(추정값).
    1순위: 같은 시군구 평균 → 2순위: 같은 시도 평균. 둘 다 없으면 errors 로그에 남긴다.
    채운 행은 match_status가 estimated_*이고 fill_source에 근거가 적혀 있어 원본과 구분된다."""
    if not missing: return []
    allr=pd.DataFrame(region_all)
    if not allr.empty:
        allr["rate"]=pd.to_numeric(allr.get("cnctrRate"),errors="coerce")
        allr=allr.dropna(subset=["rate"])
    out=[]
    for s,area,signgu,why in missing:
        sub=pd.DataFrame(); level=""
        if not allr.empty:
            sub=allr[allr.query_signguCd==signgu]; level="signgu"
            if sub.empty:
                sub=allr[allr.query_areaCd==area]; level="area"
        if sub.empty:
            report("concentration",s["spot_id"],f"{why}, 같은 지역 데이터도 없어 채우지 못함({s['tAtsNm']})")
            continue
        first=lambda df,col: str(df[col].iloc[0]) if col in df and len(df) else ""   # 응답에 열이 없어도 멈추지 않게
        place=(first(sub,"signguNm") if level=="signgu" else first(sub,"areaNm")) or (signgu if level=="signgu" else area)
        n=sub["tAtsNm"].nunique() if "tAtsNm" in sub else len(sub)
        print(f"[concentration] {s['spot_id']} {s['tAtsNm']}: {why} → {place} 관광지 {n}곳 평균으로 채움")
        if "baseYmd" not in sub:
            report("concentration",s["spot_id"],f"{why}, 응답에 날짜(baseYmd)가 없어 채우지 못함"); continue
        for day,g in sub.groupby("baseYmd"):
            out.append({"spot_id":s["spot_id"],"query_spot_name":s["tAtsNm"],"query_areaCd":area,"query_signguCd":signgu,
                        "match_status":f"estimated_{level}_mean","baseYmd":day,"areaCd":first(g,"areaCd") or area,"areaNm":first(g,"areaNm"),
                        "signguCd":(first(g,"signguCd") or signgu) if level=="signgu" else "","signguNm":first(g,"signguNm") if level=="signgu" else "",
                        "tAtsNm":"","cnctrRate":round(g.rate.mean(),2),
                        "fill_source":f"추정: {place} 관광지 {g['tAtsNm'].nunique() if 'tAtsNm' in g else len(g)}곳 평균 ({why})","collected_at":now()})
    return out

def regional(start,end):
    # 기간을 월 단위로 쪼개 API 페이지를 순회한다.
    key("DATALAB_API_KEY","TOUR_API_KEY")
    cur=date.fromisoformat(start); last=date.fromisoformat(end); rows=[]
    if cur>last: raise ValueError("시작일이 종료일보다 늦음")
    while cur<=last:
        nxt=(cur.replace(day=28)+timedelta(days=4)).replace(day=1)
        stop=min(last,nxt-timedelta(days=1))
        try:
            vals=public_pages("DataLabService","metcoRegnVisitrDDList",{"startYmd":cur.strftime("%Y%m%d"),"endYmd":stop.strftime("%Y%m%d")},key("DATALAB_API_KEY","TOUR_API_KEY"),ttl=30*86400,rows=1000,max_pages=100)
            rows.extend({"query_start":str(cur),"query_end":str(stop),**v,"collected_at":now()} for v in vals)
        except RuntimeError as e: report("regional",cur,e)
        cur=stop+timedelta(days=1)
    save("10_regional_visitors.csv",rows,["query_start","query_end"])

# 네이버 검색어트렌드: 2026-07-31 이후 새로 받은 키는 네이버 클라우드(NCP) 'NAVER API HUB' 키만 됨.
# 예전 개발자센터(developers.naver.com) 키를 쓸 때만 .env에 NAVER_API_LEGACY=1 을 넣는다.
TREND_HUB_URL = "https://naverapihub.apigw.ntruss.com/search-trend/v1/search"
TREND_LEGACY_URL = "https://openapi.naver.com/v1/datalab/search"

def trend(limit,start,end):
    cid, secret = key("NAVER_CLIENT_ID"), key("NAVER_CLIENT_SECRET")
    if os.getenv("NAVER_API_LEGACY", "").strip() == "1":
        url = TREND_LEGACY_URL
        headers = {"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": secret}
    else:
        url = TREND_HUB_URL
        headers = {"X-NCP-APIGW-API-KEY-ID": cid, "X-NCP-APIGW-API-KEY": secret}
    rows=[]
    for s in master(limit).to_dict("records"):
        try:
            terms=list(dict.fromkeys(x for x in [s["spot"],s.get("found_title","")] if x))
            body={"startDate":start,"endDate":end,"timeUnit":"month","keywordGroups":[{"groupName":s["spot"],"keywords":terms}]}
            data=request_json(url,headers=headers,body=body,ttl=7*86400)
            for res in data.get("results",[]):
                rows.extend({"spot_id":s["spot_id"],"spot":s["spot"],"scale":"within_request_relative","query_start":start,"query_end":end,**v,"collected_at":now()} for v in res.get("data",[]))
        except RuntimeError as e: report("trend",s["spot_id"],e)
    save("11_search_trend.csv",rows,["spot_id","period","ratio"])

def nearby(limit,radius):
    """카카오 이용정책을 확인한 경우에만 저장하도록 별도 플래그 필요."""
    headers={"Authorization":"KakaoAK "+key("KAKAO_REST_API_KEY")}
    rows=[]
    for s in master(limit).to_dict("records"):
        for category in ("FD6","CE7","PK6","AD5","CT1","CS2","AT4"):
            try:
                # UI용 상위 15개만; 전체 POI 수집이 아님.
                data=request_json("https://dapi.kakao.com/v2/local/search/category.json",{"category_group_code":category,"x":s["lon"],"y":s["lat"],"radius":radius,"sort":"distance","size":15,"page":1},headers=headers,ttl=0)
                rows.extend({"spot_id":s["spot_id"],"query_category":category,"query_radius":radius,**v,"collected_at":now()} for v in data.get("documents",[]))
            except RuntimeError as e: report("nearby",s["spot_id"],e)
    save("12_nearby_places.csv",rows,["spot_id","place_name","category_group_code"])

CSV_SPECS = {
    "facility":("03_tour_facility_raw.csv","03_tour_facility_matches.csv","관광지명",2.0),
    "festival":("05_festival_raw.csv","05_festival.csv","축제명",3.0),
    "parking":("08_parking_raw.csv","08_parking.csv","주차장명",1.0),
    "toilet":("09_toilet_raw.csv","09_toilet.csv","화장실명",1.0),
}

# 전국 표준데이터 Open API (공공데이터포털 api.data.go.kr). 각 데이터 페이지에서 활용신청 필요.
# (API 주소, API 응답의 이름 필드) — 응답의 영문 필드를 기존 CSV와 같은 한글 컬럼명으로 바꿔 아래 매칭 코드를 그대로 사용.
STANDARD = "https://api.data.go.kr/openapi/"
STANDARD_API = {
    "facility":("tn_pubr_public_trrsrt_api","trrsrtNm"),
    "festival":("tn_pubr_public_cltur_fstvl_api","fstvlNm"),
    "parking":("tn_pubr_prkplce_info_api","prkplceNm"),
    "toilet":("tn_pubr_public_toilet_api","toiletNm"),
}
STANDARD_RENAME = {"latitude":"위도","longitude":"경도","rdnmadr":"소재지도로명주소","lnmadr":"소재지지번주소",
    "fstvlStartDate":"축제시작일자","fstvlEndDate":"축제종료일자","opar":"개최장소"}

def standard_download(task):
    """표준데이터 전체를 API로 페이지 순회해 받아 1_원본/추가수집_입력/*_raw.csv로 저장. 응답은 30일 캐시."""
    file,_,name,_=CSV_SPECS[task]
    path,name_field=STANDARD_API[task]
    api_key=key("STANDARD_API_KEY","TOUR_API_KEY")
    rows=[]
    for page in range(1,201):
        data=request_json(STANDARD+path,{"pageNo":page,"numOfRows":1000,"type":"json"},secret_key=api_key,ttl=30*86400)
        batch,total=items(data)
        rows.extend(batch)
        if not batch or len(rows)>=total: break
    else:
        raise RuntimeError(f"{task} 페이지 한도 도달")
    if not rows: raise RuntimeError(f"{task} API 응답 0건: 활용신청·승인 상태 확인")
    d=pd.DataFrame(rows).rename(columns={name_field:name,**STANDARD_RENAME})
    d.to_csv(IN/file,index=False,encoding="utf-8-sig")
    print(f"{task} API 수집 {len(d)}행 → 1_원본/추가수집_입력/{file}")
    return d.astype(str).replace({"nan":"","None":""})

def csv_import(task,limit):
    file,out,name,rad=CSV_SPECS[task]
    try:
        data=standard_download(task)
    except RuntimeError as e:
        # API 실패 시, 예전에 받아 둔 파일이 있으면 그것으로 계속 진행
        if not (IN/file).exists(): raise
        report(task,"-",f"API 실패로 기존 1_원본/추가수집_입력/{file} 사용: {e}")
        data=read_csv(IN/file)
    # 공공 CSV 컬럼명의 공백 제거. 좌표 없는 행은 주소 변환 후 재실행.
    data.columns=[c.strip().replace(" ","") for c in data.columns]
    if name not in data.columns:
        raise RuntimeError(f"{file}에 {name} 컬럼 없음")
    latcol=next((c for c in ("위도","WGS84위도","latitude","lat") if c in data),None)
    loncol=next((c for c in ("경도","WGS84경도","longitude","lon") if c in data),None)
    if not latcol or not loncol:
        # 좌표가 없는 데이터(예: 2025년 이후 공중화장실)는 주소의 시군구·도로명으로 연결
        return address_match(task,data,name,out,limit)
    valid=[]
    missing=[]
    for i,v in enumerate(data.to_dict("records")):
        try:
            lat,lon=float(v[latcol]),float(v[loncol])
            if not (33<=lat<=39 and 124<=lon<=132): raise ValueError()
            valid.append((i,lat,lon,v))
        except (ValueError,TypeError):
            missing.append({"source_row":i+2,"name":v.get(name,""),"address":v.get("소재지도로명주소","")})
    if missing: save(task+"_missing_coordinates.csv",missing)
    rows=[]
    for s in master(limit).to_dict("records"):
        slat,slon=float(s["lat"]),float(s["lon"])
        for i,lat,lon,v in valid:
            # 대략적인 사각 범위로 우선 걸러 거리 계산 횟수 절약
            if abs(lat-slat)>rad/100 or abs(lon-slon)>rad/75: continue
            dist=haversine(slat,slon,lat,lon)
            if dist>rad: continue
            if task=="facility" and normal(v[name]) not in {normal(s["spot"]),normal(s.get("found_title",""))}: continue
            rows.append({"spot_id":s["spot_id"],"spot":s["spot"],"source_row":i+2,"distance_km":round(dist,3),"match_status":"review_required" if task=="facility" else "nearby_not_same_place","collected_at":now(),**v})
    save(out,rows,["spot_id","distance_km",name,"match_status"])

SIDO_ALIASES=[("서울","서울"),("부산","부산"),("대구","대구"),("인천","인천"),("대전","대전"),("울산","울산"),("세종","세종"),
    ("경기","경기"),("강원","강원"),("충청북","충북"),("충북","충북"),("충청남","충남"),("충남","충남"),("전북","전북"),("전라북","전북"),
    ("전남광주","전남광주"),("전라남","전남광주"),("전남","전남광주"),("광주","전남광주"),("경상북","경북"),("경북","경북"),
    ("경상남","경남"),("경남","경남"),("제주","제주")]

def district(address):
    """주소에서 (시도, 시군구, 도로명) 추출. 예: '울산광역시 울주군 서생면 간절곶1길 39-2' → ('울산','울주군','간절곶1길')"""
    parts=str(address).split()
    if len(parts)<2: return None,None,None
    sido=next((short for prefix,short in SIDO_ALIASES if parts[0].startswith(prefix)),None)
    sgg=parts[1]
    road=next((p for p in parts[2:] if re.search(r"(로|길)\d*(번길)?$",p)),None)
    return sido,sgg,road

def spot_addresses():
    """관광지별 주소: 매칭된 곳은 TourAPI 주소, 아니면 집중률 코드표의 가장 가까운 장소 주소."""
    addr={}
    if (IN/"concentration_codes.csv").exists():
        cc=read_csv(IN/"concentration_codes.csv")
        if "code_note" in cc:
            for r in cc.to_dict("records"):
                note=r.get("code_note","")
                addr[r["spot_id"]]=note.split(" / ",1)[1] if " / " in note else note
    if (OUT/"00_spot_mapping.csv").exists():
        for r in read_csv(OUT/"00_spot_mapping.csv").to_dict("records"):
            if r.get("address"): addr[r["spot_id"]]=r["address"]
    return addr

def address_match(task,data,name,out,limit):
    """좌표 없는 표준데이터를 같은 시군구 안에서 ①이름에 관광지명 포함 ②같은 도로명 으로 연결.
    주변 장소 후보일 뿐 관광지 자체 시설로 단정하지 않는다."""
    addrcols=[c for c in ("소재지도로명주소","소재지지번주소") if c in data]
    if not addrcols: raise RuntimeError(f"{task}: 좌표·주소 컬럼이 모두 없음")
    index={}
    for i,v in enumerate(data.to_dict("records")):
        keys=set()
        for col in addrcols:
            sido,sgg,road=district(v[col])
            if sido and sgg: keys.add((sido,sgg,road))
        for sido,sgg,road in keys:
            index.setdefault((sido,sgg),[]).append((i,road,v))
    addrs=spot_addresses()
    names={}
    if (IN/"concentration_codes.csv").exists():
        for r in read_csv(IN/"concentration_codes.csv").to_dict("records"):
            names[r["spot_id"]]=[n for n in r.get("alt_names","").split("|") if n]
    rows=[]; no_addr=0
    for s in master(limit).to_dict("records"):
        sido,sgg,road=district(addrs.get(s["spot_id"],""))
        if not (sido and sgg):
            no_addr+=1; continue
        mine={normal(n) for n in [s["spot"],s.get("found_title",""),*names.get(s["spot_id"],[])] if len(normal(n))>=2}
        seen=set()
        for i,troad,v in index.get((sido,sgg),[]):
            if i in seen: continue
            basis="name" if any(m in normal(v.get(name,"")) for m in mine) else "same_road" if road and troad==road else None
            if not basis: continue
            seen.add(i)
            rows.append({"spot_id":s["spot_id"],"spot":s["spot"],"source_row":i+2,"spot_address":addrs.get(s["spot_id"],""),
                "match_basis":basis,"match_status":"nearby_not_same_place","collected_at":now(),**v})
    if no_addr: report(task,"-",f"주소를 모르는 관광지 {no_addr}곳은 연결 생략")
    print(f"{task}: 좌표가 없어 주소(시군구, 도로명)로 연결, 관광지 {len({r['spot_id'] for r in rows})}곳")
    save(out,rows,["spot_id","match_basis",name,"match_status"])

def festival_api(limit,start,end):
    # CSV가 없을 때 사용하는 선택 기능. 모든 행사 조회 후 좌표로 매칭.
    vals=public_pages("KorService2","searchFestival2",{"eventStartDate":start.replace("-",""),"eventEndDate":end.replace("-","")},key("TOUR_API_KEY"),ttl=86400)
    rows=[]
    for s in master(limit).to_dict("records"):
        for v in vals:
            try: km=haversine(s["lat"],s["lon"],v["mapy"],v["mapx"])
            except (KeyError,TypeError,ValueError): continue
            if km<=3: rows.append({"spot_id":s["spot_id"],"distance_km":round(km,3),"match_status":"nearby_not_same_place",**v,"collected_at":now()})
    save("05_festival_api.csv",rows,["spot_id","distance_km","title"])

# 문서의 "추가 수집 항목": 운영시간·휴무·입장료·주차·체험.
# detailIntro2 필드 이름이 관광지 유형(12 관광지, 14 문화시설, 28 레포츠 등)마다 달라 후보를 순서대로 확인.
KEY_DETAIL_FIELDS={
    "운영시간":["usetime","usetimeculture","usetimeleports","usetimefestival","opentime","opentimefood"],
    "휴무일":["restdate","restdateculture","restdateleports","restdateshopping","restdatefood"],
    "입장료":["usefee","usefeeleports"],
    "주차":["parking","parkingculture","parkingleports","parkingshopping","parkingfood","parkingfee","parkingfeeleports"],
    "체험":["expguide","expagerange"],
}

def add_key_details(base):
    """tour_detailIntro2_* 컬럼에서 핵심 항목을 골라 한글 컬럼으로 추가. 정보 없으면 빈칸(NULL)."""
    for label,fields in KEY_DETAIL_FIELDS.items():
        cols=[f"tour_detailIntro2_{f}" for f in fields if f"tour_detailIntro2_{f}" in base]
        if not cols:
            base[label]=""
            continue
        vals=base[cols].fillna("").astype(str).apply(lambda r: next((v.strip() for v in r if v.strip()),""),axis=1)
        base[label]=vals
    if "tour_detailInfo2_json" in base:
        def fee_from_info(raw):
            try: info=json.loads(raw) if raw else []
            except ValueError: return ""
            for obj in info:
                name=str(obj.get("infoname","")).replace(" ","")
                if any(w in name for w in ("입장료","이용요금","관람료")): return str(obj.get("infotext","")).strip()
            return ""
        extra=base["tour_detailInfo2_json"].fillna("").map(fee_from_info)
        base["입장료"]=base["입장료"].where(base["입장료"]!="",extra)
    return base

def merge():
    # 정적 상세정보만 1:1로 결합. 일별 예보/시설/관심도 등 1:N은 별도 CSV 유지.
    base=master()
    mapping=OUT/"00_spot_mapping.csv"
    if mapping.exists():
        m=read_csv(mapping)
        if m.spot_id.duplicated().any(): raise RuntimeError("매핑 테이블 spot_id 중복")
        m=m[["spot_id","content_id","content_type_id","match_status","address"]]
        base=base.merge(m,on="spot_id",how="left",validate="one_to_one")
    for filename,prefix in [("02_tour_detail.csv","tour"),("06_accessibility.csv","access"),("07_pet_travel.csv","pet")]:
        p=OUT/filename
        if not p.exists(): continue
        d=read_csv(p)
        if d.spot_id.duplicated().any(): raise RuntimeError(f"{filename} spot_id 중복")
        # 중복되는 식별자 및 이름 컬럼은 제외
        d=d.drop(columns=[c for c in ("content_id","spot") if c in d])
        d=d.rename(columns={c:prefix+"_"+c for c in d if c!="spot_id"})
        base=base.merge(d,on="spot_id",how="left",validate="one_to_one")
    base=add_key_details(base)
    if len(base)!=len(master()): raise AssertionError("마스터 관광지 수 변경")
    base.to_csv(OUT/"tour_details_merged.csv",index=False,encoding="utf-8-sig")
    # RAG 보완본에는 확인된 응답의 원문 JSON을 출처와 날짜를 붙여 추가.
    # 응답 없는 항목은 삽입하지 않음. 실시간 예보 및 1:N 주변시설은 별도 조회.
    rag=read_csv(IN/"rag_documents.csv")
    if rag.spot_id.duplicated().any(): raise RuntimeError("RAG spot_id 중복")
    joined=rag.merge(base,on="spot_id",how="left",validate="one_to_one",suffixes=("","_meta"))
    sources=[("tour","detailCommon2","https://www.data.go.kr/data/15101578/openapi.do"),
             ("tour","detailIntro2","https://www.data.go.kr/data/15101578/openapi.do"),
             ("tour","detailInfo2","https://www.data.go.kr/data/15101578/openapi.do"),
             ("access","detailWithTour2","https://www.data.go.kr/data/15101897/openapi.do"),
             ("pet","detailPetTour2","https://www.data.go.kr/data/15135102/openapi.do")]
    docs=[]
    for s in joined.fillna("").to_dict("records"):
        doc=s["document"]
        for prefix,op,url in sources:
            if s.get(prefix+"_"+op+"_status")=="ok":
                raw=json.loads(s[prefix+"_"+op+"_json"])
                # 내용 필드만 보존, 빈값 제외
                clean=[{k:v for k,v in obj.items() if v not in ("",None)} for obj in raw]
                doc+=f"\n[추가 공공데이터 · {op} · 수집 {s.get(prefix+'_collected_at','')} · 출처 {url}]\n"+json.dumps(clean,ensure_ascii=False)
        docs.append({"spot_id":s["spot_id"],"spot":s["spot"],"region":s["region"],"document":doc})
    save("rag_documents_v2.csv",docs)
    pd.DataFrame(docs).merge(base[["spot_id","theme_keywords"]],on="spot_id",validate="one_to_one")[["spot","region","theme_keywords","document"]].to_excel(OUT/"RAG_문서_v2.xlsx",sheet_name="rag_문서",index=False)
    print("병합 완료: tour_details_merged.csv / RAG_문서_v2.xlsx")

def validate():
    ids=set(master().spot_id)
    result=[]
    for p in sorted(OUT.glob("*.csv")):
        if p.name=="validation.csv" or p.name.startswith("errors_"): continue
        try:
            d=read_csv(p)
            idcol="spot_id" if "spot_id" in d else "query_spot_id" if "query_spot_id" in d else None
            known=set(d[idcol]) if idcol else set()
            counts=d["status"].value_counts().to_dict() if "status" in d else d["match_status"].value_counts().to_dict() if "match_status" in d else {}
            result.append({"file":p.name,"rows":len(d),"unique_spots":len(known),"unknown_spot_ids":len(known-ids),"coverage_pct":round(len(known&ids)/len(ids)*100,1) if idcol else "", "status_counts":json.dumps(counts,ensure_ascii=False),"exact_duplicate_rows":int(d.duplicated().sum())})
        except (pd.errors.EmptyDataError,ValueError) as e: report("validate",p.name,e)
    save("validation.csv",result)
    print("coverage는 파일에 등장하는 관광지 비율이며 성공률은 status_counts를 확인하세요.")

def main(default_task=None):
    global BUDGET,REFRESH
    parser=argparse.ArgumentParser(description="기존 관광지 추가데이터 수집")
    tasks=["prepare","detail","facility","weather","festival","festival_api","accessibility","pet","parking","toilet","concentration","regional","trend","nearby","merge","validate"]
    if default_task is None: parser.add_argument("task",choices=tasks)
    parser.add_argument("--limit",type=int,default=None,help="관광지 소량 테스트, 생략 시 전체")
    parser.add_argument("--budget",type=int,default=100,help="실제 HTTP 요청 최대 횟수")
    parser.add_argument("--refresh",action="store_true",help="캐시 무시")
    parser.add_argument("--online",action="store_true",help="prepare에서 미매칭 관광지 키워드 검색")
    parser.add_argument("--start",default="2021-01-01")
    parser.add_argument("--end",default="2025-12-31")
    parser.add_argument("--radius",type=int,default=1000)
    parser.add_argument("--allow-nearby-save",action="store_true",help="카카오 이용정책 확인 후 결과 저장 허용")
    a=parser.parse_args()
    task=default_task or a.task
    if a.limit is not None and a.limit<1: parser.error("--limit은 양수")
    if a.budget<1: parser.error("--budget은 양수")
    if not 1<=a.radius<=20000: parser.error("--radius는 1~20000m")
    BUDGET=a.budget;REFRESH=a.refresh
    try:
        if task=="prepare": prepare(a.limit,a.online)
        elif task in CSV_SPECS: csv_import(task,a.limit)
        elif task=="regional": regional(a.start,a.end)
        elif task=="trend": trend(a.limit,a.start,a.end)
        elif task=="festival_api": festival_api(a.limit,a.start,a.end)
        elif task=="nearby":
            if not a.allow_nearby_save: raise RuntimeError("카카오 이용정책 확인 후 --allow-nearby-save 옵션 사용")
            nearby(a.limit,a.radius)
        elif task in ("merge","validate"): globals()[task]()
        elif task=="detail": details(a.limit)   # 함수 이름은 details
        else: globals()[task](a.limit)
    except (RuntimeError,FileNotFoundError,ValueError,KeyError,pd.errors.EmptyDataError) as e:
        report(task,"-",e)
    finally:
        if ERRORS:
            # 실행별 별도 로그 보존
            save("오류로그/errors_"+datetime.now(KST).strftime("%Y%m%d_%H%M%S_%f")+".csv",ERRORS)
        print(f"실제 HTTP 호출: {CALLS}; 오류/경고: {len(ERRORS)}")
        print_usage()
    return 1 if ERRORS else 0

if __name__=="__main__":
    raise SystemExit(main())
