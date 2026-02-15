import { Component, signal, inject, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HeaderComponent } from './components/header.component';
import { SidebarComponent } from './components/sidebar.component';
import { StatsComponent } from './components/stats.component';
import { ReviewListComponent } from './components/review-list.component';
import { SolrService, GameData } from './services/solr.service';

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
    <app-header (search)="onSearch($event)"></app-header>
    
    <main class="flex-1 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 w-full grid grid-cols-1 lg:grid-cols-12 gap-8">
      
      <!-- Sidebar / Filters -->
      <div class="lg:col-span-3">
        <app-sidebar></app-sidebar>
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
           <div class="bg-red-100 dark:bg-red-900/20 border border-red-400 text-red-700 dark:text-red-400 px-4 py-3 rounded relative" role="alert">
            <strong class="font-bold">Error!</strong>
            <span class="block sm:inline"> {{ error() }}</span>
          </div>
        } @else if (gameData()) {
          <app-stats [data]="gameData()!"></app-stats>
          <div class="h-px bg-slate-200 dark:bg-slate-700/50 my-2"></div>
          <app-review-list [reviews]="gameData()!.reviews" [gameName]="gameData()!.game_name"></app-review-list>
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
  
  gameData = signal<GameData | null>(null);
  isLoading = signal<boolean>(false);
  error = signal<string | null>(null);

  ngOnInit() {
    this.onSearch('Cyberpunk 2077');
  }

  async onSearch(query: string) {
    if (!query.trim()) return;

    this.isLoading.set(true);
    this.error.set(null);
    this.gameData.set(null);

    try {
      const data = await this.solrService.searchGame(query);
      this.gameData.set(data);
    } catch (err) {
      this.error.set("Failed to fetch data from backend. Please try again.");
      console.error(err);
    } finally {
      this.isLoading.set(false);
    }
  }
}