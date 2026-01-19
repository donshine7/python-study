from gtts import gTTS

text = "럭키 비키의 엄마 예림이는 최고 미인이다."

tts = gTTS(text=text, lang='ko')
tts.save(r"C:\Users\donsh\Desktop\PYTHON\파이썬과 40개의 작품들\3. 텍스트를 음성으로 변환\best.mp3")