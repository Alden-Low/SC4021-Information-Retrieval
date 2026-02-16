import {SearchSumaryModel} from "@/src/models/search-sumary-model";
import { Component, input, computed } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-stats',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="bg-white dark:bg-surface-dark rounded-xl p-6 shadow-sm border border-slate-200 dark:border-slate-700/50">
      
      <!-- Header Section: Info & Score -->
      <div class="flex flex-col md:flex-row md:items-end justify-between mb-8 gap-6">
        
        <!-- Left: Text Info -->
        <div class="flex-1">
          <h2 class="text-2xl font-bold text-slate-900 dark:text-white leading-8 mb-1">Search Summary</h2>
          <p class="text-sm text-slate-500 dark:text-slate-400 leading-5">
            Found <span class="font-bold text-slate-900 dark:text-white">{{ data().reviews_count }}</span> of reviews matching filters.
          </p>
        </div>
        
        <!-- Right: Percentage Box (Compact) -->
        <div class="flex items-center gap-3 bg-transparent border border-slate-300 dark:border-slate-600 px-4 py-1.5 rounded-lg shrink-0 select-none h-[52px]">
          <span class="text-3xl font-bold text-primary tracking-tighter leading-none">
            {{ percentage() }}%
          </span>
          <div class="flex flex-col justify-center h-full pt-0.5">
            <span class="text-xs font-bold text-slate-900 dark:text-white uppercase tracking-wider leading-none mb-0.5">
              {{ sentimentLabel() }}
            </span>
            <span class="text-[10px] text-slate-500 dark:text-slate-400 leading-none">Overall Score</span>
          </div>
        </div>
      </div>

      <!-- Terms (Full Width) -->
      <div class="mb-8">
        <h3 class="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 mb-3">Frequent terms</h3>
        <!-- Grid stretches items full width of container -->
        <div class="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-3 w-full">
          @for (term of data().terms; track term.term) {
            <div class="flex items-center gap-2.5 bg-transparent border border-slate-300 dark:border-slate-600 px-3 py-2 rounded-lg w-full overflow-hidden hover:border-slate-400 dark:hover:border-slate-500 transition-colors cursor-default">
               <span class="text-lg font-bold text-primary tracking-tighter leading-none shrink-0">
                 {{ term.count }}
               </span>
               <div class="flex flex-col justify-center min-w-0">
                 <span class="text-[10px] font-bold text-slate-900 dark:text-white uppercase tracking-wider leading-none mb-0.5 truncate" title="{{term.term}}">
                    {{ term.term }}
                 </span>
                 <span class="text-[9px] text-slate-500 dark:text-slate-400 leading-none">Mentions</span>
               </div>
            </div>
          }
        </div>
      </div>

      <!-- Sentiment Bar -->
      <div class="relative h-4 w-full bg-slate-200 dark:bg-slate-800 rounded-full overflow-hidden flex mb-2">
        <div class="h-full bg-primary flex items-center justify-center text-[10px] font-bold text-white/90" 
             [style.width.%]="percentage()">
        </div>
        <div class="h-full bg-negative flex items-center justify-center text-[10px] font-bold text-white/90" 
             [style.width.%]="100 - percentage()">
        </div>
      </div>

      <div class="flex justify-between text-xs font-medium">
        <span class="text-primary flex items-center gap-1">
          <span class="material-icons-outlined text-sm">thumb_up</span> {{ data().positive_count }} Positive
        </span>
        <span class="text-negative flex items-center gap-1">
          {{ data().negative_count }} Negative <span class="material-icons-outlined text-sm">thumb_down</span>
        </span>
      </div>

    </div>
  `
})
export class StatsComponent {
  data = input.required<SearchSumaryModel>();
  
  positive_rate = computed(() => this.data().positive_count / this.data().reviews_count);
  percentage = computed(() => Math.round(this.positive_rate() * 100));
  
  sentimentLabel = computed(() => {
    if (this.positive_rate() >= 0.95) return 'Overwhelmingly Positive';
    if (this.positive_rate() >= 0.80) return 'Very Positive';
    if (this.positive_rate() >= 0.70) return 'Mostly Positive';
    if (this.positive_rate() >= 0.40) return 'Mixed';
    if (this.positive_rate() >= 0.20) return 'Mostly Negative';
    return 'Overwhelmingly Negative';
  });
}