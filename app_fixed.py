#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JPG to PDF Converter - Fixed Version
"""

import os
import io
import time
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Flask, request, render_template_string, send_file
from PIL import Image

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'JPG', 'JPEG'}
UPLOAD_FOLDER = 'uploads'

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def convert_images_to_pdf(image_paths):
    try:
        if not image_paths:
            return None

        images = []
        for image_path in image_paths:
            with Image.open(image_path) as img:
                if img.mode != 'RGB':
                    img = img.convert('RGB')

                max_size = (2000, 2000)
                if img.size[0] > max_size[0] or img.size[1] > max_size[1]:
                    img.thumbnail(max_size, Image.Resampling.LANCZOS)

                images.append(img.copy())

        if not images:
            return None

        pdf_buffer = io.BytesIO()
        images[0].save(
            pdf_buffer,
            format='PDF',
            save_all=True,
            append_images=images[1:] if len(images) > 1 else [],
            resolution=100.0,
            quality=85
        )

        pdf_buffer.seek(0)
        return pdf_buffer.getvalue()

    except Exception as e:
        print(f"PDF conversion error: {str(e)}")
        return None

def cleanup_files(file_paths):
    for file_path in file_paths:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except:
            pass

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>JPG to PDF Converter</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Arial', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 20px;
        }

        .container {
            background: white;
            border-radius: 15px;
            padding: 40px;
            box-shadow: 0 20px 40px rgba(0,0,0,0.1);
            max-width: 600px;
            width: 100%;
        }

        h1 {
            text-align: center;
            color: #333;
            margin-bottom: 30px;
            font-size: 2.2em;
        }

        .upload-section {
            border: 2px dashed #ddd;
            border-radius: 10px;
            padding: 30px;
            text-align: center;
            margin-bottom: 20px;
            transition: border-color 0.3s;
        }

        .upload-section:hover {
            border-color: #667eea;
        }

        .file-input {
            display: none;
        }

        .file-label {
            display: inline-block;
            padding: 12px 25px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 25px;
            cursor: pointer;
            transition: transform 0.2s;
            font-weight: bold;
        }

        .file-label:hover {
            transform: translateY(-2px);
        }

        .selected-files {
            margin-top: 15px;
            color: #666;
            font-size: 14px;
        }

        .convert-btn {
            width: 100%;
            padding: 15px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 25px;
            font-size: 18px;
            font-weight: bold;
            cursor: pointer;
            transition: transform 0.2s;
            margin-top: 20px;
        }

        .convert-btn:hover {
            transform: translateY(-2px);
        }

        .convert-btn:disabled {
            background: #ccc;
            cursor: not-allowed;
            transform: none;
        }

        .info {
            background: #f8f9fa;
            border: 1px solid #dee2e6;
            border-radius: 10px;
            padding: 20px;
            margin-top: 20px;
        }

        .info h3 {
            color: #495057;
            margin-bottom: 10px;
        }

        .info ul {
            color: #6c757d;
            padding-left: 20px;
        }

        .info li {
            margin-bottom: 5px;
        }

        #loading {
            display: none;
            text-align: center;
            margin: 20px 0;
        }

        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 10px;
        }

        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        .message {
            padding: 15px;
            margin: 20px 0;
            border-radius: 5px;
            font-weight: bold;
            display: none;
        }

        .message.success {
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }

        .message.error {
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>📄 JPG to PDF Converter</h1>

        <div id="message" class="message"></div>

        <form id="uploadForm">
            <div class="upload-section">
                <label for="files" class="file-label">
                    📷 JPG 파일 선택하기
                </label>
                <input type="file" id="files" name="files" multiple accept=".jpg,.jpeg" class="file-input">
                <div class="selected-files" id="selectedFiles">
                    선택된 파일이 없습니다
                </div>
            </div>

            <button type="submit" class="convert-btn" id="convertBtn">
                🔄 PDF로 변환하기
            </button>

            <div id="loading">
                <div class="spinner"></div>
                <p>PDF 변환 중입니다... 잠시만 기다려주세요.</p>
            </div>
        </form>

        <div class="info">
            <h3>📋 사용 방법</h3>
            <ul>
                <li>여러 JPG/JPEG 파일을 선택할 수 있습니다</li>
                <li>선택한 순서대로 PDF에 추가됩니다</li>
                <li>최대 파일 크기: 50MB</li>
                <li>변환이 완료되면 자동으로 다운로드됩니다</li>
            </ul>
        </div>
    </div>

    <script>
        const files = document.getElementById('files');
        const selectedFilesDiv = document.getElementById('selectedFiles');
        const convertBtn = document.getElementById('convertBtn');
        const loading = document.getElementById('loading');
        const messageDiv = document.getElementById('message');
        const form = document.getElementById('uploadForm');

        // 메시지 표시 함수
        function showMessage(text, type) {
            messageDiv.textContent = text;
            messageDiv.className = `message ${type}`;
            messageDiv.style.display = 'block';
            setTimeout(() => {
                messageDiv.style.display = 'none';
            }, 5000);
        }

        // 파일 선택 시 파일 목록 표시
        files.addEventListener('change', function(e) {
            const fileList = e.target.files;
            if (fileList.length > 0) {
                let fileNames = `선택된 파일 (${fileList.length}개):\\n`;
                for (let i = 0; i < fileList.length; i++) {
                    fileNames += `${i + 1}. ${fileList[i].name}\\n`;
                }
                selectedFilesDiv.innerHTML = fileNames.replace(/\\n/g, '<br>');
            } else {
                selectedFilesDiv.innerHTML = '선택된 파일이 없습니다';
            }
        });

        // 폼 제출 처리
        form.addEventListener('submit', function(e) {
            e.preventDefault();

            const fileList = files.files;
            if (fileList.length === 0) {
                showMessage('파일을 선택해주세요.', 'error');
                return;
            }

            // 로딩 시작
            convertBtn.disabled = true;
            loading.style.display = 'block';
            messageDiv.style.display = 'none';

            // FormData 생성
            const formData = new FormData();
            for (let i = 0; i < fileList.length; i++) {
                formData.append('files', fileList[i]);
            }

            // AJAX 요청
            fetch('/convert', {
                method: 'POST',
                body: formData
            })
            .then(response => {
                if (response.ok) {
                    return response.blob();
                } else {
                    return response.text().then(text => {
                        throw new Error(text || 'Conversion failed');
                    });
                }
            })
            .then(blob => {
                // 로딩 종료
                loading.style.display = 'none';
                convertBtn.disabled = false;

                // PDF 파일 다운로드
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `converted_${new Date().toISOString().slice(0,19).replace(/:/g,'-')}.pdf`;
                document.body.appendChild(a);
                a.click();
                window.URL.revokeObjectURL(url);
                document.body.removeChild(a);

                // 성공 메시지 표시
                showMessage(`${fileList.length}개의 파일이 성공적으로 PDF로 변환되었습니다!`, 'success');

                // 파일 선택 초기화
                files.value = '';
                selectedFilesDiv.innerHTML = '선택된 파일이 없습니다';
            })
            .catch(error => {
                // 로딩 종료
                loading.style.display = 'none';
                convertBtn.disabled = false;

                console.error('Error:', error);
                showMessage('PDF 변환 중 오류가 발생했습니다.', 'error');
            });
        });
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/convert', methods=['POST'])
def convert():
    try:
        # 파일 확인
        if 'files' not in request.files:
            return "No files selected", 400

        files = request.files.getlist('files')
        if not files or all(file.filename == '' for file in files):
            return "No files selected", 400

        # 파일 검증 및 저장
        valid_files = []
        uploaded_paths = []

        for file in files:
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = str(int(time.time() * 1000))
                unique_filename = f"{timestamp}_{filename}"
                file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
                file.save(file_path)
                valid_files.append(file.filename)
                uploaded_paths.append(file_path)

        if not valid_files:
            return "No valid JPG files", 400

        # PDF 변환
        pdf_data = convert_images_to_pdf(uploaded_paths)
        cleanup_files(uploaded_paths)

        if pdf_data:
            pdf_buffer = io.BytesIO(pdf_data)
            pdf_buffer.seek(0)
            pdf_filename = f"converted_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"

            return send_file(
                pdf_buffer,
                as_attachment=True,
                download_name=pdf_filename,
                mimetype='application/pdf'
            )
        else:
            return "PDF conversion failed", 500

    except Exception as e:
        print(f"Error: {str(e)}")
        return "Internal server error", 500

@app.errorhandler(413)
def too_large(e):
    return "File too large (max 50MB)", 413

if __name__ == '__main__':
    print("=" * 50)
    print("JPG to PDF Converter")
    print("=" * 50)
    print("Server starting...")
    print("Open browser: http://127.0.0.1:8080")
    print("Press Ctrl+C to stop")
    print("=" * 50)

    app.run(debug=True, host='127.0.0.1', port=8080)