import kivy
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.image import Image
from kivy.garden.matplotlib.backend_kivyagg import FigureCanvasKivyAgg
from kivy.core.window import Window
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.clock import Clock
from kivy.uix.popup import Popup

import json
import os
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from plyer import notification
import time
import threading

# Размер окна для тестирования
Window.size = (400, 700)

class SleepTrackerApp(App):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.data_file = 'data/sleep_data.json'
        self.sleep_data = []
        self.tracking_active = False
        self.sleep_start_time = None
        self.tracking_thread = None
        
        # Создаём папку для данных
        if not os.path.exists('data'):
            os.makedirs('data')
        
        # Загружаем данные
        self.load_data()
    
    def load_data(self):
        """Загрузить данные сна из файла"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.sleep_data = json.load(f)
            except:
                self.sleep_data = []
        else:
            self.sleep_data = []
    
    def save_data(self):
        """Сохранить данные сна в файл"""
        os.makedirs('data', exist_ok=True)
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.sleep_data, f, ensure_ascii=False, indent=2)
    
    def start_tracking(self):
        """Начать отслеживание сна"""
        if not self.tracking_active:
            self.tracking_active = True
            self.sleep_start_time = datetime.now()
            self.root.ids.tracking_status.text = f"⏱️ Отслеживание активно\nНачало: {self.sleep_start_time.strftime('%H:%M:%S')}"
            self.root.ids.start_btn.disabled = True
            self.root.ids.stop_btn.disabled = False
            
            # Обновляем время каждую секунду
            self.update_tracking_time()
    
    def update_tracking_time(self):
        """Обновить время отслеживания"""
        if self.tracking_active:
            elapsed = datetime.now() - self.sleep_start_time
            hours = elapsed.seconds // 3600
            minutes = (elapsed.seconds % 3600) // 60
            self.root.ids.elapsed_time.text = f"Прошло времени: {hours}ч {minutes}м"
            Clock.schedule_once(lambda x: self.update_tracking_time(), 1)
    
    def stop_tracking(self, quality=5):
        """Остановить отслеживание сна"""
        if self.tracking_active:
            self.tracking_active = False
            sleep_end_time = datetime.now()
            duration = (sleep_end_time - self.sleep_start_time).total_seconds() / 3600
            
            # Сохраняем данные
            sleep_entry = {
                'date': self.sleep_start_time.strftime('%Y-%m-%d'),
                'start_time': self.sleep_start_time.strftime('%H:%M:%S'),
                'end_time': sleep_end_time.strftime('%H:%M:%S'),
                'duration': round(duration, 2),
                'quality': quality,
                'notes': ''
            }
            
            self.sleep_data.append(sleep_entry)
            self.save_data()
            
            self.root.ids.tracking_status.text = "✅ Сон завершён"
            self.root.ids.start_btn.disabled = False
            self.root.ids.stop_btn.disabled = True
            self.root.ids.elapsed_time.text = "Прошло времени: 0ч 0м"
            
            # Показываем диалог оценки качества
            self.show_quality_dialog()
            
            # Уведомление
            notification.notify(
                title='Sleep Tracker',
                message=f'Сон завершён! Продолжительность: {duration:.1f} часов',
                timeout=5
            )
    
    def show_quality_dialog(self):
        """Диалог для оценки качества сна"""
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        content.add_widget(Label(text='Оцените качество сна (1-10):', size_hint_y=0.3))
        
        spinner = Spinner(
            text='5',
            values=tuple(str(i) for i in range(1, 11)),
            size_hint_y=0.3
        )
        content.add_widget(spinner)
        
        def save_quality(quality):
            if self.sleep_data:
                self.sleep_data[-1]['quality'] = int(quality)
                self.save_data()
            popup.dismiss()
        
        btn_layout = BoxLayout(size_hint_y=0.3, spacing=10)
        btn_layout.add_widget(Button(
            text='Сохранить',
            on_press=lambda x: save_quality(spinner.text)
        ))
        btn_layout.add_widget(Button(
            text='Отмена',
            on_press=lambda x: popup.dismiss()
        ))
        content.add_widget(btn_layout)
        
        popup = Popup(title='Качество сна', content=content, size_hint=(0.9, 0.4))
        popup.open()
    
    def add_manual_sleep(self, date_str, hours, minutes, quality, notes):
        """Добавить время сна вручную"""
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
            duration = hours + minutes / 60
            
            sleep_entry = {
                'date': date_str,
                'start_time': '00:00:00',
                'end_time': f'{hours:02d}:{minutes:02d}:00',
                'duration': round(duration, 2),
                'quality': quality,
                'notes': notes
            }
            
            self.sleep_data.append(sleep_entry)
            self.save_data()
            return True
        except:
            return False
    
    def get_sleep_statistics(self):
        """Получить статистику сна"""
        if not self.sleep_data:
            return {
                'total_nights': 0,
                'avg_duration': 0,
                'avg_quality': 0,
                'best_night': 0,
                'worst_night': 0,
                'this_week': []
            }
        
        total_duration = sum(entry['duration'] for entry in self.sleep_data)
        avg_duration = total_duration / len(self.sleep_data) if self.sleep_data else 0
        avg_quality = sum(entry['quality'] for entry in self.sleep_data) / len(self.sleep_data)
        best_night = max(entry['quality'] for entry in self.sleep_data)
        worst_night = min(entry['quality'] for entry in self.sleep_data)
        
        # Последние 7 дней
        week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        this_week = [e for e in self.sleep_data if e['date'] >= week_ago]
        
        return {
            'total_nights': len(self.sleep_data),
            'avg_duration': round(avg_duration, 2),
            'avg_quality': round(avg_quality, 1),
            'best_night': best_night,
            'worst_night': worst_night,
            'this_week': this_week
        }
    
    def build(self):
        """Построить интерфейс приложения"""
        # Главный контейнер
        main_layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        # TabbedPanel для навигации
        tabbed = TabbedPanel(do_default_tab=False)
        
        # Tab 1: Отслеживание
        tab1 = TabbedPanelItem(text='Отслеживание')
        tracking_layout = BoxLayout(orientation='vertical', spacing=15, padding=15)
        
        title = Label(text='🌙 Отслеживание сна', size_hint_y=0.1, bold=True, font_size='20sp')
        tracking_layout.add_widget(title)
        
        status = Label(text='✋ Готово к отслеживанию', size_hint_y=0.2, font_size='14sp')
        status.id = 'tracking_status'
        tracking_layout.add_widget(status)
        
        elapsed = Label(text='Прошло времени: 0ч 0м', size_hint_y=0.1, font_size='12sp')
        elapsed.id = 'elapsed_time'
        tracking_layout.add_widget(elapsed)
        
        btn_layout = GridLayout(cols=2, spacing=10, size_hint_y=0.15)
        start_btn = Button(text='▶️ Начать', size_hint_x=0.5)
        start_btn.id = 'start_btn'
        start_btn.bind(on_press=lambda x: self.start_tracking())
        btn_layout.add_widget(start_btn)
        
        stop_btn = Button(text='⏹️ Завершить', disabled=True, size_hint_x=0.5)
        stop_btn.id = 'stop_btn'
        stop_btn.bind(on_press=lambda x: self.show_quality_dialog_on_stop())
        btn_layout.add_widget(stop_btn)
        
        tracking_layout.add_widget(btn_layout)
        
        # Форма для ручного добавления
        tracking_layout.add_widget(Label(text='Добавить сон вручную:', size_hint_y=0.05, bold=True))
        
        form_layout = GridLayout(cols=2, spacing=10, size_hint_y=0.35)
        
        form_layout.add_widget(Label(text='Дата (YYYY-MM-DD):', size_hint_x=0.5))
        date_input = TextInput(multiline=False, hint_text='2025-12-23', size_hint_x=0.5)
        form_layout.add_widget(date_input)
        
        form_layout.add_widget(Label(text='Часы сна:', size_hint_x=0.5))
        hours_input = TextInput(multiline=False, hint_text='8', input_filter='int', size_hint_x=0.5)
        form_layout.add_widget(hours_input)
        
        form_layout.add_widget(Label(text='Минуты:', size_hint_x=0.5))
        minutes_input = TextInput(multiline=False, hint_text='30', input_filter='int', size_hint_x=0.5)
        form_layout.add_widget(minutes_input)
        
        form_layout.add_widget(Label(text='Качество (1-10):', size_hint_x=0.5))
        quality_input = TextInput(multiline=False, hint_text='7', input_filter='int', size_hint_x=0.5)
        form_layout.add_widget(quality_input)
        
        tracking_layout.add_widget(form_layout)
        
        add_btn = Button(text='✅ Добавить запись', size_hint_y=0.1)
        def add_manual():
            try:
                date = date_input.text or datetime.now().strftime('%Y-%m-%d')
                hours = int(hours_input.text or 0)
                minutes = int(minutes_input.text or 0)
                quality = int(quality_input.text or 5)
                
                if self.add_manual_sleep(date, hours, minutes, quality, ''):
                    date_input.text = ''
                    hours_input.text = ''
                    minutes_input.text = ''
                    quality_input.text = ''
                    self.show_status_popup('✅ Запись добавлена!')
                else:
                    self.show_status_popup('❌ Ошибка при добавлении')
            except:
                self.show_status_popup('❌ Проверьте введённые данные')
        
        add_btn.bind(on_press=lambda x: add_manual())
        tracking_layout.add_widget(add_btn)
        
        tab1.content = tracking_layout
        tabbed.add_widget(tab1)
        
        # Tab 2: История
        tab2 = TabbedPanelItem(text='История')
        history_layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        scroll = ScrollView()
        history_list = BoxLayout(orientation='vertical', size_hint_y=None, spacing=10)
        history_list.bind(minimum_height=history_list.setter('height'))
        
        def update_history():
            history_list.clear_widgets()
            if not self.sleep_data:
                history_list.add_widget(Label(text='Нет записей', size_hint_y=None, height=50))
            else:
                for entry in reversed(self.sleep_data[-20:]):  # Последние 20 записей
                    record = Label(
                        text=f"{entry['date']} | {entry['duration']}ч | ⭐ {entry['quality']}/10",
                        size_hint_y=None,
                        height=40,
                        font_size='12sp'
                    )
                    history_list.add_widget(record)
        
        update_history()
        scroll.add_widget(history_list)
        history_layout.add_widget(scroll)
        
        refresh_btn = Button(text='🔄 Обновить', size_hint_y=0.1)
        refresh_btn.bind(on_press=lambda x: update_history())
        history_layout.add_widget(refresh_btn)
        
        tab2.content = history_layout
        tabbed.add_widget(tab2)
        
        # Tab 3: Статистика
        tab3 = TabbedPanelItem(text='Статистика')
        stats_layout = BoxLayout(orientation='vertical', padding=10, spacing=10)
        
        stats_text = Label(text='Загрузка статистики...', size_hint_y=0.4)
        stats_layout.add_widget(stats_text)
        
        graph_layout = BoxLayout(size_hint_y=0.5)
        
        def update_stats():
            stats = self.get_sleep_statistics()
            stats_info = f"""
📊 СТАТИСТИКА СНА

Всего ночей: {stats['total_nights']}
Средняя длительность: {stats['avg_duration']}ч
Средняя оценка: {stats['avg_quality']}/10
Лучшая ночь: {stats['best_night']}/10
Худшая ночь: {stats['worst_night']}/10
            """
            stats_text.text = stats_info
            
            # График
            graph_layout.clear_widgets()
            try:
                fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8, 4))
                
                if stats['this_week']:
                    dates = [e['date'] for e in stats['this_week']]
                    durations = [e['duration'] for e in stats['this_week']]
                    qualities = [e['quality'] for e in stats['this_week']]
                    
                    ax1.plot(dates, durations, marker='o', color='#0e7490', linewidth=2)
                    ax1.set_title('Продолжительность сна (7 дней)', fontsize=10)
                    ax1.set_ylabel('Часы')
                    ax1.tick_params(axis='x', rotation=45)
                    
                    ax2.bar(dates, qualities, color='#2b8894', alpha=0.7)
                    ax2.set_title('Качество сна (7 дней)', fontsize=10)
                    ax2.set_ylabel('Оценка')
                    ax2.tick_params(axis='x', rotation=45)
                    
                    plt.tight_layout()
                else:
                    ax1.text(0.5, 0.5, 'Нет данных', ha='center', va='center')
                    ax2.text(0.5, 0.5, 'Нет данных', ha='center', va='center')
                
                graph_layout.add_widget(FigureCanvasKivyAgg(fig))
            except:
                graph_layout.add_widget(Label(text='Не удалось загрузить график'))
        
        update_stats()
        stats_layout.add_widget(graph_layout)
        
        refresh_stats_btn = Button(text='🔄 Обновить', size_hint_y=0.1)
        refresh_stats_btn.bind(on_press=lambda x: update_stats())
        stats_layout.add_widget(refresh_stats_btn)
        
        tab3.content = stats_layout
        tabbed.add_widget(tab3)
        
        main_layout.add_widget(tabbed)
        
        # Сохраняем ссылки на элементы интерфейса
        self.root = main_layout
        self.root.ids = {
            'tracking_status': status,
            'elapsed_time': elapsed,
            'start_btn': start_btn,
            'stop_btn': stop_btn
        }
        
        return main_layout
    
    def show_quality_dialog_on_stop(self):
        """Показать диалог качества при остановке"""
        self.stop_tracking()
    
    def show_status_popup(self, message):
        """Показать всплывающее сообщение"""
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        content.add_widget(Label(text=message))
        btn = Button(text='ОК', size_hint_y=0.3)
        popup = Popup(title='', content=content, size_hint=(0.8, 0.3))
        btn.bind(on_press=popup.dismiss)
        content.add_widget(btn)
        popup.open()

if __name__ == '__main__':
    app = SleepTrackerApp()
    app.run()
