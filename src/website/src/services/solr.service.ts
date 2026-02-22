import { FilterModel } from "@/src/models/filter-model";
import { ReviewModel } from "@/src/models/review-model";
import { SearchSumaryModel } from "@/src/models/search-sumary-model";
import { HttpClient, HttpParams } from "@angular/common/http";
import { inject, Injectable } from "@angular/core";
import { catchError, map, Observable, throwError } from "rxjs";

@Injectable({ providedIn: "root" })
export class SolrService {
  private readonly baseUrl = "/solr/steam/select";
  private http = inject(HttpClient);

  private applyFiltersToParams(params: HttpParams, filter: FilterModel): HttpParams {
    if (filter.game) {
      params = params.append("fq", `game_name:"${filter.game}"`);
    }
    if (filter.timelineDays && filter.timelineDays > 0) {
      const daysAgo = new Date();
      daysAgo.setDate(daysAgo.getDate() - filter.timelineDays);
      const dateStr = daysAgo.toISOString();
      params = params.append("fq", `timestamp_created:[${dateStr} TO NOW]`);
    }
    if (filter.playtimeHours && filter.playtimeHours > 0) {
      const playtimeMinutes = filter.playtimeHours * 60;
      params = params.append("fq", `playtime_minutes:[${playtimeMinutes} TO *]`);
    }
    return params;
  }

  public getReviews(query: string, pageNr: number, filter: FilterModel): Observable<ReviewModel[]> {
    const rows = 10;
    const start = pageNr * rows;

    let params = new HttpParams()
      .set("defType", "edismax")
      .set("q", query)
      .set("qf", "review_text^5 game_name^10")
      .set("pf", "review_text^3 game_name^20")
      .set("mm", "2<-1 5<80%")
      .set("sort", "score desc,timestamp_created desc")
      .set("start", start.toString())
      .set("rows", rows.toString())
      .set("wt", "json")
      .set(
        "fl",
        "id:review_id,text:review_text,recommended:steam_vote,timestamp_created,game_name,player_name:author_name,player_playtime_minutes:playtime_minutes,score"
      );

    params = this.applyFiltersToParams(params, filter);

    return this.http.get<any>(this.baseUrl, { params }).pipe(
      map((res) =>
        (res.response?.docs ?? []).map((doc: any) => ({
          id: (doc.id ?? "").toString(),
          text: doc.text ?? "",
          recommended: !!doc.recommended,
          timestamp_created: doc.timestamp_created ?? "",
          game_name: doc.game_name ?? "Unknown",
          player_name: doc.player_name ?? "Anonymous",
          player_playtime_minutes: Number(doc.player_playtime_minutes ?? 0),
        }))
      ),
      catchError((e) => {
        console.error("getReviews failed", e);
        return throwError(() => e);
      })
    );
  }

public getSummary(query: string, filter: FilterModel): Observable<SearchSumaryModel> {
  let params = new HttpParams()
    .set("defType", "edismax")
    .set("q", query)
    .set("qf", "review_text^5 game_name^10")
    .set("mm", "2<-1 5<80%")
    .set("rows", "0")
    .set("wt", "json")
    .set(
      "json.facet",
      JSON.stringify({
        reviews_count: "unique(review_id)",
        positive_count: { type: "query", q: "steam_vote:true" },
        negative_count: { type: "query", q: "steam_vote:false" },
        top_terms: { type: "terms", field: "review_tokens", limit: 10, mincount: 5 }
      })
    );

  params = this.applyFiltersToParams(params, filter);

  return this.http.get<any>(this.baseUrl, { params }).pipe(
    map((response: any) => {
      const facets = response?.facets ?? {};
      const buckets = facets?.top_terms?.buckets ?? [];

      const result: SearchSumaryModel = {
        reviews_count: facets?.reviews_count ?? 0,
        positive_count: facets?.positive_count?.count ?? 0,
        negative_count: facets?.negative_count?.count ?? 0,
        terms: buckets.map((b: any) => ({ term: b.val, count: b.count })),
      };

      return result;
    }),
    catchError((e) => {
      console.error("getSummary failed", e);
      return throwError(() => e);
    })
  );
}
}