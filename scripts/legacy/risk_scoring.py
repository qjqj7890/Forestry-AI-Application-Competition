import pandas as pd
import numpy as np
from xgboost import XGBRegressor
from sklearn.model_selection import KFold
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
import warnings
warnings.filterwarnings('ignore')

# === 데이터 로드 ===
df = pd.read_csv('로드킬2.5_최종4.csv', encoding='utf-8-sig')
print(f"전체 데이터: {len(df)}행")

# === 피처/타겟 정의 ===
exclude_cols = ['교통량_노선', '구간', '발생건수', '위도', '경도']
feature_cols = [c for c in df.columns if c not in exclude_cols]
X = df[feature_cols].values
y = df['발생건수'].values
print(f"피처 {len(feature_cols)}개: {feature_cols}")

# === 5-Fold CV ===
kf = KFold(n_splits=5, shuffle=True, random_state=42)
cv_preds = np.zeros(len(y))
fold_scores = []

for fold, (train_idx, val_idx) in enumerate(kf.split(X)):
    model = XGBRegressor(
        n_estimators=200,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        reg_alpha=1.0,
        reg_lambda=2.0,
        random_state=42,
        verbosity=0
    )
    model.fit(X[train_idx], y[train_idx],
              eval_set=[(X[val_idx], y[val_idx])],
              verbose=False)
    preds = model.predict(X[val_idx])
    cv_preds[val_idx] = preds
    rmse = np.sqrt(mean_squared_error(y[val_idx], preds))
    r2 = r2_score(y[val_idx], preds)
    fold_scores.append((rmse, r2))
    print(f"  Fold {fold+1}: RMSE={rmse:.2f}, R²={r2:.3f}")

print(f"\n[CV 평균] RMSE={np.mean([s[0] for s in fold_scores]):.2f}, "
      f"R²={np.mean([s[1] for s in fold_scores]):.3f}")
print(f"[CV 전체] MAE={mean_absolute_error(y, cv_preds):.2f}")

# === 최종 모델 (전체 데이터) ===
final_model = XGBRegressor(
    n_estimators=200,
    max_depth=4,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    reg_alpha=1.0,
    reg_lambda=2.0,
    random_state=42,
    verbosity=0
)
final_model.fit(X, y, verbose=False)
risk_scores = final_model.predict(X)

# === Feature Importance ===
print("\n=== Feature Importance (gain) ===")
imp = final_model.get_booster().get_score(importance_type='gain')
imp_sorted = sorted(imp.items(), key=lambda x: x[1], reverse=True)
for fname, score in imp_sorted:
    idx = int(fname.replace('f', ''))
    print(f"  {feature_cols[idx]:20s}  {score:.1f}")

# === 위험도 점수 정규화 (0~100) ===
score_min, score_max = risk_scores.min(), risk_scores.max()
df['위험도_raw'] = risk_scores
df['위험도_점수'] = ((risk_scores - score_min) / (score_max - score_min) * 100).round(1)

# === 위험 등급 ===
df['위험등급'] = pd.cut(df['위험도_점수'],
                      bins=[0, 25, 50, 75, 100],
                      labels=['낮음', '보통', '높음', '매우높음'],
                      include_lowest=True)

# === 결과 저장 ===
out = df.drop(columns=['위험도_raw']).sort_values('위험도_점수', ascending=False)
out.to_csv('로드킬_위험도_스코어.csv', index=False, encoding='utf-8-sig')

print(f"\n=== 위험등급 분포 ===")
print(df['위험등급'].value_counts().sort_index().to_string())

print(f"\n=== 위험도 상위 15개 구간 ===")
top = out.head(15)
for _, r in top.iterrows():
    print(f"  {r['교통량_노선']:12s} {r['구간']:12s} 발생={r['발생건수']:5.1f}  점수={r['위험도_점수']:5.1f}  {r['위험등급']}")

print(f"\n저장: 로드킬_위험도_스코어.csv ({len(out)}행)")
