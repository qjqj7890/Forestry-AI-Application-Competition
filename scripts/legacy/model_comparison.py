import pandas as pd
import numpy as np
from sklearn.model_selection import KFold
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
import warnings
warnings.filterwarnings('ignore')

df = pd.read_csv('로드킬2.5_최종4.csv', encoding='utf-8-sig')
exclude_cols = ['교통량_노선', '구간', '발생건수', '위도', '경도']
feature_cols = [c for c in df.columns if c not in exclude_cols]
X = df[feature_cols].values
y = df['발생건수'].values
print(f"데이터: {len(df)}행, 피처 {len(feature_cols)}개\n")

models = {
    'RandomForest': RandomForestRegressor(
        n_estimators=200, max_depth=4, min_samples_leaf=5,
        random_state=42, n_jobs=-1
    ),
    'XGBoost': XGBRegressor(
        n_estimators=200, max_depth=4, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        reg_alpha=1.0, reg_lambda=2.0,
        random_state=42, verbosity=0
    ),
    'LightGBM': LGBMRegressor(
        n_estimators=200, max_depth=4, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        reg_alpha=1.0, reg_lambda=2.0,
        min_child_samples=10, num_leaves=15,
        random_state=42, verbose=-1
    ),
}

kf = KFold(n_splits=5, shuffle=True, random_state=42)

print(f"{'모델':15s}  {'RMSE':>6s}  {'R²':>7s}  {'MAE':>6s}")
print("-" * 42)

for name, model in models.items():
    cv_preds = np.zeros(len(y))
    for train_idx, val_idx in kf.split(X):
        m = type(model)(**model.get_params())
        if name == 'XGBoost':
            m.fit(X[train_idx], y[train_idx],
                  eval_set=[(X[val_idx], y[val_idx])], verbose=False)
        else:
            m.fit(X[train_idx], y[train_idx])
        cv_preds[val_idx] = m.predict(X[val_idx])

    rmse = np.sqrt(mean_squared_error(y, cv_preds))
    r2 = r2_score(y, cv_preds)
    mae = mean_absolute_error(y, cv_preds)
    print(f"{name:15s}  {rmse:6.2f}  {r2:7.3f}  {mae:6.2f}")

# === Feature Importance 비교 ===
print("\n=== Feature Importance (전체 학습) ===")
print(f"{'피처':20s}  {'RF':>8s}  {'XGB':>8s}  {'LGBM':>8s}")
print("-" * 50)

rf = RandomForestRegressor(n_estimators=200, max_depth=4, min_samples_leaf=5, random_state=42)
rf.fit(X, y)
rf_imp = rf.feature_importances_

xgb = models['XGBoost']
xgb.fit(X, y, verbose=False)
xgb_imp_raw = xgb.get_booster().get_score(importance_type='gain')
xgb_imp = np.zeros(len(feature_cols))
for k, v in xgb_imp_raw.items():
    xgb_imp[int(k.replace('f', ''))] = v
xgb_imp = xgb_imp / xgb_imp.sum()

lgbm = models['LightGBM']
lgbm.fit(X, y)
lgbm_imp = lgbm.feature_importances_ / lgbm.feature_importances_.sum()

for i, col in enumerate(feature_cols):
    print(f"{col:20s}  {rf_imp[i]:8.3f}  {xgb_imp[i]:8.3f}  {lgbm_imp[i]:8.3f}")
