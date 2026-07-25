import os
from flask import Flask, render_template, request, redirect, url_for, send_from_directory
from flask_uploads import UploadSet, configure_uploads, AUDIO
import time
import threading
from plyer import notification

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
playlist = []  # nombres de archivo (no rutas), se sirven vía /music/<filename>

def show_notification(message):
    notification.notify(
        title='Pomodoro',
        message=message,
        app_name='Temporizador Pomodoro',
        timeout=10  # La notificación desaparecerá después de 10 segundos
    )

def alarm():
    global is_study_time
    interval = study_interval if is_study_time else break_interval
    while alarm_running.is_set():
        if is_study_time:
            show_notification('Tiempo de estudio. ¡Concentrémonos!')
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

@app.route('/music/<filename>')
def serve_music(filename):
    # Sirve los archivos subidos para que el navegador los reproduzca directamente
    music_dir = os.path.join(app.root_path, app.config['UPLOADED_MUSIC_DEST'])
    return send_from_directory(music_dir, filename)

@app.route('/upload', methods=['POST'], endpoint='upload_music')
def upload():
    if 'music' in request.files:
        filename = music_files.save(request.files['music'])
        playlist.append(filename)
        return render_template('index.html', notification_message=f'Archivo subido: {filename}')
    return redirect(url_for('index'))

@app.route('/start', methods=['POST'], endpoint='start_pomodoro')
def start():
    global study_interval, break_interval, alarm_thread, is_study_time
    study_interval = int(request.form['study_time']) * 60
    break_interval = int(request.form['break_time']) * 60
    is_study_time = True
    alarm_running.set()
    alarm_thread = threading.Thread(target=alarm, daemon=True)
    alarm_thread.start()

    current_song = playlist[-1] if playlist else None
    minutos_estudio = study_interval // 60
    minutos_descanso = break_interval // 60
    mensaje = f'Pomodoro iniciado: {minutos_estudio} min de estudio / {minutos_descanso} min de descanso.'
    if not current_song:
        mensaje += ' (Sube una canción para escuchar música mientras estudias.)'
    return render_template('index.html', notification_message=mensaje, current_song=current_song)

@app.route('/stop', methods=['POST'])
def stop():
    alarm_running.clear()
    if alarm_thread is not None:
        alarm_thread.join()
    return render_template('index.html', notification_message='Pomodoro detenido.')

if __name__ == '__main__':
    app.run(debug=True)
