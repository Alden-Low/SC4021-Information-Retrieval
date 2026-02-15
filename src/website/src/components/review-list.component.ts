import { Component, input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Review } from '../services/solr.service';

@Component({
  selector: 'app-review-list',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="space-y-4">
      @for (review of reviews(); track $index) {
        <article class="bg-white dark:bg-surface-dark rounded-xl p-6 shadow-sm border border-slate-200 dark:border-slate-700/50">
          
          <div class="flex items-start gap-4">
            <div class="flex-1 min-w-0">
              <div class="flex flex-col sm:flex-row sm:items-center justify-between mb-4 gap-4">
                <div class="space-y-1.5">
                  <h4 class="text-base font-bold text-slate-900 dark:text-white">
                    {{ review.author }}
                  </h4>
                  <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-slate-500 dark:text-slate-400">
                    <span>{{ gameName() }}</span>
                    <span class="text-slate-300 dark:text-slate-700 hidden sm:inline">|</span>
                    <span class="flex items-center gap-1.5">
                      <span class="material-icons-outlined text-base">schedule</span> {{ review.playtime_hours }} hrs on record
                    </span>
                    <span class="text-slate-300 dark:text-slate-700 hidden sm:inline">|</span>
                    <span>Posted {{ review.posted_date }}</span>
                  </div>
                </div>

                <!-- Recommendation Badge -->
                @if (review.is_recommended) {
                  <div class="flex items-center gap-2 bg-primary/10 dark:bg-primary/20 px-4 py-2 rounded border border-primary/20 shrink-0">
                    <span class="material-icons-outlined text-primary text-base">thumb_up</span>
                    <span class="text-xs font-bold text-primary uppercase">Recommended</span>
                  </div>
                } @else {
                   <div class="flex items-center gap-2 bg-negative/10 dark:bg-negative/20 px-4 py-2 rounded border border-negative/20 shrink-0">
                    <span class="material-icons-outlined text-negative text-base">thumb_down</span>
                    <span class="text-xs font-bold text-negative uppercase">Not Recommended</span>
                  </div>
                }
              </div>

              <div class="prose prose-sm dark:prose-invert max-w-none text-slate-600 dark:text-slate-300 leading-relaxed mt-2">
                <p>{{ review.content }}</p>
              </div>
            </div>
          </div>
        </article>
      }

      <!-- Pagination Mockup -->
      <div class="flex justify-center mt-8 gap-2">
        <button class="w-10 h-10 flex items-center justify-center rounded-lg bg-white dark:bg-surface-dark border border-slate-200 dark:border-slate-700 text-slate-500 hover:text-primary transition">
          <span class="material-icons-outlined">chevron_left</span>
        </button>
        <button class="w-10 h-10 flex items-center justify-center rounded-lg bg-primary text-white font-bold">1</button>
        <button class="w-10 h-10 flex items-center justify-center rounded-lg bg-white dark:bg-surface-dark border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-surface-hover transition">2</button>
        <button class="w-10 h-10 flex items-center justify-center rounded-lg bg-white dark:bg-surface-dark border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-surface-hover transition">3</button>
        <span class="w-10 h-10 flex items-center justify-center text-slate-400">...</span>
        <button class="w-10 h-10 flex items-center justify-center rounded-lg bg-white dark:bg-surface-dark border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-surface-hover transition">142</button>
        <button class="w-10 h-10 flex items-center justify-center rounded-lg bg-white dark:bg-surface-dark border border-slate-200 dark:border-slate-700 text-slate-500 hover:text-primary transition">
          <span class="material-icons-outlined">chevron_right</span>
        </button>
      </div>
    </div>
  `
})
export class ReviewListComponent {
  reviews = input.required<Review[]>();
  gameName = input.required<string>();
}