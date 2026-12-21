from flask import Flask, render_template, request, jsonify
from elasticsearch_load import  query_engineK

app  = Flask(__name__)

from realtime_routes import realtime_bp   # (추가) 실시간 정보 주소 /api/realtime/... 등록
app.register_blueprint(realtime_bp)

@app.route('/')
def  index():
    return  render_template('index.html')

@app.route('/form_save',methods=["post"])
def  form():
    content = request.form['content']
    print("==> content:(1)", content)
    result, sources = query_engineK(content)
    
    return  render_template('index.html', 
                            result=result,
                            sources=sources,
                            Question =  content )

@app.route('/api/search', methods=['POST'])   # (추가) React 화면(8_react)용: 같은 검색 결과를 JSON 으로 돌려줌
def  api_search():
    content = (request.get_json() or {}).get('content', '')
    result, sources = query_engineK(content)
    return  jsonify(result=result, sources=sources)

if __name__ == '__main__':
    app.run(debug = True)