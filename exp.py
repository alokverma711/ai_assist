import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import threading
import pyttsx3
import datetime
import wikipedia
import webbrowser
import os
import sys
import requests
import random
import subprocess
import time
import ast
import urllib.parse
import traceback

# Try to import speech recognition
try:
    import speech_recognition as sr
    import pyaudio
    MIC_AVAILABLE = True
    print("✓ Speech Recognition libraries loaded successfully")
except ImportError as e:
    MIC_AVAILABLE = False
    print(f"✗ Speech Recognition not available: {e}")
    print("Install: pip install SpeechRecognition pyaudio")

try:
    import psutil
    PSUTIL_AVAILABLE = True
except Exception:
    PSUTIL_AVAILABLE = False

try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = True
except Exception:
    PYAUTOGUI_AVAILABLE = False


class PersonalAssistant:
    def __init__(self, root):
        self.root = root
        self.root.title("Personal Assistant")
        self.root.geometry("900x700")
        self.root.configure(bg="#1a1a2e")

        # Initialize components
        self.engine = pyttsx3.init()
        self.setup_voice()

        # Initialize speech recognizer
        if MIC_AVAILABLE:
            try:
                self.recognizer = sr.Recognizer()
                # Test microphone configuration (do not block for long)
                try:
                    with sr.Microphone() as source:
                        print("Testing microphone availability...")
                        self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                        self.recognizer.energy_threshold = 300
                        self.recognizer.dynamic_energy_threshold = True
                        self.recognizer.pause_threshold = 0.8
                        print("✓ Microphone configured successfully")
                    self.mic_working = True
                except Exception as e:
                    print(f"✗ Microphone access/config error: {e}")
                    self.mic_working = False
                    # avoid showing a messagebox at module init in some environments
            except Exception as e:
                print(f"✗ Speech recognizer init error: {e}")
                self.mic_working = False
        else:
            self.mic_working = False

        self.is_listening = False
        self.user_name = "User"
        self.location = "Dhanbad"

        # Create GUI
        self.create_gui()

        # Greet user
        greeting = "Hello! I'm your Nova."
        if not self.mic_working:
            greeting += " Microphone not available. Please use text input."

        self.add_message("Nova", greeting)
        threading.Thread(target=self.speak, args=(greeting,), daemon=True).start()

    def setup_voice(self):
        """Configure voice settings"""
        try:
            voices = self.engine.getProperty('voices') or []
            # Try female voice first, fallback to first available
            if len(voices) > 1:
                self.engine.setProperty('voice', voices[1].id)
            elif len(voices) == 1:
                self.engine.setProperty('voice', voices[0].id)

            self.engine.setProperty('rate', 175)
            self.engine.setProperty('volume', 1.0)
            print("✓ Voice engine configured")
        except Exception as e:
            print(f"✗ Voice setup error: {e}")

    def create_gui(self):
        """Create the GUI interface"""

        # Header Frame
        header_frame = tk.Frame(self.root, bg="#16213e", height=80)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)

        # Title
        title_label = tk.Label(
            header_frame,
            text="🎤 PERSONAL Assistance",
            font=("Arial", 24, "bold"),
            fg="#00d9ff",
            bg="#16213e",
        )
        title_label.pack(pady=15)

        # Status Frame
        status_frame = tk.Frame(self.root, bg="#0f3460", height=40)
        status_frame.pack(fill=tk.X)
        status_frame.pack_propagate(False)

        self.status_label = tk.Label(
            status_frame, text="● Ready", font=("Arial", 12), fg="#00ff00", bg="#0f3460"
        )
        self.status_label.pack(side=tk.LEFT, padx=20, pady=5)

        # Microphone status
        mic_status = "🎤 Mic: " + ("ON" if self.mic_working else "OFF")
        mic_color = "#00ff00" if self.mic_working else "#ff0000"
        self.mic_status_label = tk.Label(
            status_frame, text=mic_status, font=("Arial", 10), fg=mic_color, bg="#0f3460"
        )
        self.mic_status_label.pack(side=tk.LEFT, padx=10)

        self.time_label = tk.Label(
            status_frame, text="", font=("Arial", 12), fg="#ffffff", bg="#0f3460"
        )
        self.time_label.pack(side=tk.RIGHT, padx=20, pady=5)
        self.update_time()

        # Main Container
        main_frame = tk.Frame(self.root, bg="#1a1a2e")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # Chat Display
        chat_frame = tk.Frame(main_frame, bg="#1a1a2e")
        chat_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))

        self.chat_display = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            font=("Arial", 11),
            bg="#0f3460",
            fg="#ffffff",
            insertbackground="white",
            relief=tk.FLAT,
            padx=10,
            pady=10,
        )
        self.chat_display.pack(fill=tk.BOTH, expand=True)
        self.chat_display.config(state=tk.DISABLED)

        # Input Frame
        input_frame = tk.Frame(main_frame, bg="#1a1a2e")
        input_frame.pack(fill=tk.X, pady=(0, 10))

        self.input_field = tk.Entry(
            input_frame,
            font=("Arial", 12),
            bg="#0f3460",
            fg="#ffffff",
            insertbackground="white",
            relief=tk.FLAT,
            bd=5,
        )
        self.input_field.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        self.input_field.bind("<Return>", lambda e: self.process_text_input())
        self.input_field.focus()

        send_btn = tk.Button(
            input_frame,
            text="Send",
            font=("Arial", 11, "bold"),
            bg="#00d9ff",
            fg="#000000",
            relief=tk.FLAT,
            command=self.process_text_input,
            cursor="hand2",
            width=10,
            height=1,
        )
        send_btn.pack(side=tk.LEFT)

        # Control Buttons Frame
        control_frame = tk.Frame(main_frame, bg="#1a1a2e")
        control_frame.pack(fill=tk.X)

        # Buttons
        buttons = [
            ("🎤 Voice Input", self.start_voice_input, "#4CAF50"),
            ("🔴 Stop", self.stop_listening, "#f44336"),
            ("🧪 Test Mic", self.test_microphone, "#9C27B0"),
            ("📋 Commands", self.show_commands, "#2196F3"),
            ("❌ Clear", self.clear_chat, "#FF5722"),
        ]

        for text, command, color in buttons:
            btn = tk.Button(
                control_frame,
                text=text,
                font=("Arial", 10, "bold"),
                bg=color,
                fg="#ffffff",
                relief=tk.FLAT,
                command=command,
                cursor="hand2",
                width=12,
            )
            btn.pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)

    def update_time(self):
        """Update time display"""
        current_time = datetime.datetime.now().strftime("%I:%M:%S %p")
        self.time_label.config(text=current_time)
        self.root.after(1000, self.update_time)

    def add_message(self, sender, message):
        """Add message to chat display"""
        self.chat_display.config(state=tk.NORMAL)

        timestamp = datetime.datetime.now().strftime("%I:%M %p")

        if sender == "You":
            self.chat_display.insert(tk.END, f"\n[{timestamp}] 👤 You:\n", "user")
            self.chat_display.insert(tk.END, f"{message}\n", "user_msg")
        elif sender == "System":
            self.chat_display.insert(tk.END, f"\n[{timestamp}] ⚙️ System:\n", "system")
            self.chat_display.insert(tk.END, f"{message}\n", "system_msg")
        else:
            # default label is Nova
            self.chat_display.insert(tk.END, f"\n[{timestamp}] 🤖 Nova:\n", "Nova")
            self.chat_display.insert(tk.END, f"{message}\n", "Nova_msg")

        # Configure tags
        self.chat_display.tag_config("user", foreground="#00ff00", font=("Arial", 10, "bold"))
        self.chat_display.tag_config("user_msg", foreground="#ffffff")
        self.chat_display.tag_config("Nova", foreground="#00d9ff", font=("Arial", 10, "bold"))
        self.chat_display.tag_config("Nova_msg", foreground="#ffffff")
        self.chat_display.tag_config("system", foreground="#ffff00", font=("Arial", 10, "bold"))
        self.chat_display.tag_config("system_msg", foreground="#ffff00")

        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)

    def speak(self, text):
        """Text to speech"""
        try:
            self.engine.say(text)
            self.engine.runAndWait()
        except Exception as e:
            print(f"Speech error: {e}")

    def set_status(self, status, color="#00ff00"):
        """Update status display"""
        self.status_label.config(text=f"● {status}", fg=color)

    def test_microphone(self):
        """Test microphone functionality"""
        if not MIC_AVAILABLE:
            messagebox.showerror(
                "Error", "SpeechRecognition not installed!\n\nInstall:\npip install SpeechRecognition pyaudio"
            )
            return

        try:
            self.add_message("System", "Testing microphone... Please say something!")
            self.set_status("Testing Mic...", "#ffff00")

            with sr.Microphone() as source:
                self.add_message("System", "Listening for 3 seconds...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self.recognizer.listen(source, timeout=3, phrase_time_limit=5)

                self.add_message("System", "Processing audio...")
                text = self.recognizer.recognize_google(audio, language="en-in")

                self.add_message("System", f"✓ SUCCESS! I heard: '{text}'")
                self.add_message("Nova", "Your microphone is working perfectly!")
                self.mic_working = True
                self.mic_status_label.config(text="🎤 Mic: ON", fg="#00ff00")

        except sr.WaitTimeoutError:
            self.add_message("System", "✗ No speech detected in 3 seconds")
            messagebox.showwarning(
                "Timeout",
                "No speech detected!\n\nMake sure:\n• Microphone is connected\n• Volume is up\n• Microphone is not muted",
            )
        except sr.UnknownValueError:
            self.add_message("System", "✗ Could not understand audio")
            messagebox.showwarning(
                "Recognition Failed",
                "Could not understand the audio.\n\nTry:\n• Speaking louder\n• Moving closer to mic\n• Reducing background noise",
            )
        except sr.RequestError as e:
            self.add_message("System", f"✗ API Error: {e}")
            messagebox.showerror("API Error", f"Speech recognition service error:\n{e}\n\nCheck your internet connection!")
        except Exception as e:
            self.add_message("System", f"✗ Error: {str(e)}")
            messagebox.showerror(
                "Microphone Error",
                f"Error: {str(e)}\n\nTry:\n1. Reconnect microphone\n2. Check OS sound settings\n3. Grant microphone permissions",
            )
            print(traceback.format_exc())
        finally:
            self.set_status("Ready", "#00ff00")

    def start_voice_input(self):
        """Start listening for voice input"""
        if not MIC_AVAILABLE:
            messagebox.showerror(
                "Error", "SpeechRecognition not installed!\n\nInstall:\npip install SpeechRecognition pyaudio"
            )
            self.add_message("Nova", "Please install required libraries or use text input.")
            return

        if not self.mic_working:
            result = messagebox.askyesno("Microphone Issue", "Microphone might not be working.\n\nDo you want to test it first?")
            if result:
                self.test_microphone()
                return

        if self.is_listening:
            self.add_message("Nova", "Already listening! Please speak now.")
            return

        self.is_listening = True
        self.set_status("🎤 Listening... Speak now!", "#ffff00")
        self.add_message("System", "🎤 Listening... Speak your command!")
        threading.Thread(target=self.listen_voice, daemon=True).start()

    def stop_listening(self):
        """Stop listening"""
        self.is_listening = False
        self.set_status("Ready", "#00ff00")
        self.add_message("System", "Stopped listening.")

    def listen_voice(self):
        """Listen for voice input"""
        try:
            with sr.Microphone() as source:
                # Adjust for ambient noise
                print("Adjusting for ambient noise...")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)

                print("Listening for speech...")
                # Listen with longer timeout
                audio = self.recognizer.listen(source, timeout=10, phrase_time_limit=10)

                self.set_status("🔄 Processing...", "#ff9800")
                self.add_message("System", "🔄 Processing your speech...")

                print("Recognizing speech...")
                query = self.recognizer.recognize_google(audio, language="en-in")

                print(f"Recognized: {query}")
                self.add_message("You", query)
                # process_command may call ui updates; run in main loop or separate thread - keep in thread
                self.process_command(query.lower())

        except sr.WaitTimeoutError:
            self.add_message("System", "⏱️ Timeout - No speech detected in 10 seconds")
            self.add_message("Nova", "I didn't hear anything. Please try again or use text input.")
        except sr.UnknownValueError:
            self.add_message("System", "❌ Could not understand the audio")
            self.add_message("Nova", "Sorry, I couldn't understand. Please speak clearly or use text input.")
        except sr.RequestError as e:
            self.add_message("System", f"❌ API Error: {str(e)}")
            self.add_message("Nova", "Speech service error. Please check your internet connection.")
        except Exception as e:
            self.add_message("System", f"❌ Error: {str(e)}")
            self.add_message("Nova", f"An error occurred. Please try text input.")
            print("Voice input error:", e)
            print(traceback.format_exc())
        finally:
            self.is_listening = False
            self.set_status("Ready", "#00ff00")

    def process_text_input(self):
        """Process text input from entry field"""
        query = self.input_field.get().strip()
        if query:
            self.add_message("You", query)
            self.input_field.delete(0, tk.END)
            threading.Thread(target=self.process_command, args=(query.lower(),), daemon=True).start()

    def process_command(self, query):
        """Process commands"""
        try:
            q = query.lower()

            # Time
            if "time" in q and "timer" not in q:
                current_time = datetime.datetime.now().strftime("%I:%M %p")
                response = f"The time is {current_time}"
                self.add_message("Nova", response)
                self.speak(response)
                return

            # Date
            if "date" in q or ("what" in q and "today" in q):
                date = datetime.datetime.now().strftime("%A, %B %d, %Y")
                response = f"Today is {date}"
                self.add_message("Nova", response)
                self.speak(response)
                return

            # Weather
            if "weather" in q:
                self.get_weather()
                return

            # Wikipedia
            if "wikipedia" in q or q.startswith("who is") or q.startswith("what is"):
                self.search_wikipedia(q)
                return

            # Web search
            if q.startswith("search") or "google" in q:
                self.search_web(q)
                return

            # Open websites (priority)
            if "open" in q and any(site in q for site in ["youtube", "google", "gmail", "facebook", "twitter", "instagram", "linkedin", "github"]):
                self.open_website(q)
                return

            # Open applications
            if any(k in q for k in ["open ", "launch ", "start "]):
                # avoid catching "open website" again - above handles known websites
                self.open_application(q)
                return

            # Screenshot
            if "screenshot" in q or "screen capture" in q:
                self.take_screenshot()
                return

            # System info
            # clearer condition: check for "system" OR (("cpu" or "memory") and ("info" or "status"))
            if "system" in q or (("cpu" in q or "memory" in q or "disk" in q) and ("info" in q or "status" in q)):
                self.get_system_info()
                return

            # Volume control
            if "volume" in q or any(v in q for v in ["mute", "unmute", "louder", "increase", "decrease", "lower"]):
                self.control_volume(q)
                return

            # Jokes
            if "joke" in q:
                self.tell_joke()
                return

            # Calculator - try pattern or digits/operators
            if any(word in q for word in ["calculate", "plus", "minus", "times", "divided"]) or (("what" in q or "how much" in q) and any(c.isdigit() for c in q)):
                self.calculate(q)
                return

            # Battery
            if "battery" in q:
                self.get_battery_status()
                return

            # Help
            if "help" in q or "what can you do" in q:
                self.show_all_commands()
                return

            # Greeting
            if any(word in q for word in ["hello", "hi", "hey"]):
                responses = ["Hello! How can I help you?", "Hi there! What do you need?", "Hey! I'm here to assist you!"]
                response = random.choice(responses)
                self.add_message("Nova", response)
                self.speak(response)
                return

            # Exit
            if any(word in q for word in ["exit", "quit", "close"]):
                response = "Goodbye! Have a great day!"
                self.add_message("Nova", response)
                self.speak(response)
                # destroy safely on main thread
                self.root.after(1200, self.root.destroy)
                return

            # Default fallback
            response = "I'm not sure how to help with that. Say 'help' to see what I can do."
            self.add_message("Nova", response)
            self.speak(response)
        except Exception as e:
            self.add_message("System", f"Error processing command: {e}")
            print("process_command error:", e)
            print(traceback.format_exc())

    def get_weather(self):
        """Get weather information"""
        try:
            # encode location safely
            loc = urllib.parse.quote_plus(self.location)
            url = f"http://wttr.in/{loc}?format=j1"
            response = requests.get(url, timeout=6)
            data = response.json()

            current = data["current_condition"][0]
            temp = current.get("temp_C", "N/A")
            desc = current.get("weatherDesc", [{"value": "N/A"}])[0].get("value", "N/A")
            humidity = current.get("humidity", "N/A")

            weather_info = f"Weather in {self.location}: {desc}, Temperature: {temp}°C, Humidity: {humidity}%"
            self.add_message("Nova", weather_info)
            self.speak(f"The weather in {self.location} is {desc} with a temperature of {temp} degrees celsius")
        except Exception as e:
            self.add_message("Nova", "Sorry, couldn't fetch weather information.")
            print("Weather error:", e)
            print(traceback.format_exc())

    def search_wikipedia(self, query):
        """Search Wikipedia"""
        try:
            q = query.replace("wikipedia", "").replace("who is", "").replace("what is", "").replace("search", "").strip()
            if not q:
                self.add_message("Nova", "What should I search on Wikipedia?")
                return
            self.add_message("System", f"Searching Wikipedia for: {q}")
            result = wikipedia.summary(q, sentences=2)
            self.add_message("Nova", f"According to Wikipedia: {result}")
            # speak shorter messages to avoid very long TTS
            self.speak("According to Wikipedia")
            threading.Thread(target=self.speak, args=(result,), daemon=True).start()
        except wikipedia.exceptions.DisambiguationError as e:
            self.add_message("Nova", "Multiple results found. Please be more specific.")
            print("Wikidisambig:", e)
        except wikipedia.exceptions.PageError:
            self.add_message("Nova", "Sorry, couldn't find that on Wikipedia.")
        except Exception as e:
            self.add_message("Nova", "Sorry, Wikipedia search failed.")
            print("Wikipedia error:", e)
            print(traceback.format_exc())

    def search_web(self, query):
        """Search on Google"""
        try:
            q = query
            # remove leading keywords
            for pat in ("search for", "search", "google for", "google"):
                if q.startswith(pat):
                    q = q[len(pat):].strip()
            q = q.strip()
            if q:
                self.add_message("Nova", f"Searching Google for: {q}")
                encoded = urllib.parse.quote_plus(q)
                webbrowser.open(f"https://www.google.com/search?q={encoded}")
                self.speak(f"Searching for {q}")
            else:
                self.add_message("Nova", "What should I search for?")
        except Exception as e:
            self.add_message("Nova", "Failed to start web search.")
            print("search_web error:", e)
            print(traceback.format_exc())

    def open_website(self, query):
        """Open websites"""
        websites = {
            "youtube": "https://youtube.com",
            "google": "https://google.com",
            "gmail": "https://gmail.com",
            "facebook": "https://facebook.com",
            "twitter": "https://twitter.com",
            "instagram": "https://instagram.com",
            "github": "https://github.com",
            "linkedin": "https://www.linkedin.com",
        }

        for site, url in websites.items():
            if site in query:
                try:
                    self.add_message("Nova", f"Opening {site}")
                    self.speak(f"Opening {site}")
                    webbrowser.open(url)
                except Exception as e:
                    self.add_message("Nova", f"Failed to open {site}: {e}")
                    print("open_website error:", e)
                return
        self.add_message("Nova", "Website not recognized.")

    def open_application(self, query):
        """Open applications"""
        try:
            apps = {
                "notepad": "notepad.exe",
                "calculator": "calc.exe",
                "paint": "mspaint.exe",
                "chrome": "chrome.exe",
                "edge": "msedge.exe",
                "explorer": "explorer.exe",
                "task manager": "taskmgr.exe",
                "control panel": "control.exe",
                "cmd": "cmd.exe",
                "command prompt": "cmd.exe",
            }

            for app_keyword, exe in apps.items():
                if app_keyword in query:
                    try:
                        self.add_message("Nova", f"Opening {app_keyword}")
                        self.speak(f"Opening {app_keyword}")
                        # Use start on Windows, otherwise fallback to os.startfile or subprocess
                        if sys.platform.startswith("win"):
                            os.system(f"start {exe}")
                        else:
                            # attempt to open executable by name on other systems (best-effort)
                            subprocess.Popen([exe])
                    except Exception as e:
                        self.add_message("Nova", f"Error opening {app_keyword}: {e}")
                        print("open_application error:", e)
                    return

            self.add_message("Nova", "I don't know how to open that application.")
        except Exception as e:
            self.add_message("Nova", f"Error opening application: {str(e)}")
            print("open_application outer error:", e)
            print(traceback.format_exc())

    def take_screenshot(self):
        """Take screenshot"""
        if not PYAUTOGUI_AVAILABLE:
            self.add_message("Nova", "Screenshot feature not available. Install: pip install pyautogui pillow")
            return

        try:
            screenshot = pyautogui.screenshot()
            filename = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            screenshot.save(filename)
            self.add_message("Nova", f"Screenshot saved as {filename}")
            self.speak("Screenshot taken successfully")
        except Exception as e:
            self.add_message("Nova", f"Error taking screenshot: {str(e)}")
            print("take_screenshot error:", e)
            print(traceback.format_exc())

    def get_system_info(self):
        """Get system information"""
        if not PSUTIL_AVAILABLE:
            self.add_message("Nova", "System info not available. Install: pip install psutil")
            return

        try:
            cpu = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory().percent
            disk = psutil.disk_usage("/").percent

            info = f"System Information:\n• CPU Usage: {cpu}%\n• Memory Usage: {memory}%\n• Disk Usage: {disk}%"
            self.add_message("Nova", info)
            self.speak(f"CPU usage is {cpu} percent, Memory usage is {memory} percent")
        except Exception as e:
            self.add_message("Nova", f"Error getting system info: {str(e)}")
            print("get_system_info error:", e)
            print(traceback.format_exc())

    def control_volume(self, query):
        """Control system volume"""
        if not PYAUTOGUI_AVAILABLE:
            self.add_message("Nova", "Volume control not available. Install: pip install pyautogui")
            return

        try:
            if "mute" in query and "unmute" not in query:
                pyautogui.press("volumemute")
                self.add_message("Nova", "Volume muted")
                self.speak("Volume muted")
            elif "unmute" in query:
                pyautogui.press("volumemute")
                self.add_message("Nova", "Volume unmuted")
                self.speak("Volume unmuted")
            elif "up" in query or "increase" in query or "louder" in query:
                for _ in range(5):
                    pyautogui.press("volumeup")
                self.add_message("Nova", "Volume increased")
                self.speak("Volume increased")
            elif "down" in query or "decrease" in query or "lower" in query:
                for _ in range(5):
                    pyautogui.press("volumedown")
                self.add_message("Nova", "Volume decreased")
                self.speak("Volume decreased")
            else:
                self.add_message("Nova", "Volume command not recognized.")
        except Exception as e:
            self.add_message("Nova", f"Error controlling volume: {str(e)}")
            print("control_volume error:", e)
            print(traceback.format_exc())

    def tell_joke(self):
        """Tell a joke"""
        jokes = [
            "Why don't scientists trust atoms? Because they make up everything!",
            "Why did the programmer quit his job? Because he didn't get arrays!",
            "What's a computer's favorite snack? Microchips!",
            "Why was the computer cold? It left its Windows open!",
            "What do you call a bear with no teeth? A gummy bear!",
            "Why don't eggs tell jokes? They'd crack each other up!",
        ]
        joke = random.choice(jokes)
        self.add_message("Nova", joke)
        self.speak(joke)

    def safe_eval(self, expr: str):
        """
        Safely evaluate arithmetic expressions using ast.
        Supports: + - * / // % ** parentheses and numbers.
        Raises ValueError on unsafe nodes.
        """
        try:
            node = ast.parse(expr, mode="eval")

            allowed_nodes = (
                ast.Expression,
                ast.BinOp,
                ast.UnaryOp,
                ast.Num,
                ast.Constant,  # for Python 3.8+
                ast.Add,
                ast.Sub,
                ast.Mult,
                ast.Div,
                ast.Pow,
                ast.Mod,
                ast.FloorDiv,
                ast.USub,
                ast.UAdd,
                ast.Load,
                ast.Call,  # not allowed: will be blocked below
                ast.Tuple,
                ast.List,
                ast.Subscript,
                ast.Name,
            )

            # Walk and validate
            for n in ast.walk(node):
                # Reject any Name or Call usage to avoid execution
                if isinstance(n, ast.Call) or isinstance(n, ast.Name) or isinstance(n, ast.Subscript) or isinstance(n, ast.Attribute):
                    raise ValueError("Unsafe expression")
                if not isinstance(n, allowed_nodes):
                    raise ValueError("Unsupported expression")

            compiled = compile(node, "<string>", "eval")
            return eval(compiled, {"__builtins__": {}}, {})
        except Exception as e:
            raise ValueError(f"Invalid arithmetic expression: {e}")

    def calculate(self, query):
        """Perform calculations"""
        try:
            # Clean up the query
            expr = query.lower()
            for pat in ("calculate", "what is", "how much is", "answer", "=", "?"):
                expr = expr.replace(pat, "")
            expr = expr.strip()
            expr = expr.replace("plus", "+").replace("minus", "-").replace("add", "+")
            expr = expr.replace("times", "*").replace("multiply", "*").replace("multiplied by", "*")
            expr = expr.replace("divided by", "/").replace("divide", "/")
            # Remove commas
            expr = expr.replace(",", "")

            # Evaluate safely
            result = self.safe_eval(expr)
            response = f"The answer is {result}"
            self.add_message("Nova", response)
            self.speak(response)
        except ValueError as e:
            self.add_message("Nova", "Sorry, I couldn't calculate that.")
            print(f"Calculation error: {e}")
        except Exception as e:
            self.add_message("Nova", "Sorry, I couldn't calculate that.")
            print(f"Calculation unexpected error: {e}")
            print(traceback.format_exc())

    def get_battery_status(self):
        """Get battery status"""
        if not PSUTIL_AVAILABLE:
            self.add_message("Nova", "Battery info not available. Install: pip install psutil")
            return

        try:
            battery = psutil.sensors_battery()
            if battery:
                percent = battery.percent
                plugged = "Plugged in" if battery.power_plugged else "Not plugged in"
                response = f"Battery: {percent}% - {plugged}"
                self.add_message("Nova", response)
                self.speak(response)
            else:
                self.add_message("Nova", "No battery detected (Desktop PC)")
        except Exception as e:
            self.add_message("Nova", f"Error getting battery status: {str(e)}")
            print("get_battery_status error:", e)
            print(traceback.format_exc())

    def show_commands(self):
        """Show available commands"""
        commands = """📋 AVAILABLE COMMANDS:

🕐 Time & Date
• "What time is it?"
• "What's the date?"

🌤️ Weather
• "What's the weather?"

📚 Search & Info
• "Wikipedia [topic]"
• "Search for [query]"
• "Who is [person]?"

🌐 Websites
• "Open YouTube/Gmail/Google"

💻 Applications
• "Open Calculator/Notepad/Paint"

📸 System
• "Take a screenshot"
• "System information"
• "Battery status"

🔊 Volume
• "Volume up/down/mute"

🎭 Fun
• "Tell me a joke"

🧮 Calculator
• "What is 25 times 4?"

❓ Help
• "Help" - Show all commands"""
        messagebox.showinfo("Commands", commands)

    def show_all_commands(self):
        """Show all commands in chat"""
        commands = """I can help you with:

✓ Time and Date
✓ Weather updates
✓ Wikipedia searches
✓ Web searches
✓ Opening websites (YouTube, Gmail, etc.)
✓ Opening applications (Calculator, Notepad, etc.)
✓ Taking screenshots
✓ System information (CPU, Memory, Disk)
✓ Volume control (up, down, mute)
✓ Battery status
✓ Telling jokes
✓ Calculations

Just ask me anything! Type your command or click "🎤 Voice Input" to speak."""
        self.add_message("Nova", commands)

    def clear_chat(self):
        """Clear chat display"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.delete(1.0, tk.END)
        self.chat_display.config(state=tk.DISABLED)
        self.add_message("Nova", "Chat cleared! How can I help you?")


def main():
    root = tk.Tk()
    app = PersonalAssistant(root)
    root.mainloop()


if __name__ == "__main__":
    main()
