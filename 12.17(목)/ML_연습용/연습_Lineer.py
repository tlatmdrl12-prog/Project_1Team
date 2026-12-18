# 연습_Lineer.py — 선형 회귀: 가장 기본 흐름 익히기
import pandas as pd
from 공통 import load_data, evaluate_reg, X_COLS
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression

train, test, predict = load_data()

X_train, y_train = train[___], train[___]    # 힌트 칸 목록 / 정답 칸 이름
X_test, y_test = test[X_COLS], test["score"]

model = make_pipeline(StandardScaler(), ___())   # 선형 회귀 모델

model.___(X_train, y_train)                      # 공부하기
pred = model.___(X_test)                         # 시험 보기

print(evaluate_reg(___, ___))                    # (진짜, 예측) 순서

coef = pd.Series(model[-1].coef_, index=X_COLS).sort_values()
print(coef.round(2))

# [생각해보기]
# - 계수가 가장 큰 힌트와 가장 작은(음수) 힌트는? 말이 되는 결과일까?
# - StandardScaler 를 빼면 계수 크기를 서로 비교해도 될까?
