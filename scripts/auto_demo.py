import sqlite3
import pandas as pd
import pickle
from nba_api.stats.static import players

def run_gm_demo():
    print("\n" + "="*75)
    print("        FRONT OFFICE TRADE SIMULATOR (FINAL REPORT)        ")
    print("="*75 + "\n")
    
    user_input = input("Enter Target Player Name: ")
    
    found_players = players.find_players_by_full_name(user_input)
    if not found_players:
        print("Error: Player not found.")
        return
        
    player_name = found_players[0]['full_name']
    destination = input("Enter Destination Team Abbreviation: ").upper()
    
    conn = sqlite3.connect('../nba_stats.sqlite')
    query = f"SELECT * FROM comprehensive_stats WHERE PLAYER_NAME = '{player_name}' ORDER BY SEASON DESC LIMIT 1"
    current_stats = pd.read_sql(query, conn)
    
    if current_stats.empty:
        print("Error: Player not found in database.")
        conn.close()
        return

    current_season = current_stats['SEASON'].iloc[0]
    origin_team = current_stats['TEAM_ABBREVIATION'].iloc[0]

    teams_query = f"SELECT TEAM_ABBREVIATION, PTS, PACE, AST_PCT, TS_PCT, DEF_RATING, DREB_PCT FROM comprehensive_stats WHERE SEASON = '{current_season}' AND (TEAM_ABBREVIATION = '{origin_team}' OR TEAM_ABBREVIATION = '{destination}')"
    teams_data = pd.read_sql(teams_query, conn)
    conn.close()
    
    orig_data = teams_data[teams_data['TEAM_ABBREVIATION'] == origin_team]
    dest_data = teams_data[teams_data['TEAM_ABBREVIATION'] == destination]
    
    if orig_data.empty or dest_data.empty:
        print("Error: Team differentials could not be calculated.")
        return

    env_pts_diff = dest_data['PTS'].sum() - orig_data['PTS'].sum()
    env_pace_diff = dest_data['PACE'].mean() - orig_data['PACE'].mean()
    env_ast_diff = dest_data['AST_PCT'].mean() - orig_data['AST_PCT'].mean()
    env_ts_diff = dest_data['TS_PCT'].mean() - orig_data['TS_PCT'].mean()
    env_drtg_diff = dest_data['DEF_RATING'].mean() - orig_data['DEF_RATING'].mean()
    env_dreb_diff = dest_data['DREB_PCT'].mean() - orig_data['DREB_PCT'].mean()
    
    is_superstar = 1 if (current_stats['PTS'].iloc[0] >= 22 or current_stats['PIE'].iloc[0] >= 0.15 or current_stats['USG_PCT'].iloc[0] >= 0.27) else 0
    is_new_team = 1 if origin_team != destination else 0

    with open('../comprehensive_model.pkl', 'rb') as f:
        package = pickle.load(f)
    
    scaler = package['scaler']
    model = package['model']

    features = pd.DataFrame({
        'AGE_PRE': [current_stats['AGE'].iloc[0]],
        'PTS_PRE': [current_stats['PTS'].iloc[0]],
        'REB_PRE': [current_stats['REB'].iloc[0]],
        'AST_PRE': [current_stats['AST'].iloc[0]],
        'STL_PRE': [current_stats['STL'].iloc[0]],
        'BLK_PRE': [current_stats['BLK'].iloc[0]],
        'TOV_PRE': [current_stats['TOV'].iloc[0]],
        'TS_PCT_PRE': [current_stats['TS_PCT'].iloc[0]],
        'USG_PCT_PRE': [current_stats['USG_PCT'].iloc[0]],
        'OFF_RATING_PRE': [current_stats['OFF_RATING'].iloc[0]],
        'DEF_RATING_PRE': [current_stats['DEF_RATING'].iloc[0]],
        'NET_RATING_PRE': [current_stats['NET_RATING'].iloc[0]],
        'PIE_PRE': [current_stats['PIE'].iloc[0]],
        'ENV_PTS_DIFF': [env_pts_diff],
        'ENV_PACE_DIFF': [env_pace_diff],
        'ENV_AST_DIFF': [env_ast_diff],
        'ENV_TS_DIFF': [env_ts_diff],
        'ENV_DRTG_DIFF': [env_drtg_diff],
        'ENV_DREB_DIFF': [env_dreb_diff],
        'IS_NEW_TEAM': [is_new_team],
        'SUPERSTAR_FLAG': [is_superstar]
    })

    features_scaled = scaler.transform(features)
    deltas = model.predict(features_scaled)[0]
    
    proj = {
        'PTS': max(0, current_stats['PTS'].iloc[0] + deltas[0]),
        'REB': max(0, current_stats['REB'].iloc[0] + deltas[1]),
        'AST': max(0, current_stats['AST'].iloc[0] + deltas[2]),
        'STL': max(0, current_stats['STL'].iloc[0] + deltas[3]),
        'BLK': max(0, current_stats['BLK'].iloc[0] + deltas[4]),
        'USG': min(0.45, max(0.01, current_stats['USG_PCT'].iloc[0] + deltas[5])),
        'TS': max(0.200, current_stats['TS_PCT'].iloc[0] + deltas[6]),
        'DRTG': max(80, current_stats['DEF_RATING'].iloc[0] + deltas[7]),
        'PIE': max(0.0, current_stats['PIE'].iloc[0] + deltas[8])
    }

    tier_label = "ELITE/SUPERSTAR" if is_superstar else "ROTATION/STARTER"

    print("\n" + "="*75)
    print(f" EXECUTIVE TRADE PROJECTION: {player_name.upper()} TO {destination} ")
    print(f" PLAYER CALIBER DETECTED: {tier_label}")
    print("="*75)
    print(f"{'Metric':<25} | {'Current':<10} | {'Projected':<10} | {'Impact'}")
    
    def format_row(name, curr, proj_val, is_pct=False, reverse_good=False):
        mult = 100 if is_pct else 1
        curr_disp = f"{curr*mult:.1f}%" if is_pct else f"{curr:.1f}"
        proj_disp = f"{proj_val*mult:.1f}%" if is_pct else f"{proj_val:.1f}"
        if "Shooting" in name: 
            curr_disp = f"{curr:.3f}"
            proj_disp = f"{proj_val:.3f}"
            
        diff = proj_val - curr
        diff_disp = diff*mult if (is_pct or "PIE" in name) else diff
        
        if "Shooting" in name: diff_str = f"{diff_disp:+.3f}"
        elif is_pct or "PIE" in name: diff_str = f"{diff_disp:+.1f}%"
        else: diff_str = f"{diff_disp:+.1f}"

        threshold = 0.05
        if is_pct or "PIE" in name: threshold = 0.1 
        if "Shooting" in name: threshold = 0.001 
        if "DRtg" in name: threshold = 0.1

        if diff_disp > threshold: 
            trend = "DECLINE" if reverse_good else "IMPROVE"
        elif diff_disp < -threshold: 
            trend = "IMPROVE" if reverse_good else "DECLINE"
        else: 
            trend = "NEUTRAL"
            diff_str = "---"

        print(f"{name:<25} | {curr_disp:<10} | {proj_disp:<10} | {trend} ({diff_str})")

    print("-" * 75)
    print(" VOLUME, USAGE & IMPACT")
    format_row("Points (PPG)", current_stats['PTS'].iloc[0], proj['PTS'])
    format_row("Usage Rate", current_stats['USG_PCT'].iloc[0], proj['USG'], is_pct=True)
    format_row("Assists (AST)", current_stats['AST'].iloc[0], proj['AST'])
    format_row("Player Impact Est (PIE)", current_stats['PIE'].iloc[0], proj['PIE'], is_pct=True)
    
    print("-" * 75)
    print(" OFFENSIVE EFFICIENCY")
    format_row("True Shooting", current_stats['TS_PCT'].iloc[0], proj['TS'])
    
    print("-" * 75)
    print(" INDIVIDUAL DEFENSE & HUSTLE")
    format_row("Rebounds (TRB)", current_stats['REB'].iloc[0], proj['REB'])
    format_row("Steals (STL)", current_stats['STL'].iloc[0], proj['STL'])
    format_row("Blocks (BLK)", current_stats['BLK'].iloc[0], proj['BLK'])
    
    print("-" * 75)
    print(" SYSTEM-DEPENDENT METRICS")
    format_row("Team-Adjusted DRtg", current_stats['DEF_RATING'].iloc[0], proj['DRTG'], reverse_good=True)
    
    print("="*75 + "\n")

if __name__ == "__main__":
    run_gm_demo()