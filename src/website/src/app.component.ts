import {FilterModel} from "@/src/models/filter-model";
import {ReviewModel} from "@/src/models/review-model";
import {SearchSumaryModel} from "@/src/models/search-sumary-model";
import {Component, signal, inject, OnInit, computed, effect} from '@angular/core';
import {CommonModule, ViewportScroller} from '@angular/common';
import {finalize} from "rxjs";
import { HeaderComponent } from './components/header.component';
import { SidebarComponent } from './components/sidebar.component';
import { StatsComponent } from './components/stats.component';
import { ReviewListComponent } from './components/review-list.component';
import { SolrService } from './services/solr.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [
    CommonModule, 
    HeaderComponent, 
    SidebarComponent, 
    StatsComponent, 
    ReviewListComponent
  ],
  template: `
    <app-header [(searchTerm)]="searchTerm" (search)="onSearchTerm()"></app-header>

    <main class="flex-1 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 w-full grid grid-cols-1 lg:grid-cols-12 gap-8">

      <!-- Sidebar / Filters -->
      <div class="lg:col-span-3">
        <app-sidebar [(filter)]="filter" (change)="onSearch()"/>
      </div>

      <!-- Main Content -->
      <section class="lg:col-span-9 flex flex-col gap-6">

        @if (isLoading()) {
          <!-- Skeleton Loader -->
          <div class="animate-pulse space-y-6">
            <!-- Stats Card Skeleton -->
            <div class="bg-white dark:bg-surface-dark rounded-xl p-6 shadow-sm border border-slate-200 dark:border-slate-700/50">
              <div class="flex flex-col md:flex-row justify-between mb-4 gap-4">
                <div class="space-y-3 w-full md:w-1/2">
                  <div class="h-8 bg-slate-200 dark:bg-slate-700 rounded w-3/4"></div>
                  <div class="h-4 bg-slate-200 dark:bg-slate-700 rounded w-1/2"></div>
                </div>
                <div class="w-full md:w-48 h-16 bg-slate-200 dark:bg-slate-700 rounded-lg shrink-0"></div>
              </div>
              <div class="h-4 bg-slate-200 dark:bg-slate-700 rounded-full w-full mt-6"></div>
              <div class="flex justify-between mt-4">
                <div class="h-4 bg-slate-200 dark:bg-slate-700 rounded w-24"></div>
                <div class="h-4 bg-slate-200 dark:bg-slate-700 rounded w-24"></div>
              </div>
            </div>

            <div class="h-px bg-slate-200 dark:bg-slate-700/50 my-2"></div>

            <!-- Review List Skeleton (3 items) -->
            <div class="space-y-4">
              @for (item of [1, 2, 3]; track item) {
                <div class="bg-white dark:bg-surface-dark rounded-xl p-6 shadow-sm border border-slate-200 dark:border-slate-700/50">
                  <div class="flex items-start gap-4">
                    <div class="flex-1 space-y-4">
                      <div class="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                        <div class="space-y-2">
                          <div class="h-5 bg-slate-200 dark:bg-slate-700 rounded w-32"></div>
                          <div class="h-3 bg-slate-200 dark:bg-slate-700 rounded w-48"></div>
                        </div>
                        <div class="h-8 bg-slate-200 dark:bg-slate-700 rounded w-32"></div>
                      </div>
                      <div class="space-y-2 pt-2">
                        <div class="h-3 bg-slate-200 dark:bg-slate-700 rounded w-full"></div>
                        <div class="h-3 bg-slate-200 dark:bg-slate-700 rounded w-full"></div>
                        <div class="h-3 bg-slate-200 dark:bg-slate-700 rounded w-3/4"></div>
                      </div>
                    </div>
                  </div>
                </div>
              }
            </div>
          </div>
        } @else if (error()) {
          <div class="bg-red-100 dark:bg-red-900/20 border border-red-400 text-red-700 dark:text-red-400 px-4 py-3 rounded relative"
               role="alert">
            <strong class="font-bold">Error!</strong>
            <span class="block sm:inline"> {{ error() }}</span>
          </div>
        } @else if (searchSummary() && reviews()) {
          <app-stats [data]="searchSummary()"/>
          <div class="h-px bg-slate-200 dark:bg-slate-700/50 my-2"></div>
          <app-review-list (pageChange)="onSearch()" [reviews]="reviews()" [(currentPageNr)]="currentPageNr" [maxPageNr]="maxPageNr()"/>
        } @else {
          <div class="flex flex-col items-center justify-center py-20 text-slate-400">
            <span class="material-icons-outlined text-6xl mb-4">search_off</span>
            <p>Enter a game name to search the review database.</p>
          </div>
        }

      </section>
    </main>
  `
})
export class AppComponent implements OnInit {
  solrService = inject(SolrService);
  private viewportScroller = inject(ViewportScroller);
  protected readonly filter = signal<FilterModel>({game: null, timelineDays: null, playtimeHours: null});
  protected readonly currentPageNr = signal<number>(0);
  protected readonly maxPageNr = computed<number>(() => Math.ceil((this.searchSummary()?.reviews_count || 0) / 10) - 1);
  protected readonly searchTerm = signal<string>('Cyberpunk 2077');
  
  reviews = signal<ReviewModel[] | null>(null);
  searchSummary = signal<SearchSumaryModel | null>(null);

  isLoading = computed(() => this.isLoadingReviews() || this.isLoadingSearchSummary());
  isLoadingReviews = signal<boolean>(false);
  isLoadingSearchSummary = signal<boolean>(false);
  error = signal<string | null>(null);

  async ngOnInit() {
    await this.onSearch();
  }
  
  protected onSearchTerm() {
    this.currentPageNr.set(0);
    this.filter.set({game: null, timelineDays: null, playtimeHours: null});
    this.onSearch();
  }

  async onSearch() {
    if (!this.searchTerm().trim()) return;

    this.isLoadingSearchSummary.set(true);
    this.isLoadingReviews.set(true);
    this.error.set(null);
    this.reviews.set(null);
    
    this.solrService.getReviews(this.searchTerm(), this.currentPageNr(), this.filter())
      .pipe(finalize(() => this.isLoadingReviews.set(false)))
      .subscribe({
        error: (e) => { console.error(e); this.error.set("Failed to fetch data from backend. Please try again."); },
        next: (data) => this.reviews.set(data)
    });
    
    this.solrService.getSummary(this.searchTerm(), this.filter())
      .pipe(finalize(() => this.isLoadingSearchSummary.set(false)))
      .subscribe({
      error: (e) => { console.error(e); this.error.set("Failed to fetch data from backend. Please try again."); },
      next: (data) => this.searchSummary.set(data)
    });
    
    this.viewportScroller.scrollToPosition([0,0]);
  }
}