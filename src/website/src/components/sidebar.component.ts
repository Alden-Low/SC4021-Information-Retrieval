import {Component, OnInit} from '@angular/core';
import {FormsModule} from "@angular/forms";

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [
    FormsModule
  ],
  template: `
    <aside class="space-y-6">
      <div class="bg-white dark:bg-surface-dark rounded-xl p-5 shadow-sm border border-slate-200 dark:border-slate-700/50 sticky top-24">

        <div class="flex items-center justify-between mb-4">
          <h3 class="font-semibold text-slate-900 dark:text-white flex items-center gap-2">
            <span class="material-icons-outlined text-primary text-sm">filter_list</span> Filters
          </h3>
          <button class="text-xs text-slate-500 hover:text-primary underline" (click)="setDefaults()">Reset</button>
        </div>

        <!-- Timeline Filter -->
        <div class="mb-6">
          <label class="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">Review Timeline</label>
          <div class="relative pt-1 pb-4">
            <input [value]="getSelectedTimelineIndex()" (input)="updateSelectedTimeline($event)" class="w-full h-2 bg-slate-200 dark:bg-slate-700 rounded-lg appearance-none cursor-pointer" [max]="timelineOptions.length - 1" min="0" type="range" value="80"/>
            <div class="flex justify-between text-xs text-slate-500 mt-2">
              <span>Launch</span>
              <span class="text-primary font-bold">{{getCurrentTimelineLabel()}}</span>
            </div>
          </div>
        </div>

        <!-- Language Filter -->
        <div class="mb-6">
          <label class="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">Language</label>
          <div class="relative">
            <select [(ngModel)]="selectedLanguage" class="block w-full pl-3 pr-10 py-2 text-base border-slate-300 dark:border-slate-600 focus:outline-none focus:ring-primary focus:border-primary sm:text-sm rounded-md bg-slate-50 dark:bg-[#151f2b] text-slate-900 dark:text-slate-200 appearance-none border shadow-sm">
              @for (option of languageOptions; track option.value) {
                <option [value]="option.value">{{ option.label }}</option>
              }
            </select>
            <div class="absolute inset-y-0 right-0 flex items-center px-2 pointer-events-none">
              <span class="material-icons-outlined text-slate-500">expand_more</span>
            </div>
          </div>
        </div>

        <!-- Playtime Filter -->
        <div class="mb-4">
          <label class="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">Playtime</label>
          <div class="space-y-2">
            @for (option of playtimeOptions; track option.value) {
              @if (option.display) {
                <label class="flex items-center space-x-3 cursor-pointer group">
                  <input [checked]="option.value === selectedPlaytime"
                         (change)="selectedPlaytime = option.value"
                         class="h-4 w-4 text-primary focus:ring-primary border-slate-300 rounded bg-slate-100 dark:bg-slate-700 border-none"
                         type="checkbox"/>
                  <span class="text-sm text-slate-600 dark:text-slate-400 group-hover:text-slate-900 dark:group-hover:text-slate-200">{{ option.label }}</span>
                </label>
              }
            }
          </div>
        </div>
      </div>
    </aside>
  `
})
export class SidebarComponent implements OnInit{
  protected selectedLanguage: string | null;
  protected selectedTimeline: number | null;
  protected selectedPlaytime: number | null;
  
  protected readonly languageOptions: { label: string, value: string | null, default: boolean }[] = [
    { label: "All Languages", value: null, default: true },
    { label: "Spanish", value: "es", default: false },
    { label: "Polish", value: "pl", default: false },
  ];
  protected readonly timelineOptions: { label: string, value: number | null, default: boolean }[] = [
    { label: "Last 30 Days", value: 30, default: false },
    { label: "Last 90 Days", value: 90, default: false },
    { label: "Last Year", value: 365, default: false },
    { label: "All Time", value: null, default: true }
  ]
  protected readonly playtimeOptions: { label: string, value: number | null, default: boolean, display: boolean }[] = [
    { label: "All Playtime", value: null, default: true, display: false },
    { label: "Over 10 hours", value: 10, default: false, display: true },
    { label: "Over 50 hours", value: 50, default: false, display: true },
    { label: "Over 100 hours", value: 100, default: false, display: true}
  ];
  
  ngOnInit() {
    this.setDefaults();
  }
  
  protected setDefaults(){
    this.selectedLanguage = this.languageOptions.find(option => option.default)?.value || null;
    this.selectedTimeline = this.timelineOptions.find(option => option.default)?.value || null;
    this.selectedPlaytime = this.playtimeOptions.find(option => option.default)?.value || null;
  }
  
  protected updateSelectedTimeline(event: Event) {
    const inputElement = event.target as HTMLInputElement;
    const index = parseInt(inputElement.value, 10);
    this.selectedTimeline = this.timelineOptions[index].value;
  }
  
  protected getSelectedTimelineIndex(): number {
    return this.timelineOptions.findIndex(option => option.value === this.selectedTimeline) ?? 0;
  }
  
  protected getCurrentTimelineLabel(): string {
    return this.timelineOptions.find(option => option.value === this.selectedTimeline).label ?? "";
  }
}