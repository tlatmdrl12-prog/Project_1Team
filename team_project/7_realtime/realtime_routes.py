# ============================================================================
#  realtime_routes.py — Flask Blueprint (5_RAG/App.py 에 등록해서 사용)
# ============================================================================
#  GET /api/realtime/<spot>                       지금 날씨·3일 예보·미세먼지·집중률·근처 축제
#  GET /api/realtime/forecast/<spot>?days=10      단기+중기 합친 일별 예보 (최대 10일)
#  GET /api/realtime/adjust?spots=경복궁,해운대&date=YYYYMMDD&prefer=quiet|festival
#                                                 실시간 보정 점수와 사유
#  GET /api/realtime/news/<spot>                  네이버 최근 뉴스 (12/19, .env NEWS_REALTIME=on 일 때만)
#  <spot> 은 spot_id(숫자) 또는 관광지명.
#  API 가 실패해도 500 오류 대신 빈 값(None)과 메시지를 돌려줌.
# ============================================================================
from flask import Blueprint, jsonify, request

import realtime_api as ra
import score_adjust as sa
import news_naver                               # (12/19 추가) 네이버 뉴스

realtime_bp = Blueprint("realtime", __name__, url_prefix="/api/realtime")


def _json(data, status=200):
    resp = jsonify(data)
    resp.status_code = status
    return resp


@realtime_bp.route("/adjust")
def adjust():
    spots = [s for s in request.args.get("spots", "").split(",") if s.strip()]
    if not spots:
        return _json({"error": "spots=관광지1,관광지2 를 넣어 주세요"}, 400)
    prefer = request.args.get("prefer") or None
    if prefer not in (None, "quiet", "festival"):
        return _json({"error": "prefer 는 quiet 또는 festival"}, 400)
    try:
        return _json(sa.adjust_spots(spots, request.args.get("date"), prefer))
    except Exception as e:                      # 어떤 경우에도 앱은 계속
        return _json({"error": "실시간 보정 실패", "detail": type(e).__name__}, 200)


@realtime_bp.route("/forecast/<spot>")
def forecast(spot):
    s = ra.find_spot(spot)
    if s is None:
        return _json({"error": "관광지를 찾지 못함", "query": spot}, 404)
    try:
        days = max(0, min(10, int(request.args.get("days", 10))))
    except ValueError:
        days = 10
    try:
        fc = ra.get_daily_forecast(s, days)
    except Exception:
        fc = None
    return _json({"spot_id": int(s["spot_id"]), "spot": s["spot"], "days": days,
                  "forecast": fc, "message": None if fc else "날씨 정보 없음"})


@realtime_bp.route("/news/<spot>")             # (12/19 추가) 꺼져 있으면 enabled=False 만 돌려줌
def news(spot):
    try:
        return _json(news_naver.get_news(spot))
    except Exception as e:
        return _json({"enabled": True, "spot": spot, "articles": [],
                      "message": "뉴스 오류 (" + type(e).__name__ + ")"})


@realtime_bp.route("/<spot>")
def realtime(spot):
    s = ra.find_spot(spot)
    if s is None:
        return _json({"error": "관광지를 찾지 못함", "query": spot}, 404)
    try:
        return _json(ra.spot_realtime(s, days=3))
    except Exception as e:
        return _json({"spot_id": int(s["spot_id"]), "spot": s["spot"], "error": "실시간 정보 없음",
                      "detail": type(e).__name__})
