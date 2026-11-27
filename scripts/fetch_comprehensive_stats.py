import pandas as pd
import sqlite3
import time
from nba_api.stats.endpoints import leaguedashplayerstats

def fetch_two_way_stats():
    conn = sqlite3.connect('../nba_stats.sqlite')
    seasons = ['2021-22', '2022-23', '2023-24', '2024-25', '2025-26', '2026-27']
    all_stats = []
    
    for season in seasons:
        trad = leaguedashplayerstats.LeagueDashPlayerStats(season=season, measure_type_detailed_defense='Base', per_mode_detailed='PerGame').get_data_frames()[0]
        adv = leaguedashplayerstats.LeagueDashPlayerStats(season=season, measure_type_detailed_defense='Advanced', per_mode_detailed='PerGame').get_data_frames()[0]
        merged = pd.merge(trad, adv, on=['PLAYER_ID', 'PLAYER_NAME', 'TEAM_ID', 'TEAM_ABBREVIATION', 'AGE'])
        merged['SEASON'] = season
        all_stats.append(merged)
        time.sleep(2)
        
    final_df = pd.concat(all_stats, ignore_index=True)
    final_df = final_df[((final_df['MIN_x'] > 15) & (final_df['GP_x'] > 20)) | ((final_df['SEASON'] == '2026-27') & (final_df['MIN_x'] > 15) & (final_df['GP_x'] > 5))]
    
    columns_to_keep = [
        'PLAYER_NAME', 'SEASON', 'TEAM_ABBREVIATION', 'AGE', 'MIN_x', 
        'PTS', 'REB', 'AST', 'STL', 'BLK', 'TOV', 
        'TS_PCT', 'USG_PCT', 'OFF_RATING', 'DEF_RATING', 'NET_RATING', 
        'AST_PCT', 'OREB_PCT', 'DREB_PCT', 'PACE', 'PIE'
    ]
    cleaned_df = final_df[columns_to_keep].rename(columns={'MIN_x': 'MIN'})
    cleaned_df.to_sql('comprehensive_stats', conn, if_exists='replace', index=False)
    conn.close()

if __name__ == "__main__":
    fetch_two_way_stats()