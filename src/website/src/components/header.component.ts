import { Component, EventEmitter, Output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

@Component({
  selector: 'app-header',
  standalone: true,
  imports: [FormsModule],
  template: `
    <header class="sticky top-0 z-50 bg-white dark:bg-[#151f2b] border-b border-slate-200 dark:border-slate-800 shadow-md w-full">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
        <!-- Logo -->
        <div class="hidden lg:flex items-center lg:col-span-3">
          <a href="/" class="text-3xl font-bold text-slate-900 dark:text-white tracking-tight flex items-center select-none decoration-0">
            Review<span class="text-primary">Hub</span>
          </a>
        </div>

        <!-- Search Bar -->
        <div class="col-span-1 lg:col-span-9 relative group">
          <div class="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none text-slate-400 group-focus-within:text-primary transition-colors">
            <span class="material-icons-outlined">search</span>
          </div>
          <input 
            class="block w-full pl-10 pr-3 py-2.5 border-none rounded-lg leading-5 bg-slate-100 dark:bg-surface-dark text-slate-900 dark:text-slate-100 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-primary sm:text-sm transition-all shadow-inner" 
            placeholder="Search for any topic (games, movies, products)..." 
            type="text" 
            [(ngModel)]="searchTerm"
            (keyup.enter)="onSearch()"
          />
        </div>
      </div>
    </header>
  `
})
export class HeaderComponent {
  searchTerm = signal('Cyberpunk 2077');
  @Output() search = new EventEmitter<string>();

  onSearch() {
    this.search.emit(this.searchTerm());
  }
}