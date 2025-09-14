#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JPG to PDF Converter Web Application
====================================

Flask 기반 웹 애플리케이션으로 여러 JPG 파일을 하나의 PDF 파일로 변환합니다.

실행 방법:
1. 필요한 패키지 설치: pip install flask pillow
2. 실행: python app.py
3. 브라우저에서 http://127.0.0.1:5000 접속

Author: Claude Code Assistant
"""

import os
import io
import time
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Flask, request, render_template_string, send_file, flash, redirect, url_for, jsonify
from PIL import Image

# Flask 애플리케이션 설정
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-this'  # 실제 운영시 변경 필요
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 최대 50MB까지 업로드 허용

# 업로드 허용 확장자
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'JPG', 'JPEG'}

# 임시 업로드 폴더 설정 (없으면 생성)
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    """
    업로드된 파일이 허용된 확장자인지 확인
    """
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def convert_images_to_pdf(image_paths, output_filename):
    """
    여러 JPG 이미지를 하나의 PDF로 변환

    Args:
        image_paths: 이미지 파일 경로 리스트
        output_filename: 출력 PDF 파일명

    Returns:
        PDF 파일의 바이트 데이터
    """
    try:
        if not image_paths:
            return None

        images = []
        print(f"Converting {len(image_paths)} images to PDF...")

        # 모든 이미지를 RGB 모드로 변환하여 리스트에 추가
        for i, image_path in enumerate(image_paths):
            print(f"Processing image {i+1}/{len(image_paths)}: {image_path}")
            try:
                with Image.open(image_path) as img:
                    # RGBA나 다른 모드를 RGB로 변환
                    if img.mode != 'RGB':
                        img = img.convert('RGB')

                    # 이미지 크기가 너무 크면 축소
                    max_size = (2000, 2000)
                    if img.size[0] > max_size[0] or img.size[1] > max_size[1]:
                        img.thumbnail(max_size, Image.Resampling.LANCZOS)

                    images.append(img.copy())  # 복사본 생성
            except Exception as img_error:
                print(f"Error processing image {image_path}: {str(img_error)}")
                continue

        if not images:
            return None

        # PDF로 저장 (메모리에서)
        pdf_buffer = io.BytesIO()
        print("Creating PDF...")

        # 첫 번째 이미지를 기준으로 PDF 생성, 나머지를 append
        images[0].save(
            pdf_buffer,
            format='PDF',
            save_all=True,
            append_images=images[1:] if len(images) > 1 else [],
            resolution=100.0,
            quality=85
        )

        pdf_buffer.seek(0)
        print("PDF conversion completed successfully")
        return pdf_buffer.getvalue()

    except Exception as e:
        print(f"PDF 변환 중 오류 발생: {str(e)}")
        return None

def cleanup_files(file_paths):
    """
    임시 파일들을 삭제
    """
    for file_path in file_paths:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except Exception as e:
            print(f"파일 삭제 오류: {str(e)}")

# HTML 템플릿 (인라인으로 포함)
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

        .alert {
            padding: 15px;
            margin: 20px 0;
            border-radius: 5px;
            font-weight: bold;
        }

        .alert-error {
            background: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }

        .alert-success {
            background: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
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
    </style>
</head>
<body>
    <div class="container">
        <h1>📄 JPG to PDF Converter</h1>

        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'error' if category == 'error' else 'success' }}">
                        {{ message }}
                    </div>
                {% endfor %}
            {% endif %}
        {% endwith %}

        <form method="POST" enctype="multipart/form-data" id="uploadForm">
            <div class="upload-section">
                <label for="files" class="file-label">
                    📷 JPG 파일 선택하기
                </label>
                <input type="file" id="files" name="files" multiple accept=".jpg,.jpeg" class="file-input" required>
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
        // 파일 선택 시 파일 목록 표시
        document.getElementById('files').addEventListener('change', function(e) {
            const files = e.target.files;
            const selectedFilesDiv = document.getElementById('selectedFiles');

            if (files.length > 0) {
                let fileList = `선택된 파일 (${files.length}개):<br>`;
                for (let i = 0; i < files.length; i++) {
                    fileList += `${i + 1}. ${files[i].name}<br>`;
                }
                selectedFilesDiv.innerHTML = fileList;
            } else {
                selectedFilesDiv.innerHTML = '선택된 파일이 없습니다';
            }
        });

        // 폼 제출 시 AJAX로 처리
        document.getElementById('uploadForm').addEventListener('submit', function(e) {
            e.preventDefault();

            const files = document.getElementById('files').files;
            if (files.length === 0) {
                alert('파일을 선택해주세요.');
                return false;
            }

            // 로딩 시작
            document.getElementById('convertBtn').disabled = true;
            document.getElementById('loading').style.display = 'block';

            // FormData 생성
            const formData = new FormData();
            for (let i = 0; i < files.length; i++) {
                formData.append('files', files[i]);
            }

            // AJAX 요청
            fetch('/', {
                method: 'POST',
                body: formData
            })
            .then(response => {
                if (response.ok) {
                    return response.blob();
                } else {
                    return response.json().then(data => {
                        throw new Error(data.error || '변환 실패');
                    });
                }
            })
            .then(blob => {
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
                alert('PDF 변환이 완료되었습니다!');

                // 로딩 종료
                document.getElementById('convertBtn').disabled = false;
                document.getElementById('loading').style.display = 'none';

                // 파일 선택 초기화
                document.getElementById('files').value = '';
                document.getElementById('selectedFiles').innerHTML = '선택된 파일이 없습니다';
            })
            .catch(error => {
                console.error('Error:', error);
                alert('PDF 변환 중 오류가 발생했습니다.');

                // 로딩 종료
                document.getElementById('convertBtn').disabled = false;
                document.getElementById('loading').style.display = 'none';
            });
        });
    </script>
</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def index():
    """
    메인 페이지 및 파일 업로드/변환 처리
    """
    if request.method == 'POST':
        # AJAX 요청인지 확인
        is_ajax = request.headers.get('Content-Type', '').startswith('multipart/form-data')

        # 파일이 업로드되었는지 확인
        if 'files' not in request.files:
            if is_ajax:
                return jsonify({'error': '파일이 선택되지 않았습니다.'}), 400
            flash('파일이 선택되지 않았습니다.', 'error')
            return redirect(request.url)

        files = request.files.getlist('files')

        # 빈 파일 체크
        if not files or all(file.filename == '' for file in files):
            if is_ajax:
                return jsonify({'error': '파일이 선택되지 않았습니다.'}), 400
            flash('파일이 선택되지 않았습니다.', 'error')
            return redirect(request.url)

        valid_files = []
        uploaded_paths = []

        # 업로드된 파일들 검증 및 저장
        for file in files:
            if file and allowed_file(file.filename):
                # 안전한 파일명 생성
                filename = secure_filename(file.filename)
                timestamp = str(int(time.time() * 1000))  # 밀리초 타임스탬프
                unique_filename = f"{timestamp}_{filename}"

                # 파일 저장 경로
                file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
                file.save(file_path)

                valid_files.append(file.filename)
                uploaded_paths.append(file_path)
            else:
                flash(f'허용되지 않는 파일 형식입니다: {file.filename}', 'error')

        if not valid_files:
            if is_ajax:
                return jsonify({'error': '유효한 JPG 파일이 없습니다.'}), 400
            flash('유효한 JPG 파일이 없습니다.', 'error')
            return redirect(request.url)

        try:
            # PDF 변환
            pdf_filename = f"converted_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            pdf_data = convert_images_to_pdf(uploaded_paths, pdf_filename)

            if pdf_data:
                # 임시 파일들 정리
                cleanup_files(uploaded_paths)

                # PDF 파일을 메모리에서 직접 전송
                pdf_buffer = io.BytesIO(pdf_data)
                pdf_buffer.seek(0)

                # PDF 파일을 메모리에서 직접 전송
                response = send_file(
                    pdf_buffer,
                    as_attachment=True,
                    download_name=pdf_filename,
                    mimetype='application/pdf'
                )

                # 다운로드 후 성공 메시지를 위한 JavaScript 추가
                response.headers['X-Success-Message'] = f'{len(valid_files)}개의 파일이 성공적으로 PDF로 변환되었습니다!'

                return response
            else:
                cleanup_files(uploaded_paths)
                if is_ajax:
                    return jsonify({'error': 'PDF 변환 중 오류가 발생했습니다.'}), 500
                flash('PDF 변환 중 오류가 발생했습니다.', 'error')

        except Exception as e:
            cleanup_files(uploaded_paths)
            if is_ajax:
                return jsonify({'error': f'변환 중 오류가 발생했습니다: {str(e)}'}), 500
            flash(f'변환 중 오류가 발생했습니다: {str(e)}', 'error')

    return render_template_string(HTML_TEMPLATE)

@app.errorhandler(413)
def too_large(e):
    """
    파일 크기 초과 에러 핸들러
    """
    flash('파일 크기가 너무 큽니다. (최대 50MB)', 'error')
    return redirect(url_for('index'))

if __name__ == '__main__':
    print("=" * 50)
    print("JPG to PDF Converter Web Application")
    print("=" * 50)
    print("Server starting...")
    print("Open browser: http://127.0.0.1:8080")
    print("Press Ctrl+C to stop")
    print("=" * 50)

    # 디버그 모드로 실행 (개발용)
    app.run(debug=True, host='127.0.0.1', port=8080)