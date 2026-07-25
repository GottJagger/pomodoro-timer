from flask import Flask, render_template, request, redirect, url_for
from flask_uploads import UploadSet, configure_uploads, AUDIO
from werkzeug.utils import secure_filename
from werkzeug.datastructures import  FileStorage
import time
import threading
from plyer import notification
import pygame

app = Flask(__name__)

# Configuración de Flask-Uploads para manejar archivos de música
music_files = UploadSet('music', AUDIO)
app.config['UPLOADED_MUSIC_DEST'] = 'uploads/music'
configure_uploads(app, music_files)

# Variables globales para el temporizador Pomodoro
is_study_time = True
alarm_thread = None
alarm_running = threading.Event()
study_interval = 25 * 60  # 25 minutos por defecto
break_interval = 5 * 60   # 5 minutos por defecto
playlist = []

# Inicializar pygame mixer
pygame.mixer.init()

def show_notification(message):
    notification.notify(
        title='Pomodoro',
        message=message,
        app_name='Temporizador Pomodoro',
        timeout=10  # La notificación desaparecerá después de 10 segundos
    )

def play_music():
    # Reproducir una lista de reproducción de archivos de sonido personalizados con pygame
    for song in playlist:
        if not alarm_running.is_set():
            break
        pygame.mixer.music.load(song)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy() and alarm_running.is_set():
            time.sleep(1)  # Esperar hasta que la canción termine o se detenga la alarma

def alarm():
    global is_study_time
    interval = study_interval if is_study_time else break_interval
    while alarm_running.is_set():
        if is_study_time:
            show_notification('Tiempo de estudio. ¡Concentrémonos!')
            play_music()
        else:
            show_notification('Tiempo de descanso. ¡Relájate!')

        # Esperar el intervalo en fragmentos pequeños para permitir detener el hilo
        for _ in range(interval):
            if not alarm_running.is_set():
                return
            time.sleep(1)

        # Alternar entre tiempo de estudio y descanso
        is_study_time = not is_study_time
        interval = study_interval if is_study_time else break_interval

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'], endpoint='upload_music')
def upload():
    if 'music' in request.files:
        filename = music_files.save(request.files['music'])
        playlist.append(music_files.path(filename))
    return redirect(url_for('index'))

@app.route('/start', methods=['POST'], endpoint='start_pomodoro')
def start():
    global study_interval, break_interval, alarm_thread
    study_interval = int(request.form['study_time']) * 60
    break_interval = int(request.form['break_time']) * 60
    alarm_running.set()
    alarm_thread = threading.Thread(target=alarm, daemon=True)
    alarm_thread.start()
    return redirect(url_for('index'))

@app.route('/stop', methods=['POST'])
def stop():
    alarm_running.clear()
    if alarm_thread is not None:
        alarm_thread.join()
    pygame.mixer.music.stop()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
