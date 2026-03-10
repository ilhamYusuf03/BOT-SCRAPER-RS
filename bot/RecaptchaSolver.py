import os
import random
import asyncio
import aiohttp
import time
import threading
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from pydub import AudioSegment
import speech_recognition as sr

# Global lock to prevent concurrent CAPTCHA solving attempts
_captcha_lock = threading.Lock()

# Cached SSL context for faster downloads
_ssl_context = None

def get_ssl_context():
    """Lazy-loaded SSL context (created once)"""
    global _ssl_context
    if _ssl_context is None:
        import ssl
        _ssl_context = ssl.create_default_context()
        _ssl_context.check_hostname = False
        _ssl_context.verify_mode = ssl.CERT_NONE
    return _ssl_context


class RecaptchaSolver:
    def __init__(self, driver):
        self.driver = driver
        # Pre-compile common selectors
        self.iframe_selectors = [
            "//iframe[contains(@title, 'reCAPTCHA')]",
            "//iframe[contains(@src, 'recaptcha')]"
        ]
        self.audio_iframe_selectors = [
            '//iframe[@title="recaptcha challenge expires in two minutes"]',
            '//iframe[contains(@title, "recaptcha challenge")]',
            '//iframe[contains(@src, "bframe")]',
            '//iframe[contains(@name, "c-")]',
        ]

    async def download_audio(self, url, path):
        """Optimized audio download with connection pooling"""
        connector = aiohttp.TCPConnector(ssl=get_ssl_context(), limit=10)
        timeout = aiohttp.ClientTimeout(total=15)
        
        async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
            async with session.get(url) as response:
                with open(path, 'wb') as f:
                    async for chunk in response.content.iter_chunked(8192):
                        f.write(chunk)
        print("    📥 Audio downloaded")

    def quick_switch_to_frame(self, selectors, timeout=5):
        """Optimized frame switching"""
        for selector in selectors:
            try:
                WebDriverWait(self.driver, timeout).until(
                    EC.frame_to_be_available_and_switch_to_it((By.XPATH, selector))
                )
                return True
            except:
                continue
        return False

    def solveCaptcha(self):
        """Main CAPTCHA solving method"""
        with _captcha_lock:
            print(f"    🔐 Lock acquired")
            try:
                self.driver.switch_to.default_content()
                time.sleep(0.5)
                
                # Quick iframe switch
                if not self.quick_switch_to_frame(self.iframe_selectors):
                    print("    ❌ Main iframe not found")
                    return False

                # Click CAPTCHA checkbox
                try:
                    checkbox = WebDriverWait(self.driver, 5).until(
                        EC.element_to_be_clickable((By.ID, 'recaptcha-anchor'))
                    )
                    checkbox.click()
                except Exception as e:
                    print(f"    ❌ Checkbox click failed: {e}")
                    return False

                # Quick check if solved immediately
                time.sleep(0.5)
                if self.isSolved():
                    print("    ✅ Solved by click!")
                    self.driver.switch_to.default_content()
                    return True

                # Audio CAPTCHA solving
                if self.solveAudioCaptcha():
                    time.sleep(1)
                    if self.isSolved():
                        print("    🎉 Audio solved!")
                        self.driver.switch_to.default_content()
                        return True
                    
                    time.sleep(1.5)
                    if self.isSolved():
                        print("    🎉 Audio solved (delayed)!")
                        self.driver.switch_to.default_content()
                        return True
                
                print("    ❌ Audio solving failed")
                self.driver.switch_to.default_content()
                return False

            except Exception as e:
                print(f"    ❌ Error: {str(e)[:100]}")
                self.driver.switch_to.default_content()
                return False
            finally:
                print(f"    🔓 Lock released")

    def find_audio_button_fast(self):
        """Ultra-fast audio button detection using JavaScript"""
        js_script = """
        const strategies = [
            () => document.getElementById('recaptcha-audio-button'),
            () => document.querySelector('button[id*="audio"]'),
            () => document.querySelector('button[title*="audio"]'),
            () => document.querySelector('button[aria-label*="audio"]'),
            () => Array.from(document.querySelectorAll('button')).find(btn => 
                btn.textContent.toLowerCase().includes('audio') ||
                (btn.title && btn.title.toLowerCase().includes('audio'))
            )
        ];
        
        for (let strategy of strategies) {
            const button = strategy();
            if (button) return button;
        }
        return null;
        """
        
        try:
            button = self.driver.execute_script(js_script)
            if button:
                self.driver.execute_script("arguments[0].click();", button)
                print("    🔊 Audio button clicked (JS)")
                return True
        except Exception as e:
            print(f"    ⚠️ JS audio button failed: {e}")
        
        return False

    def get_audio_url_fast(self):
        """Fast audio URL extraction using JavaScript"""
        js_script = """
        const strategies = [
            () => {
                const audio = document.querySelector('audio source, audio[src]');
                return audio ? (audio.src || audio.getAttribute('src')) : null;
            },
            () => {
                const link = document.querySelector('a[href*="recaptcha"][href*="payload"]');
                return link ? link.href : null;
            },
            () => {
                const scripts = document.querySelectorAll('script');
                for (let script of scripts) {
                    const match = script.textContent.match(/https:\/\/[^"']*recaptcha[^"']*payload[^"']*/);
                    if (match) return match[0];
                }
                return null;
            }
        ];
        
        for (let strategy of strategies) {
            const url = strategy();
            if (url && url.includes('recaptcha')) return url;
        }
        return null;
        """
        
        try:
            url = self.driver.execute_script(js_script)
            if url:
                print(f"    ✅ Audio URL found (JS)")
                return url
        except Exception as e:
            print(f"    ⚠️ JS audio URL failed: {e}")
        
        return None

    def solveAudioCaptcha(self):
        """Optimized audio CAPTCHA solving with improved iframe detection"""
        max_attempts = 2
        
        for attempt in range(max_attempts):
            try:
                print(f"    🎵 Audio attempt {attempt + 1}/{max_attempts}")
                self.driver.switch_to.default_content()
                time.sleep(0.5 + random.random())
                
                # IMPROVED: More robust iframe detection
                iframe_found = False
                
                # Strategy 1: Try all common iframe selectors
                for selector in self.audio_iframe_selectors:
                    try:
                        WebDriverWait(self.driver, 5).until(
                            EC.frame_to_be_available_and_switch_to_it((By.XPATH, selector))
                        )
                        print(f"    ✅ Challenge iframe found")
                        iframe_found = True
                        break
                    except Exception:
                        continue
                
                # Strategy 2: JavaScript iframe detection (fallback)
                if not iframe_found:
                    print("    🔍 Trying JavaScript iframe detection...")
                    js_switch_iframe = """
                        var iframes = document.querySelectorAll('iframe');
                        for (var i = 0; i < iframes.length; i++) {
                            var src = iframes[i].src || '';
                            var title = iframes[i].title || '';
                            if (src.includes('recaptcha') && src.includes('bframe')) {
                                return i;
                            }
                            if (title.toLowerCase().includes('challenge')) {
                                return i;
                            }
                        }
                        return -1;
                    """
                    iframe_index = self.driver.execute_script(js_switch_iframe)
                    
                    if iframe_index >= 0:
                        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
                        if iframe_index < len(iframes):
                            self.driver.switch_to.frame(iframes[iframe_index])
                            print(f"    ✅ Switched to iframe #{iframe_index} via JavaScript")
                            iframe_found = True
                
                if not iframe_found:
                    print("    ❌ Challenge iframe not found")
                    
                    # Debug info
                    print("    🔍 Available iframes:")
                    try:
                        iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
                        for i, iframe in enumerate(iframes[:5]):
                            title = iframe.get_attribute("title") or "no-title"
                            src = (iframe.get_attribute("src") or "no-src")[:60]
                            print(f"       #{i}: title='{title}' src='{src}'")
                    except:
                        pass
                    
                    continue

                time.sleep(1.5)
                
                # Find and click audio button
                if not self.find_audio_button_fast():
                    print("    ❌ Audio button not found")
                    continue
                
                time.sleep(1.5)
                
                # Get audio URL
                audio_source = self.get_audio_url_fast()
                if not audio_source:
                    print("    ❌ Audio URL not found")
                    continue
                
                # Process audio
                temp_dir = os.getenv("TEMP") if os.name == "nt" else "/tmp/"
                timestamp = int(time.time() * 1000)
                path_to_mp3 = os.path.join(temp_dir, f"captcha_{timestamp}.mp3")
                path_to_wav = os.path.join(temp_dir, f"captcha_{timestamp}.wav")
                
                try:
                    asyncio.run(self.download_audio(audio_source, path_to_mp3))
                    
                    sound = AudioSegment.from_mp3(path_to_mp3)
                    sound.export(path_to_wav, format="wav", parameters=["-ar", "16000"])
                    print("    🔄 WAV converted")
                    
                    recognizer = sr.Recognizer()
                    recognizer.energy_threshold = 300
                    recognizer.pause_threshold = 0.5
                    
                    with sr.AudioFile(path_to_wav) as source:
                        recognizer.adjust_for_ambient_noise(source, duration=0.3)
                        audio = recognizer.record(source)
                    
                    captcha_text = recognizer.recognize_google(audio).lower().strip()
                    print(f"    🎯 Recognized: '{captcha_text}'")
                    
                    if len(captcha_text) < 2:
                        print("    ⚠️  Text too short")
                        continue
                    
                    audio_response = WebDriverWait(self.driver, 8).until(
                        EC.presence_of_element_located((By.ID, 'audio-response'))
                    )
                    audio_response.clear()
                    audio_response.send_keys(captcha_text)
                    time.sleep(0.3)
                    audio_response.send_keys(Keys.ENTER)
                    print("    ✏️  Submitted")
                    
                    return True
                    
                except Exception as e:
                    print(f"    ❌ Audio processing failed: {str(e)[:50]}")
                    continue
                finally:
                    for path in [path_to_mp3, path_to_wav]:
                        try:
                            if os.path.exists(path):
                                os.remove(path)
                        except:
                            pass
                    
            except Exception as e:
                print(f"    ❌ Attempt {attempt + 1} failed: {str(e)[:80]}")
                self.driver.switch_to.default_content()
                if attempt < max_attempts - 1:
                    time.sleep(2)
                continue
        
        print("    ❌ All audio attempts failed")
        return False

    def isSolved(self):
        """Optimized CAPTCHA verification"""
        try:
            self.driver.switch_to.default_content()
            time.sleep(0.5)
            
            # Fast check: No CAPTCHA iframe means solved
            iframe_elements = self.driver.find_elements(By.XPATH, "//iframe[contains(@title, 'reCAPTCHA')]")
            
            if not iframe_elements:
                try:
                    quick_checks = ['.g', '.MjjYud', '[data-ved]']
                    for selector in quick_checks:
                        if self.driver.find_elements(By.CSS_SELECTOR, selector):
                            print("    ✅ Solved - results visible")
                            return True
                except:
                    pass
                return True
            
            # Check checkbox state
            try:
                self.driver.switch_to.frame(iframe_elements[0])
                checkbox = self.driver.find_element(By.ID, 'recaptcha-anchor')
                aria_checked = checkbox.get_attribute("aria-checked")
                is_solved = aria_checked == "true"
                
                if is_solved:
                    print("    ✅ Checkbox solved")
                
                self.driver.switch_to.default_content()
                return is_solved
                
            except Exception:
                self.driver.switch_to.default_content()
                return True
                
        except Exception as e:
            print(f"    ❌ Check error: {str(e)[:50]}")
            try:
                self.driver.switch_to.default_content()
            except:
                pass
            return False