import sqlite3
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import pickle

def train_model():
    conn = sqlite3.connect('../nba_stats.sqlite')
    df = pd.read_sql("SELECT * FROM comprehensive_stats", conn)
    
    df['NEXT_SEASON'] = df['SEASON'].apply(lambda x: f"{int(x[:4])+1}-{str(int(x[-2:])+1).zfill(2)}")
    merged = pd.merge(df, df, left_on=['PLAYER_NAME', 'NEXT_SEASON'], right_on=['PLAYER_NAME', 'SEASON'], suffixes=('_PRE', '_POST'))
    
    team_context = df.groupby(['SEASON', 'TEAM_ABBREVIATION']).agg({
        'PTS': 'sum', 'PACE': 'mean', 'AST_PCT': 'mean', 'TS_PCT': 'mean', 'DEF_RATING': 'mean', 'DREB_PCT': 'mean'
    }).reset_index()

    merged = pd.merge(merged, team_context, left_on=['SEASON_PRE', 'TEAM_ABBREVIATION_PRE'], right_on=['SEASON', 'TEAM_ABBREVIATION'], how='left')
    merged = merged.rename(columns={'PTS': 'ORIG_PTS', 'PACE': 'ORIG_PACE', 'AST_PCT': 'ORIG_AST', 'TS_PCT': 'ORIG_TS', 'DEF_RATING': 'ORIG_DRTG', 'DREB_PCT': 'ORIG_DREB'})
    merged = merged.drop(columns=['SEASON', 'TEAM_ABBREVIATION'])

    merged = pd.merge(merged, team_context, left_on=['SEASON_POST', 'TEAM_ABBREVIATION_POST'], right_on=['SEASON', 'TEAM_ABBREVIATION'], how='left')
    merged = merged.rename(columns={'PTS': 'DEST_PTS', 'PACE': 'DEST_PACE', 'AST_PCT': 'DEST_AST', 'TS_PCT': 'DEST_TS', 'DEF_RATING': 'DEST_DRTG', 'DREB_PCT': 'DEST_DREB'})
    merged = merged.drop(columns=['SEASON', 'TEAM_ABBREVIATION'])
    merged = merged.fillna(merged.mean(numeric_only=True))

    merged['ENV_PTS_DIFF'] = merged['DEST_PTS'] - merged['ORIG_PTS']
    merged['ENV_PACE_DIFF'] = merged['DEST_PACE'] - merged['ORIG_PACE']
    merged['ENV_AST_DIFF'] = merged['DEST_AST'] - merged['ORIG_AST']
    merged['ENV_TS_DIFF'] = merged['DEST_TS'] - merged['ORIG_TS']
    merged['ENV_DRTG_DIFF'] = merged['DEST_DRTG'] - merged['ORIG_DRTG']
    merged['ENV_DREB_DIFF'] = merged['DEST_DREB'] - merged['ORIG_DREB']
    
    merged['SUPERSTAR_FLAG'] = ((merged['PTS_PRE'] >= 22) | (merged['PIE_PRE'] >= 0.15) | (merged['USG_PCT_PRE'] >= 0.27)).astype(int)
    merged['IS_NEW_TEAM'] = (merged['TEAM_ABBREVIATION_PRE'] != merged['TEAM_ABBREVIATION_POST']).astype(int)

    X = merged[[
        'AGE_PRE', 'PTS_PRE', 'REB_PRE', 'AST_PRE', 'STL_PRE', 'BLK_PRE', 'TOV_PRE',
        'TS_PCT_PRE', 'USG_PCT_PRE', 'OFF_RATING_PRE', 'DEF_RATING_PRE', 'NET_RATING_PRE', 'PIE_PRE',
        'ENV_PTS_DIFF', 'ENV_PACE_DIFF', 'ENV_AST_DIFF', 'ENV_TS_DIFF', 'ENV_DRTG_DIFF', 'ENV_DREB_DIFF', 
        'IS_NEW_TEAM', 'SUPERSTAR_FLAG'
    ]]
    
    y_deltas = pd.DataFrame({
        'PTS_DELTA': merged['PTS_POST'] - merged['PTS_PRE'],
        'REB_DELTA': merged['REB_POST'] - merged['REB_PRE'],
        'AST_DELTA': merged['AST_POST'] - merged['AST_PRE'],
        'STL_DELTA': merged['STL_POST'] - merged['STL_PRE'],
        'BLK_DELTA': merged['BLK_POST'] - merged['BLK_PRE'],
        'USG_DELTA': merged['USG_PCT_POST'] - merged['USG_PCT_PRE'],
        'TS_DELTA': merged['TS_PCT_POST'] - merged['TS_PCT_PRE'],
        'DRTG_DELTA': merged['DEF_RATING_POST'] - merged['DEF_RATING_PRE'],
        'PIE_DELTA': merged['PIE_POST'] - merged['PIE_PRE']
    })

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    trade_weights = np.where(merged['IS_NEW_TEAM'] == 1, 10.0, 1.0)
    superstar_weights = np.where(merged['SUPERSTAR_FLAG'] == 1, 20.0, 1.0)
    weights = trade_weights * superstar_weights
    
    rf = RandomForestRegressor(n_estimators=300, max_depth=15, random_state=42)
    rf.fit(X_scaled, y_deltas, sample_weight=weights)

    model_package = {'scaler': scaler, 'model': rf}
    with open('../comprehensive_model.pkl', 'wb') as f:
        pickle.dump(model_package, f)
    conn.close()

if __name__ == "__main__":
    train_model()