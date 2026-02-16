export interface SearchSumaryModel {
  reviews_count: number;
  positive_count: number;
  negative_count: number;
  terms: { term: string, count: number }[];
}