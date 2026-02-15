import { Injectable } from '@angular/core';
import { GoogleGenAI, Type } from "@google/genai";

export interface Review {
  author: string;
  playtime_hours: number;
  posted_date: string;
  is_recommended: boolean;
  content: string;
}

export interface Term {
  term: string;
  count: number;
}

export interface GameData {
  appid: number;
  game_name: string;
  genre: string;
  records: number;
  total_words: number;
  avg_words_per_review: number;
  pos_count: number;
  neg_count: number;
  pos_rate: number;
  terms: Term[];
  reviews: Review[];
}

@Injectable({
  providedIn: 'root'
})
export class SolrService {

  constructor() {
  }

  async searchGame(query: string): Promise<GameData> {
    return JSON.parse(`{
      "appid": 1245620,
      "game_name": "Elden Ring",
      "genre": "Action RPG",
      "records": 48291,
      "total_words": 3863280,
      "avg_words_per_review": 80.0,
      "pos_count": 44428,
      "neg_count": 3863,
      "pos_rate": 0.92,
      "terms": [
        {
          "term": "open world",
          "count": 15420
        },
        {
          "term": "boss fight",
          "count": 12305
        },
        {
          "term": "masterpiece",
          "count": 9800
        },
        {
          "term": "exploration",
          "count": 8540
        },
        {
          "term": "difficulty",
          "count": 7200
        }
      ],
      "reviews": [
        {
          "author": "Tarnished_One_99",
          "playtime_hours": 145.5,
          "posted_date": "2024-03-15",
          "is_recommended": true,
          "content": "An absolute masterpiece. The transition of the Souls formula to an open world is seamless. I spent 40 hours just in Limgrave before even fighting the first main boss. The sense of discovery is unmatched."
        },
        {
          "author": "GitGudScrub",
          "playtime_hours": 12.0,
          "posted_date": "2024-02-28",
          "is_recommended": false,
          "content": "I really wanted to like this, but the PC port stutters are unbearable. The boss input reading is also ridiculous. Maybe I'll come back after a few patches."
        },
        {
          "author": "LunarPrincess",
          "playtime_hours": 300.2,
          "posted_date": "2024-04-02",
          "is_recommended": true,
          "content": "Ranni's questline alone is better than most full games. The art direction in the underground cities is breathtaking. 10/10 would suffer again."
        },
        {
          "author": "CasualDad",
          "playtime_hours": 45.0,
          "posted_date": "2024-03-10",
          "is_recommended": true,
          "content": "First FromSoft game I've actually managed to progress in. The spirit ashes make it accessible without ruining the challenge. Just don't give up!"
        },
        {
          "author": "BladeOfMiquella",
          "playtime_hours": 89.5,
          "posted_date": "2024-03-22",
          "is_recommended": true,
          "content": "The sheer scale of the map is intimidating but rewarding. Every corner hides a dungeon, a weapon, or a terrifying enemy. Best game of the decade."
        },
        {
          "author": "MetaChaser",
          "playtime_hours": 60.0,
          "posted_date": "2024-01-15",
          "is_recommended": false,
          "content": "PVP is a mess. Everyone just spams Rivers of Blood or Moonveil. Needs serious balancing updates before I can recommend it for multiplayer."
        },
        {
          "author": "LoreHunter",
          "playtime_hours": 210.0,
          "posted_date": "2024-04-05",
          "is_recommended": true,
          "content": "George R.R. Martin's influence is subtle but present. Reading item descriptions to piece together the history of the Golden Order is a puzzle in itself. Incredible world-building."
        }
      ]
    }`);
  }
}