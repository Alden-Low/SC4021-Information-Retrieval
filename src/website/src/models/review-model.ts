export interface ReviewModel {
  id: string,
  text: string,
  recommended: boolean;
  timestamp_created: string;
  game_name: string;
  player_name: string;
  player_playtime_minutes: number;
}