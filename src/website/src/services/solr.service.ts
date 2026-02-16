import {FilterModel} from "@/src/models/filter-model";
import {ReviewModel} from "@/src/models/review-model";
import {SearchSumaryModel} from "@/src/models/search-sumary-model";
import {HttpClient, HttpParams, HttpParamsOptions} from "@angular/common/http";
import {inject, Inject, Injectable} from '@angular/core';
import {catchError, delay, map, Observable, of} from "rxjs";

@Injectable({
  providedIn: 'root'
})
export class SolrService {
  private readonly baseUrl = '/solr/steam/select';
  private http = inject(HttpClient);
  
  private applyFiltersToParams(params: HttpParams, filter: FilterModel): HttpParams {
    if (filter.game) {
      params = params.append('fq', `game_name:"${filter.game}"`);
    }
    if (filter.timelineDays && filter.timelineDays > 0) {
      const daysAgo = new Date();
      daysAgo.setDate(daysAgo.getDate() - filter.timelineDays);
      const dateStr = daysAgo.toISOString();
      params = params.append('fq', `timestamp_created:[${dateStr} TO NOW]`);
    }
    if (filter.playtimeHours && filter.playtimeHours > 0) {
      const playtimeMinutes = filter.playtimeHours * 60;
      params = params.append('fq', `playtime_minutes:[${playtimeMinutes} TO *]`);
    }
    return params;
  }
  
  public getReviews(query: string, pageNr: number, filter: FilterModel): Observable<ReviewModel[]>  {
    const rows = 10;
    const start = pageNr * rows;

    let params = new HttpParams()
      .set('q', `review_text:(${query})`)
      .set('q.op', 'AND')
      .set('sort', 'timestamp_created desc')
      .set('start', start.toString())
      .set('rows', rows.toString())
      .set('wt', 'json')
      .set('fl', 'id:review_id,text:review_text,recommended:steam_vote,timestamp_created,game_name,player_name:author_name,player_playtime_minutes:playtime_minutes');
    params = this.applyFiltersToParams(params, filter);
    
    return this.http.get<any>(this.baseUrl, { params }).pipe(
      map(res => res.response.docs.map(doc => ({
        id: doc.id ? doc.id[0].toString() : '',
        text: doc.text ? doc.text[0] : '',
        recommended: doc.recommended ? doc.recommended[0] : false,
        timestamp_created: doc.timestamp_created ? doc.timestamp_created[0] : '',
        game_name: doc.game_name ? doc.game_name[0] : 'Unknown',
        player_name: doc.player_name ? doc.player_name[0] : 'Anonymous',
        player_playtime_minutes: doc.player_playtime_minutes ? doc.player_playtime_minutes[0] : 0
      })))
    );
  }

  public getSummary(query: string, filter: FilterModel): Observable<SearchSumaryModel> {
    let params = new HttpParams()
      .set('q', `review_text:(${query})`)
      .set('q.op', 'AND')
      .set('rows', '0')
      .set('terms', 'true')
      .set('terms.fl', 'review_text')
      .set('terms.limit', '5')
      .set('terms.mincount', '2')
      .set('json.facet', JSON.stringify({
        reviews_count: 'unique(review_id)',
        positive_count: {
          type: 'query',
          q: 'steam_vote:true'
        },
        negative_count: {
          type: 'query',
          q: 'steam_vote:false'
        }
      }));
    params = this.applyFiltersToParams(params, filter);

    return this.http.get<any>(this.baseUrl, { params }).pipe(
      map((response: any) => {
        const facets = response.facets;
        const positiveCount = facets.positive_count.count;
        const negativeCount = facets.negative_count.count;

        const termsData = response.terms?.review_text || [];
        const terms: { term: string, count: number }[] = [];
        for (let i = 0; i < termsData.length; i += 2) {
          terms.push({
            term: termsData[i],
            count: termsData[i + 1]
          });
        }

        return {
          reviews_count: facets.reviews_count,
          positive_count: positiveCount,
          negative_count: negativeCount,
          terms: terms
        };
      }));
  }
}