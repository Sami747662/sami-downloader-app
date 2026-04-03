from flask import Flask, render_template, request, send_file, jsonify
import yt_dlp
import os
import uuid
import re

app = Flask(__name__)
DOWNLOAD_FOLDER = 'downloads'
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

def sanitize_filename(filename):
    # Remove invalid characters
    return re.sub(r'[\\/*?:"<>|]', "", filename)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/download', methods=['POST'])
def download():
    url = request.form['url']
    media_type = request.form['type']  # 'video' or 'audio'
    quality = request.form.get('quality', '1080p')
    
    try:
        if media_type == 'audio':
            # Audio: 320kbps MP3
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': os.path.join(DOWNLOAD_FOLDER, '%(title)s.%(ext)s'),
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': quality,
                }],
                'quiet': True,
                'noplaylist': True,   # Sirf ek audio download karega
            }
        else:  # video
            # Video: 1080p MP4
            if quality == '1080p':
                ydl_opts = {
                    'format': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]',
                    'outtmpl': os.path.join(DOWNLOAD_FOLDER, '%(title)s.%(ext)s'),
                    'merge_output_format': 'mp4',
                    'quiet': True,
                    'noplaylist': True,   # Sirf ek video download karega
                }
            else:  # best available
                ydl_opts = {
                    'format': 'best[ext=mp4]',
                    'outtmpl': os.path.join(DOWNLOAD_FOLDER, '%(title)s.%(ext)s'),
                    'quiet': True,
                    'noplaylist': True,   # Sirf ek video download karega
                }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            # Get downloaded filename
            filename = ydl.prepare_filename(info)
            
            # Adjust extension for audio
            if media_type == 'audio':
                filename = filename.rsplit('.', 1)[0] + '.mp3'
            
            # Generate unique name to avoid conflicts
            unique_id = str(uuid.uuid4())[:8]
            ext = filename.split('.')[-1]
            safe_title = sanitize_filename(info.get('title', 'download'))[:50]
            new_filename = f"{safe_title}_{unique_id}.{ext}"
            new_path = os.path.join(DOWNLOAD_FOLDER, new_filename)
            
            # Rename if file already exists
            if os.path.exists(new_path):
                new_filename = f"{safe_title}_{unique_id}_{uuid.uuid4().hex[:4]}.{ext}"
                new_path = os.path.join(DOWNLOAD_FOLDER, new_filename)
            
            os.rename(filename, new_path)
            
            return jsonify({'success': True, 'file': new_filename})
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/get_file/<filename>')
def get_file(filename):
    return send_file(os.path.join(DOWNLOAD_FOLDER, filename), as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)