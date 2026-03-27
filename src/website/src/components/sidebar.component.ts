import {FilterModel} from "@/src/models/filter-model";
import {Component, model, OnInit, output} from '@angular/core';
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
            <input [value]="getSelectedTimelineIndex()" (input)="updateSelectedTimeline($event)"
                   class="w-full h-2 bg-slate-200 dark:bg-slate-700 rounded-lg appearance-none cursor-pointer"
                   [max]="timelineOptions.length - 1" min="0" type="range" value="80"/>
            <div class="flex justify-between text-xs text-slate-500 mt-2">
              <span>Launch</span>
              <span class="text-primary font-bold">{{ getCurrentTimelineLabel() }}</span>
            </div>
          </div>
        </div>

        <!-- Game Filter -->
        <div class="mb-6">
          <label class="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">Game</label>
          <div class="relative">
            <select (change)="updateGame($event)" [value]="filter().game"
                    class="block w-full pl-3 pr-10 py-2 text-base border-slate-300 dark:border-slate-600 focus:outline-none focus:ring-primary focus:border-primary sm:text-sm rounded-md bg-slate-50 dark:bg-[#151f2b] text-slate-900 dark:text-slate-200 appearance-none border shadow-sm">
              @for (option of gameOptions; track option.value) {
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
                  <input [checked]="option.value === filter().playtimeHours"
                         (change)="updatePlaytimeHours(option.value)"
                         class="h-4 w-4 text-primary focus:ring-primary border-slate-300 rounded bg-slate-100 dark:bg-slate-700 border-none"
                         type="checkbox"/>
                  <span
                      class="text-sm text-slate-600 dark:text-slate-400 group-hover:text-slate-900 dark:group-hover:text-slate-200">{{ option.label }}</span>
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
  public readonly filter = model.required<FilterModel>();
  public change = output<void>();
  
  protected readonly gameOptions: { label: string, value: string | null, default: boolean }[] = [
    { label: "All Games", value: null, default: true },
    { label: "Sea of thieves", value: "Sea of thieves", default: true },
    { label: "Battlefield 6", value: "Battlefield 6", default: false },
    { label: "Elden Ring", value: "Elden Ring", default: false },
    { label: "Cities: Skylines II", value: "Cities: Skylines II", default: false },
    { label: "EA Sports FC 25", value: "EA Sports FC 25", default: false },
    { label: "Civilization VI", value: "Civilization VI", default: false },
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
    this.filter.set({
      timelineDays: this.timelineOptions.find(option => option.default)?.value || null,
      game: this.gameOptions.find(option => option.default)?.value || null,
      playtimeHours: this.playtimeOptions.find(option => option.default)?.value || null
    });
  }
  
  protected setDefaults(){
    this.filter.set({
      timelineDays: this.timelineOptions.find(option => option.default)?.value || null,
      game: this.gameOptions.find(option => option.default)?.value || null,
      playtimeHours: this.playtimeOptions.find(option => option.default)?.value || null
    });
    this.change.emit();
  }
  
  protected updateSelectedTimeline(event: Event) {
    const inputElement = event.target as HTMLInputElement;
    const index = parseInt(inputElement.value, 10);
    this.filter.update(x => ({...x, timelineDays: this.timelineOptions[index].value}));
    this.change.emit();
  }
  
  protected updatePlaytimeHours(time: number | null) {
    this.filter.update(x => ({...x, playtimeHours: time}));
    this.change.emit();
  }
  
  protected updateGame(event: Event) {
    const selectElement = event.target as HTMLSelectElement;
    const value = selectElement.value === 'null' ? null : selectElement.value;
    this.filter.update(x => ({...x, game: value}));
    this.change.emit();
  }
  
  protected getSelectedTimelineIndex(): number {
    return this.timelineOptions.findIndex(option => option.value === this.filter().timelineDays) ?? 0;
  }
  
  protected getCurrentTimelineLabel(): string {
    return this.timelineOptions.find(option => option.value === this.filter()?.timelineDays).label ?? "";
  }
}