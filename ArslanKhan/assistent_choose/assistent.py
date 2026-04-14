import speech_recognition as sr
import pyttsx3
import os
import subprocess
import webbrowser
import pyautogui
import time

class VoiceAssistant:
    def __init__(self):
        # Инициализация распознавания речи
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        
        # Инициализация синтеза речи
        self.tts_engine = pyttsx3.init()
        self.tts_engine.setProperty('rate', 150)  # Скорость речи
        
        # Настройка голоса (русский)
        voices = self.tts_engine.getProperty('voices')
        for voice in voices:
            if 'russian' in voice.name.lower():
                self.tts_engine.setProperty('voice', voice.id)
                break
        
        # База данных файлов и приложений
        self.file_associations = {
            'документ': ['doc', 'docx', 'txt', 'pdf'],
            'изображение': ['jpg', 'jpeg', 'png', 'gif'],
            'музыка': ['mp3', 'wav', 'ogg'],
            'видео': ['mp4', 'avi', 'mkv']
        }
        
        print("Ассистент инициализирован. Скажите 'открой файл' для начала работы.")

    def speak(self, text):
        """Произносит текст"""
        print(f"Ассистент: {text}")
        self.tts_engine.say(text)
        self.tts_engine.runAndWait()

    def listen(self):
        """Слушает и распознает речь"""
        try:
            with self.microphone as source:
                print("Слушаю...")
                self.recognizer.adjust_for_ambient_noise(source)
                audio = self.recognizer.listen(source, timeout=5)
            
            print("Распознаю...")
            text = self.recognizer.recognize_google(audio, language="ru-RU")
            print(f"Вы сказали: {text}")
            return text.lower()
        
        except sr.UnknownValueError:
            self.speak("Извините, я не понял что вы сказали")
            return ""
        except sr.RequestError:
            self.speak("Ошибка подключения к сервису распознавания")
            return ""
        except sr.WaitTimeoutError:
            return ""

    def find_file(self, filename):
        """Ищет файл в системе"""
        # Поиск в домашней директории и на рабочем столе
        search_paths = [
            os.path.expanduser("~"),
            os.path.join(os.path.expanduser("~"), "Desktop"),
            os.path.join(os.path.expanduser("~"), "Documents"),
            os.path.join(os.path.expanduser("~"), "Downloads")
        ]
        
        for path in search_paths:
            for root, dirs, files in os.walk(path):
                for file in files:
                    if filename.lower() in file.lower():
                        return os.path.join(root, file)
        return None

    def open_file(self, file_path):
        """Открывает файл с помощью ассоциированной программы"""
        try:
            if os.name == 'nt':  # Windows
                os.startfile(file_path)
            else:  # macOS/Linux
                subprocess.run(['open', file_path] if os.name == 'posix' else ['xdg-open', file_path])
            return True
        except Exception as e:
            print(f"Ошибка при открытии файла: {e}")
            return False

    def process_command(self, command):
        """Обрабатывает голосовые команды"""
        if not command:
            return
        
        # Команда открытия файла
        if any(word in command for word in ['открой', 'открыть', 'запусти']):
            if 'файл' in command:
                self.speak("Какой файл вы хотите открыть?")
                file_request = self.listen()
                
                if file_request:
                    # Извлекаем имя файла из запроса
                    file_name = self.extract_filename(file_request)
                    if file_name:
                        self.speak(f"Ищу файл {file_name}")
                        file_path = self.find_file(file_name)
                        
                        if file_path:
                            self.speak(f"Найден файл: {os.path.basename(file_path)}. Открываю.")
                            if self.open_file(file_path):
                                self.speak("Файл успешно открыт!")
                            else:
                                self.speak("Не удалось открыть файл")
                        else:
                            self.speak(f"Файл {file_name} не найден")
                    else:
                        self.speak("Пожалуйста, уточните название файла")
        
        # Открытие приложений
        elif 'блокнот' in command:
            self.open_application('notepad')
        elif 'калькулятор' in command:
            self.open_application('calc')
        elif 'браузер' in command:
            webbrowser.open('https://google.com')
        
        # Команды управления
        elif 'стоп' in command or 'выход' in command:
            self.speak("До свидания!")
            exit()
        
        elif 'помощь' in command:
            self.show_help()

    def extract_filename(self, text):
        """Извлекает имя файла из текста"""
        # Убираем служебные слова
        stop_words = ['открой', 'открыть', 'файл', 'пожалуйста', 'мне', 'хочу']
        words = text.split()
        filename_words = [word for word in words if word not in stop_words]
        
        return ' '.join(filename_words) if filename_words else None

    def open_application(self, app_name):
        """Открывает приложения"""
        try:
            if os.name == 'nt':  # Windows
                os.system(f'start {app_name}')
            else:  # macOS/Linux
                subprocess.run([app_name])
            self.speak(f"Открываю {app_name}")
        except Exception as e:
            self.speak(f"Не удалось открыть {app_name}")

    def show_help(self):
        """Показывает список команд"""
        help_text = """
        Доступные команды:
        - "Открой файл [название]" - поиск и открытие файла
        - "Блокнот" - открытие блокнота
        - "Калькулятор" - открытие калькулятора
        - "Браузер" - открытие браузера
        - "Стоп" или "Выход" - завершение работы
        - "Помощь" - показать эту справку
        """
        print(help_text)
        self.speak("Доступные команды: открыть файл, блокнот, калькулятор, браузер, стоп, помощь")

    def run(self):
        """Основной цикл работы ассистента"""
        self.speak("Голосовой помощник запущен. Скажите 'открой файл' или 'помощь' для списка команд.")
        
        while True:
            command = self.listen()
            self.process_command(command)

# Установка необходимых библиотек
def install_requirements():
    requirements = [
        'speechrecognition',
        'pyttsx3',
        'pyaudio',
        'pyautogui'
    ]
    
    import subprocess
    import sys
    
    for package in requirements:
        try:
            __import__(package)
        except ImportError:
            print(f"Установка {package}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])

if __name__ == "__main__":
    print("Установка зависимостей...")
    install_requirements()
    
    print("Запуск помощника...")
    assistant = VoiceAssistant()
    assistant.run()