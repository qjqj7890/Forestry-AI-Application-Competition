import pandas as pd
import numpy as np
import statsmodels.api as sm
from itertools import combinations

# === 데이터 로드 ===
df = pd.read_csv('로드킬2.5_도로폭서식지피복도교통량결합_최종2.csv', encoding='utf-8-sig')

exclude_cols = ['교통량_노선', '구간', '발생건수', '위도', '경도', '교통량_구간명']
feature_cols = [c for c in df.columns if c not in exclude_cols]
X = df[feature_cols]
y = df['발생건수']

print(f"데이터: {len(df)}행, 피처 {len(feature_cols)}개")
print(f"피처: {feature_cols}\n")

# === 1. 전체 피처 다중선형회귀 (Full Model) ===
X_const = sm.add_constant(X)
full_model = sm.OLS(y, X_const).fit()
print("=" * 60)
print("1. Full Model 요약")
print("=" * 60)
print(full_model.summary())

# === 2. AIC / BIC / Mallows' Cp 계산 ===
n = len(y)
p_full = len(feature_cols)
mse_full = full_model.mse_resid  # MSE of full model (for Cp)

print("\n" + "=" * 60)
print("2. 변수별 유의성 (p-value 기준)")
print("=" * 60)
pvals = full_model.pvalues.drop('const').sort_values()
for name, pv in pvals.items():
    sig = "***" if pv < 0.001 else "**" if pv < 0.01 else "*" if pv < 0.05 else "." if pv < 0.1 else ""
    print(f"  {name:25s}  p={pv:.4f}  {sig}")

# === 3. 단계적 모델 비교 (Best Subset 근사) ===
print("\n" + "=" * 60)
print("3. 변수 개수별 최적 모델 (AIC/BIC/Cp)")
print("=" * 60)
print(f"{'k':>3s}  {'AIC':>10s}  {'BIC':>10s}  {'Cp':>10s}  {'R²adj':>8s}  피처")

results = []

for k in range(1, min(len(feature_cols) + 1, 10)):
    best_aic = np.inf
    best_combo = None
    best_model = None

    combos = list(combinations(feature_cols, k))
    if len(combos) > 3000:
        np.random.seed(42)
        idx = np.random.choice(len(combos), 3000, replace=False)
        combos = [combos[i] for i in idx]

    for combo in combos:
        Xi = sm.add_constant(df[list(combo)])
        model = sm.OLS(y, Xi).fit()
        if model.aic < best_aic:
            best_aic = model.aic
            best_combo = combo
            best_model = model

    p_sub = k + 1
    sse = best_model.ssr
    cp = sse / mse_full - n + 2 * p_sub

    results.append({
        'k': k,
        'aic': best_model.aic,
        'bic': best_model.bic,
        'cp': cp,
        'r2_adj': best_model.rsquared_adj,
        'features': best_combo,
        'model': best_model
    })

    feat_str = ', '.join(best_combo)
    if len(feat_str) > 60:
        feat_str = feat_str[:57] + '...'
    print(f"{k:3d}  {best_model.aic:10.1f}  {best_model.bic:10.1f}  {cp:10.1f}  {best_model.rsquared_adj:8.3f}  {feat_str}")

# Full model
p_sub_full = p_full + 1
cp_full = full_model.ssr / mse_full - n + 2 * p_sub_full
results.append({
    'k': p_full, 'aic': full_model.aic, 'bic': full_model.bic,
    'cp': cp_full, 'r2_adj': full_model.rsquared_adj,
    'features': tuple(feature_cols), 'model': full_model
})
print(f"{p_full:3d}  {full_model.aic:10.1f}  {full_model.bic:10.1f}  {cp_full:10.1f}  {full_model.rsquared_adj:8.3f}  (Full)")

# === 4. 최적 모델 추천 ===
best_aic_model = min(results, key=lambda x: x['aic'])
best_bic_model = min(results, key=lambda x: x['bic'])
best_cp_model = min(results, key=lambda x: abs(x['cp'] - x['k'] - 1))

print("\n" + "=" * 60)
print("4. 최적 모델 추천")
print("=" * 60)
print(f"  AIC 최소: k={best_aic_model['k']}, AIC={best_aic_model['aic']:.1f}")
print(f"    → {best_aic_model['features']}")
print(f"  BIC 최소: k={best_bic_model['k']}, BIC={best_bic_model['bic']:.1f}")
print(f"    → {best_bic_model['features']}")
print(f"  Cp≈p+1:   k={best_cp_model['k']}, Cp={best_cp_model['cp']:.1f}")
print(f"    → {best_cp_model['features']}")

# === 5. BIC 최적 모델 상세 ===
print("\n" + "=" * 60)
print("5. BIC 최적 모델 상세")
print("=" * 60)
print(best_bic_model['model'].summary())
