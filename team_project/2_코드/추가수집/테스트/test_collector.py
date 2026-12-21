import unittest
from unittest.mock import patch
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import collector as c
import pandas as pd

class OfflineTests(unittest.TestCase):
    def test_grid_seoul(self):
        self.assertEqual(c.grid(37.5665,126.9780),(60,127))
    def test_distance(self):
        self.assertAlmostEqual(c.haversine(37,127,37,127),0)
        self.assertGreater(c.haversine(37,127,38,127),100)
    def test_match(self):
        s={"spot":"주왕산","found_title":"주왕산","lat":"36.4","lon":"129.1"}
        good={"title":"주왕산","mapy":"36.4","mapx":"129.1","contentid":"1"}
        bad={"title":"주왕산","mapy":"35","mapx":"127","contentid":"2"}
        self.assertEqual(c.match_candidates(s,[good,bad])[2],"matched")
        self.assertEqual(c.match_candidates(s,[good,{**good,"contentid":"3"}])[2],"ambiguous")
    def test_items(self):
        self.assertEqual(c.items({"response":{"body":{"items":{"item":{"a":1}},"totalCount":1}}}),([{"a":1}],1))
        self.assertEqual(c.items({"response":{"body":{"items":"","totalCount":0}}}),([],0))
    def test_paging(self):
        data=lambda item:{"response":{"body":{"items":{"item":item},"totalCount":2}}}
        with patch.object(c,"request_json",side_effect=[data([{"id":1}]),data([{"id":2}])]) as req:
            self.assertEqual(len(c.public_pages("test","test",{},"fake",rows=1)),2)
            self.assertEqual(req.call_count,2)
    def test_master(self):
        self.assertEqual(len(c.master()),297)
        self.assertEqual(c.master().spot_id.nunique(),297)
    def test_output(self):
        mapping=c.read_csv(c.OUT/"00_spot_mapping.csv")
        self.assertEqual(len(mapping),297)
        self.assertEqual(mapping.spot_id.nunique(),297)
        self.assertEqual(len(c.read_csv(c.OUT/"rag_documents_v2.csv")),297)

    def test_weather_daily(self):
        rows=[{"spot_id":"1","fcstDate":"20261217","fcstTime":t,"category":c,"fcstValue":v,"collected_at":"x"}
              for t,c,v in [("0600","TMP","-2"),("1500","TMP","5"),("0600","POP","30"),("1500","POP","70"),("1500","PTY","1"),("1500","SKY","4")]]
        d=c.weather_daily(rows)[0]
        self.assertEqual((d["min_temp"],d["max_temp"],d["max_rain_prob"],d["rain_expected"],d["sky"]),(-2,5,70,"Y","흐림"))
        self.assertEqual(c.weather_daily([]),[])
    def test_key_details(self):
        import pandas as pd, json
        base=pd.DataFrame({"spot_id":["1","2"],"tour_detailIntro2_usetime":["09:00~18:00",""],
            "tour_detailIntro2_usetimeculture":["","10:00~17:00"],
            "tour_detailInfo2_json":[json.dumps([{"infoname":"입 장 료","infotext":"무료"}],ensure_ascii=False),""]})
        r=c.add_key_details(base)
        self.assertEqual(list(r["운영시간"]),["09:00~18:00","10:00~17:00"])
        self.assertEqual(list(r["입장료"]),["무료",""])
        self.assertEqual(list(r["체험"]),["",""])

    def test_standard_api_columns(self):
        import os
        os.environ.setdefault("STANDARD_API_KEY","fake")
        resp={"response":{"header":{"resultCode":"00"},"body":{"items":[{"trrsrtNm":"가","latitude":"37.5","longitude":"127"}],"totalCount":"1"}}}
        with patch.object(c,"request_json",return_value=resp), patch.object(pd.DataFrame,"to_csv"):
            d=c.standard_download("facility")
        self.assertEqual(list(d.columns),["관광지명","위도","경도"])

    def test_concentration_name_match(self):
        import os
        os.environ.setdefault("CONCENTRATION_API_KEY","fake")
        codes=pd.DataFrame({"spot_id":["1","2"],"tAtsNm":["N서울타워","없는곳"],"areaCd":["11","11"],"signguCd":["11170","11170"],"alt_names":["남산서울타워",""]})
        fake=lambda *a,**k:[{"tAtsNm":"남산서울타워","baseYmd":"20261217","cnctrRate":"50"}]
        saved={}
        with patch.object(c,"read_csv",return_value=codes), patch.object(c,"public_pages",side_effect=fake), \
             patch.object(c,"save",side_effect=lambda name,rows,cols=None: saved.setdefault(name,rows)):
            c.concentration(None)
        rows=saved["01_tour_concentration.csv"]
        # 이름이 없는 곳(2번)은 같은 시군구 평균으로 채워지고 추정값으로 표시된다
        self.assertEqual([(r["spot_id"],r["match_status"]) for r in rows],[("1","name_exact"),("2","estimated_signgu_mean")])
        self.assertTrue(rows[1]["fill_source"].startswith("추정"))

    def test_match_partial_name(self):
        s={"spot":"순천만습지","found_title":"","lat":"34.88","lon":"127.51"}
        one={"title":"순천만습지(순천만자연생태공원)","contentid":"9","mapy":"34.882","mapx":"127.511"}
        far={"title":"순천만습지 주차장","contentid":"8","mapy":"34.95","mapx":"127.60"}
        self.assertEqual(c.match_candidates(s,[one,far])[2],"matched")
        near2={"title":"순천만습지 갈대길","contentid":"7","mapy":"34.881","mapx":"127.51"}
        self.assertEqual(c.match_candidates(s,[one,far,near2])[2],"unmatched")   # 가까운 후보가 둘이면 연결 안 함
    def test_district(self):
        self.assertEqual(c.district("울산광역시 울주군 서생면 간절곶1길 39-2"),("울산","울주군","간절곶1길"))
        self.assertEqual(c.district("전라남도 신안군 흑산면")[:2],("전남광주","신안군"))

if __name__=="__main__": unittest.main()
