#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF Toolkit - All-in-One PDF Processing Web Application
========================================================

Features:
1. Image to PDF Conversion (JPG/PNG → PDF)
2. PDF Merge (Multiple PDFs → Single PDF)
3. PDF Compression (Reduce file size)
4. PDF to Images (PDF → JPG/PNG)
5. PDF Split (Single PDF → Multiple PDFs)
6. PDF Page Extraction (Extract specific pages)

Usage: python pdf_toolkit.py
Access: http://127.0.0.1:8080
"""

import os
import io
import time
import zipfile
from datetime import datetime
from werkzeug.utils import secure_filename
from flask import Flask, request, render_template_string, send_file, jsonify
from PIL import Image
import PyPDF2
from PyPDF2 import PdfReader, PdfWriter
import fitz  # PyMuPDF

# Flask application setup
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max

# File extensions
ALLOWED_IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png', 'JPG', 'JPEG', 'PNG'}
ALLOWED_PDF_EXTENSIONS = {'pdf', 'PDF'}

# Upload folder
UPLOAD_FOLDER = 'uploads'
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_image_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS

def allowed_pdf_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_PDF_EXTENSIONS

def cleanup_files(file_paths):
    for file_path in file_paths:
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
        except:
            pass

# === PDF Processing Functions ===

def images_to_pdf(image_paths):
    """Convert multiple images to PDF"""
    try:
        if not image_paths:
            return None

        images = []
        for image_path in image_paths:
            with Image.open(image_path) as img:
                if img.mode != 'RGB':
                    img = img.convert('RGB')

                # Resize if too large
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
        print(f"Images to PDF error: {str(e)}")
        return None

def merge_pdfs(pdf_paths):
    """Merge multiple PDFs into one"""
    try:
        if not pdf_paths:
            return None

        writer = PdfWriter()

        for pdf_path in pdf_paths:
            reader = PdfReader(pdf_path)
            for page in reader.pages:
                writer.add_page(page)

        output_buffer = io.BytesIO()
        writer.write(output_buffer)
        output_buffer.seek(0)
        return output_buffer.getvalue()

    except Exception as e:
        print(f"PDF merge error: {str(e)}")
        return None

def compress_pdf(pdf_path, compression_level='medium'):
    """Compress PDF file"""
    try:
        reader = PdfReader(pdf_path)
        writer = PdfWriter()

        for page in reader.pages:
            if compression_level == 'high':
                page.compress_content_streams()
            writer.add_page(page)

        output_buffer = io.BytesIO()
        writer.write(output_buffer)
        output_buffer.seek(0)
        return output_buffer.getvalue()

    except Exception as e:
        print(f"PDF compression error: {str(e)}")
        return None

def pdf_to_images(pdf_path, image_format='JPEG', dpi=200):
    """Convert PDF pages to images using PyMuPDF"""
    try:
        # Open PDF with PyMuPDF
        doc = fitz.open(pdf_path)
        images_data = []

        # Convert DPI to zoom factor (default 72 DPI)
        zoom = dpi / 72.0
        mat = fitz.Matrix(zoom, zoom)

        for page_num in range(len(doc)):
            # Get the page
            page = doc[page_num]

            # Render page to pixmap (image)
            pix = page.get_pixmap(matrix=mat)

            # Convert pixmap to PIL Image
            img_data = pix.tobytes("png")  # Get PNG bytes
            img = Image.open(io.BytesIO(img_data))

            # Convert to desired format
            if image_format.upper() == 'JPEG':
                # Convert to RGB if saving as JPEG (remove transparency)
                if img.mode in ('RGBA', 'LA', 'P'):
                    # Create white background
                    background = Image.new('RGB', img.size, (255, 255, 255))
                    if img.mode == 'P':
                        img = img.convert('RGBA')
                    background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                    img = background

            # Save image to bytes
            img_buffer = io.BytesIO()
            save_format = 'JPEG' if image_format.upper() == 'JPEG' else 'PNG'
            quality = 90 if image_format.upper() == 'JPEG' else None

            if quality:
                img.save(img_buffer, format=save_format, quality=quality)
            else:
                img.save(img_buffer, format=save_format)

            img_buffer.seek(0)

            # Create filename
            file_extension = 'jpg' if image_format.upper() == 'JPEG' else 'png'
            filename = f"page_{page_num + 1:03d}.{file_extension}"

            images_data.append((filename, img_buffer.getvalue()))

        doc.close()
        return images_data if images_data else None

    except Exception as e:
        print(f"PDF to images error: {str(e)}")
        return None

def split_pdf(pdf_path, split_type='pages', split_value=1):
    """Split PDF into multiple files"""
    try:
        reader = PdfReader(pdf_path)
        total_pages = len(reader.pages)

        if split_type == 'pages':
            # Split every N pages
            pages_per_file = int(split_value)
            pdf_parts = []

            for start in range(0, total_pages, pages_per_file):
                writer = PdfWriter()
                end = min(start + pages_per_file, total_pages)

                for page_num in range(start, end):
                    writer.add_page(reader.pages[page_num])

                output_buffer = io.BytesIO()
                writer.write(output_buffer)
                output_buffer.seek(0)
                pdf_parts.append(output_buffer.getvalue())

            return pdf_parts

        elif split_type == 'range':
            # Extract specific page range
            start_page, end_page = map(int, split_value.split('-'))
            writer = PdfWriter()

            for page_num in range(start_page - 1, min(end_page, total_pages)):
                writer.add_page(reader.pages[page_num])

            output_buffer = io.BytesIO()
            writer.write(output_buffer)
            output_buffer.seek(0)
            return [output_buffer.getvalue()]

    except Exception as e:
        print(f"PDF split error: {str(e)}")
        return None

def extract_pdf_pages(pdf_path, page_numbers):
    """Extract specific pages from PDF"""
    try:
        reader = PdfReader(pdf_path)
        writer = PdfWriter()

        for page_num in page_numbers:
            if 1 <= page_num <= len(reader.pages):
                writer.add_page(reader.pages[page_num - 1])

        output_buffer = io.BytesIO()
        writer.write(output_buffer)
        output_buffer.seek(0)
        return output_buffer.getvalue()

    except Exception as e:
        print(f"PDF page extraction error: {str(e)}")
        return None

# === HTML Template ===
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ko">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PDF Toolkit - All-in-One PDF Processor</title>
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
            padding: 20px;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
        }

        h1 {
            text-align: center;
            color: white;
            margin-bottom: 30px;
            font-size: 2.5em;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }

        .tools-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }

        .tool-card {
            background: white;
            border-radius: 15px;
            padding: 25px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.2);
            transition: transform 0.3s ease;
        }

        .tool-card:hover {
            transform: translateY(-5px);
        }

        .tool-title {
            font-size: 1.4em;
            margin-bottom: 15px;
            color: #333;
            border-bottom: 2px solid #667eea;
            padding-bottom: 8px;
        }

        .tool-description {
            color: #666;
            margin-bottom: 20px;
            line-height: 1.5;
        }

        .file-input-wrapper {
            position: relative;
            margin-bottom: 15px;
        }

        .file-input {
            display: none;
        }

        .file-label {
            display: inline-block;
            padding: 10px 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border-radius: 25px;
            cursor: pointer;
            transition: transform 0.2s;
            font-size: 14px;
            font-weight: bold;
        }

        .file-label:hover {
            transform: translateY(-2px);
        }

        .selected-files {
            margin-top: 10px;
            font-size: 12px;
            color: #666;
            max-height: 100px;
            overflow-y: auto;
        }

        .options {
            margin-bottom: 15px;
        }

        .options label {
            display: block;
            margin-bottom: 8px;
            color: #555;
            font-weight: bold;
        }

        .options input, .options select {
            width: 100%;
            padding: 8px 12px;
            border: 2px solid #ddd;
            border-radius: 5px;
            font-size: 14px;
        }

        .process-btn {
            width: 100%;
            padding: 12px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 25px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
            transition: transform 0.2s;
        }

        .process-btn:hover {
            transform: translateY(-2px);
        }

        .process-btn:disabled {
            background: #ccc;
            cursor: not-allowed;
            transform: none;
        }

        .loading {
            display: none;
            text-align: center;
            margin: 15px 0;
        }

        .spinner {
            border: 3px solid #f3f3f3;
            border-top: 3px solid #667eea;
            border-radius: 50%;
            width: 30px;
            height: 30px;
            animation: spin 1s linear infinite;
            margin: 0 auto 10px;
        }

        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        .message {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 15px 20px;
            border-radius: 5px;
            font-weight: bold;
            z-index: 1000;
            display: none;
            max-width: 300px;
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

        .category-header {
            background: rgba(255,255,255,0.1);
            color: white;
            padding: 15px;
            border-radius: 10px;
            margin-bottom: 20px;
            text-align: center;
            font-size: 1.2em;
            font-weight: bold;
        }

        @media (max-width: 768px) {
            .tools-grid {
                grid-template-columns: 1fr;
            }

            h1 {
                font-size: 2em;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🛠️ PDF Toolkit</h1>

        <div id="message" class="message"></div>

        <!-- File Conversion Section -->
        <div class="category-header">🔄 파일 변환</div>
        <div class="tools-grid">
            <!-- Image to PDF -->
            <div class="tool-card">
                <div class="tool-title">이미지 → PDF</div>
                <div class="tool-description">JPG, PNG 파일을 하나의 PDF로 변환합니다.</div>

                <div class="file-input-wrapper">
                    <input type="file" id="img-files" class="file-input" multiple accept=".jpg,.jpeg,.png">
                    <label for="img-files" class="file-label">📷 이미지 파일 선택</label>
                    <div id="img-files-list" class="selected-files">선택된 파일 없음</div>
                </div>

                <button onclick="processImageToPdf()" class="process-btn" id="img-to-pdf-btn">
                    📄 PDF로 변환
                </button>

                <div id="img-to-pdf-loading" class="loading">
                    <div class="spinner"></div>
                    <p>변환 중...</p>
                </div>
            </div>

            <!-- PDF to Images -->
            <div class="tool-card">
                <div class="tool-title">PDF → 이미지</div>
                <div class="tool-description">PDF 페이지를 JPG 또는 PNG 이미지로 변환합니다.</div>

                <div class="file-input-wrapper">
                    <input type="file" id="pdf-to-img-file" class="file-input" accept=".pdf">
                    <label for="pdf-to-img-file" class="file-label">📄 PDF 파일 선택</label>
                    <div id="pdf-to-img-file-list" class="selected-files">선택된 파일 없음</div>
                </div>

                <div class="options">
                    <label>출력 형식:</label>
                    <select id="img-format">
                        <option value="JPEG">JPG</option>
                        <option value="PNG">PNG</option>
                    </select>
                </div>

                <div class="options">
                    <label>이미지 품질:</label>
                    <select id="img-quality">
                        <option value="150">보통 (150 DPI)</option>
                        <option value="200" selected>높음 (200 DPI)</option>
                        <option value="300">최고 (300 DPI)</option>
                    </select>
                </div>

                <button onclick="processPdfToImages()" class="process-btn" id="pdf-to-img-btn">
                    🖼️ 이미지로 변환
                </button>

                <div id="pdf-to-img-loading" class="loading">
                    <div class="spinner"></div>
                    <p>변환 중...</p>
                </div>
            </div>
        </div>

        <!-- PDF Management Section -->
        <div class="category-header">📄 PDF 관리</div>
        <div class="tools-grid">
            <!-- PDF Merge -->
            <div class="tool-card">
                <div class="tool-title">PDF 합치기</div>
                <div class="tool-description">여러 PDF 파일을 하나로 합칩니다.</div>

                <div class="file-input-wrapper">
                    <input type="file" id="merge-files" class="file-input" multiple accept=".pdf">
                    <label for="merge-files" class="file-label">📄 PDF 파일 선택 (다중)</label>
                    <div id="merge-files-list" class="selected-files">선택된 파일 없음</div>
                </div>

                <button onclick="processPdfMerge()" class="process-btn" id="merge-btn">
                    🔗 PDF 합치기
                </button>

                <div id="merge-loading" class="loading">
                    <div class="spinner"></div>
                    <p>합치는 중...</p>
                </div>
            </div>

            <!-- PDF Compress -->
            <div class="tool-card">
                <div class="tool-title">PDF 압축</div>
                <div class="tool-description">PDF 파일 크기를 줄여 용량을 절약합니다.</div>

                <div class="file-input-wrapper">
                    <input type="file" id="compress-file" class="file-input" accept=".pdf">
                    <label for="compress-file" class="file-label">📄 PDF 파일 선택</label>
                    <div id="compress-file-list" class="selected-files">선택된 파일 없음</div>
                </div>

                <div class="options">
                    <label>압축 레벨:</label>
                    <select id="compress-level">
                        <option value="medium">중간 압축 (권장)</option>
                        <option value="high">높은 압축</option>
                    </select>
                </div>

                <button onclick="processPdfCompress()" class="process-btn" id="compress-btn">
                    📦 PDF 압축
                </button>

                <div id="compress-loading" class="loading">
                    <div class="spinner"></div>
                    <p>압축 중...</p>
                </div>
            </div>
        </div>

        <!-- PDF Editing Section -->
        <div class="category-header">✂️ PDF 편집</div>
        <div class="tools-grid">
            <!-- PDF Split -->
            <div class="tool-card">
                <div class="tool-title">PDF 분할</div>
                <div class="tool-description">PDF를 여러 개의 작은 파일로 나눕니다.</div>

                <div class="file-input-wrapper">
                    <input type="file" id="split-file" class="file-input" accept=".pdf">
                    <label for="split-file" class="file-label">📄 PDF 파일 선택</label>
                    <div id="split-file-list" class="selected-files">선택된 파일 없음</div>
                </div>

                <div class="options">
                    <label>분할 방식:</label>
                    <select id="split-type" onchange="toggleSplitOptions()">
                        <option value="pages">페이지 단위 분할</option>
                        <option value="range">특정 범위 추출</option>
                    </select>
                </div>

                <div class="options">
                    <label id="split-input-label">페이지 수:</label>
                    <input type="text" id="split-value" placeholder="예: 2 (2페이지씩) 또는 1-5 (1~5페이지)">
                </div>

                <button onclick="processPdfSplit()" class="process-btn" id="split-btn">
                    ✂️ PDF 분할
                </button>

                <div id="split-loading" class="loading">
                    <div class="spinner"></div>
                    <p>분할 중...</p>
                </div>
            </div>

            <!-- PDF Page Extract -->
            <div class="tool-card">
                <div class="tool-title">페이지 추출</div>
                <div class="tool-description">원하는 페이지만 골라서 새 PDF로 만듭니다.</div>

                <div class="file-input-wrapper">
                    <input type="file" id="extract-file" class="file-input" accept=".pdf">
                    <label for="extract-file" class="file-label">📄 PDF 파일 선택</label>
                    <div id="extract-file-list" class="selected-files">선택된 파일 없음</div>
                </div>

                <div class="options">
                    <label>추출할 페이지 (쉼표로 구분):</label>
                    <input type="text" id="extract-pages" placeholder="예: 1,3,5 또는 1-3,7,9-10">
                </div>

                <button onclick="processPdfExtract()" class="process-btn" id="extract-btn">
                    📑 페이지 추출
                </button>

                <div id="extract-loading" class="loading">
                    <div class="spinner"></div>
                    <p>추출 중...</p>
                </div>
            </div>
        </div>
    </div>

    <script>
        // Global variables
        let activeProcessing = false;

        // Utility functions
        function showMessage(text, type) {
            const messageDiv = document.getElementById('message');
            messageDiv.textContent = text;
            messageDiv.className = `message ${type}`;
            messageDiv.style.display = 'block';
            setTimeout(() => {
                messageDiv.style.display = 'none';
            }, 5000);
        }

        function updateFileList(inputId, listId) {
            const input = document.getElementById(inputId);
            const listDiv = document.getElementById(listId);
            const files = input.files;

            if (files.length > 0) {
                let fileNames = `선택된 파일 (${files.length}개):\\n`;
                for (let i = 0; i < files.length; i++) {
                    fileNames += `${i + 1}. ${files[i].name}\\n`;
                }
                listDiv.innerHTML = fileNames.replace(/\\n/g, '<br>');
            } else {
                listDiv.innerHTML = '선택된 파일 없음';
            }
        }

        function setLoading(loadingId, btnId, isLoading) {
            document.getElementById(loadingId).style.display = isLoading ? 'block' : 'none';
            document.getElementById(btnId).disabled = isLoading;
            activeProcessing = isLoading;
        }

        function downloadFile(blob, filename) {
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
        }

        // File input event listeners
        document.getElementById('img-files').addEventListener('change', () => updateFileList('img-files', 'img-files-list'));
        document.getElementById('pdf-to-img-file').addEventListener('change', () => updateFileList('pdf-to-img-file', 'pdf-to-img-file-list'));
        document.getElementById('merge-files').addEventListener('change', () => updateFileList('merge-files', 'merge-files-list'));
        document.getElementById('compress-file').addEventListener('change', () => updateFileList('compress-file', 'compress-file-list'));
        document.getElementById('split-file').addEventListener('change', () => updateFileList('split-file', 'split-file-list'));
        document.getElementById('extract-file').addEventListener('change', () => updateFileList('extract-file', 'extract-file-list'));

        // Split options toggle
        function toggleSplitOptions() {
            const splitType = document.getElementById('split-type').value;
            const label = document.getElementById('split-input-label');
            const input = document.getElementById('split-value');

            if (splitType === 'pages') {
                label.textContent = '페이지 수:';
                input.placeholder = '예: 2 (2페이지씩 분할)';
            } else {
                label.textContent = '페이지 범위:';
                input.placeholder = '예: 1-5 (1~5페이지 추출)';
            }
        }

        // Processing functions
        async function processImageToPdf() {
            if (activeProcessing) return;

            const files = document.getElementById('img-files').files;
            if (files.length === 0) {
                showMessage('이미지 파일을 선택해주세요.', 'error');
                return;
            }

            setLoading('img-to-pdf-loading', 'img-to-pdf-btn', true);

            const formData = new FormData();
            for (let file of files) {
                formData.append('files', file);
            }

            try {
                const response = await fetch('/image-to-pdf', {
                    method: 'POST',
                    body: formData
                });

                if (response.ok) {
                    const blob = await response.blob();
                    downloadFile(blob, `images_to_pdf_${new Date().toISOString().slice(0,19).replace(/:/g,'-')}.pdf`);
                    showMessage('이미지가 성공적으로 PDF로 변환되었습니다!', 'success');
                    document.getElementById('img-files').value = '';
                    updateFileList('img-files', 'img-files-list');
                } else {
                    throw new Error('변환 실패');
                }
            } catch (error) {
                showMessage('이미지 변환 중 오류가 발생했습니다.', 'error');
            }

            setLoading('img-to-pdf-loading', 'img-to-pdf-btn', false);
        }

        async function processPdfToImages() {
            if (activeProcessing) return;

            const file = document.getElementById('pdf-to-img-file').files[0];
            const format = document.getElementById('img-format').value;
            const quality = document.getElementById('img-quality').value;

            if (!file) {
                showMessage('PDF 파일을 선택해주세요.', 'error');
                return;
            }

            setLoading('pdf-to-img-loading', 'pdf-to-img-btn', true);

            const formData = new FormData();
            formData.append('file', file);
            formData.append('format', format);
            formData.append('dpi', quality);

            try {
                const response = await fetch('/pdf-to-images', {
                    method: 'POST',
                    body: formData
                });

                if (response.ok) {
                    const blob = await response.blob();
                    downloadFile(blob, `pdf_to_images_${file.name.replace('.pdf', '')}.zip`);
                    showMessage('PDF가 성공적으로 이미지로 변환되었습니다!', 'success');
                    document.getElementById('pdf-to-img-file').value = '';
                    updateFileList('pdf-to-img-file', 'pdf-to-img-file-list');
                } else {
                    throw new Error('변환 실패');
                }
            } catch (error) {
                showMessage('PDF 변환 중 오류가 발생했습니다.', 'error');
            }

            setLoading('pdf-to-img-loading', 'pdf-to-img-btn', false);
        }

        async function processPdfMerge() {
            if (activeProcessing) return;

            const files = document.getElementById('merge-files').files;
            if (files.length < 2) {
                showMessage('최소 2개의 PDF 파일을 선택해주세요.', 'error');
                return;
            }

            setLoading('merge-loading', 'merge-btn', true);

            const formData = new FormData();
            for (let file of files) {
                formData.append('files', file);
            }

            try {
                const response = await fetch('/merge-pdf', {
                    method: 'POST',
                    body: formData
                });

                if (response.ok) {
                    const blob = await response.blob();
                    downloadFile(blob, `merged_${new Date().toISOString().slice(0,19).replace(/:/g,'-')}.pdf`);
                    showMessage('PDF 파일이 성공적으로 합쳐졌습니다!', 'success');
                    document.getElementById('merge-files').value = '';
                    updateFileList('merge-files', 'merge-files-list');
                } else {
                    throw new Error('합치기 실패');
                }
            } catch (error) {
                showMessage('PDF 합치기 중 오류가 발생했습니다.', 'error');
            }

            setLoading('merge-loading', 'merge-btn', false);
        }

        async function processPdfCompress() {
            if (activeProcessing) return;

            const file = document.getElementById('compress-file').files[0];
            if (!file) {
                showMessage('압축할 PDF 파일을 선택해주세요.', 'error');
                return;
            }

            setLoading('compress-loading', 'compress-btn', true);

            const formData = new FormData();
            formData.append('file', file);
            formData.append('level', document.getElementById('compress-level').value);

            try {
                const response = await fetch('/compress-pdf', {
                    method: 'POST',
                    body: formData
                });

                if (response.ok) {
                    const blob = await response.blob();
                    downloadFile(blob, `compressed_${file.name}`);
                    showMessage('PDF 파일이 성공적으로 압축되었습니다!', 'success');
                    document.getElementById('compress-file').value = '';
                    updateFileList('compress-file', 'compress-file-list');
                } else {
                    throw new Error('압축 실패');
                }
            } catch (error) {
                showMessage('PDF 압축 중 오류가 발생했습니다.', 'error');
            }

            setLoading('compress-loading', 'compress-btn', false);
        }

        async function processPdfSplit() {
            if (activeProcessing) return;

            const file = document.getElementById('split-file').files[0];
            const splitType = document.getElementById('split-type').value;
            const splitValue = document.getElementById('split-value').value;

            if (!file) {
                showMessage('분할할 PDF 파일을 선택해주세요.', 'error');
                return;
            }

            if (!splitValue) {
                showMessage('분할 값을 입력해주세요.', 'error');
                return;
            }

            setLoading('split-loading', 'split-btn', true);

            const formData = new FormData();
            formData.append('file', file);
            formData.append('type', splitType);
            formData.append('value', splitValue);

            try {
                const response = await fetch('/split-pdf', {
                    method: 'POST',
                    body: formData
                });

                if (response.ok) {
                    const blob = await response.blob();
                    downloadFile(blob, `split_${file.name.replace('.pdf', '')}.zip`);
                    showMessage('PDF 파일이 성공적으로 분할되었습니다!', 'success');
                    document.getElementById('split-file').value = '';
                    document.getElementById('split-value').value = '';
                    updateFileList('split-file', 'split-file-list');
                } else {
                    throw new Error('분할 실패');
                }
            } catch (error) {
                showMessage('PDF 분할 중 오류가 발생했습니다.', 'error');
            }

            setLoading('split-loading', 'split-btn', false);
        }

        async function processPdfExtract() {
            if (activeProcessing) return;

            const file = document.getElementById('extract-file').files[0];
            const pages = document.getElementById('extract-pages').value;

            if (!file) {
                showMessage('PDF 파일을 선택해주세요.', 'error');
                return;
            }

            if (!pages) {
                showMessage('추출할 페이지를 입력해주세요.', 'error');
                return;
            }

            setLoading('extract-loading', 'extract-btn', true);

            const formData = new FormData();
            formData.append('file', file);
            formData.append('pages', pages);

            try {
                const response = await fetch('/extract-pages', {
                    method: 'POST',
                    body: formData
                });

                if (response.ok) {
                    const blob = await response.blob();
                    downloadFile(blob, `extracted_${file.name}`);
                    showMessage('페이지가 성공적으로 추출되었습니다!', 'success');
                    document.getElementById('extract-file').value = '';
                    document.getElementById('extract-pages').value = '';
                    updateFileList('extract-file', 'extract-file-list');
                } else {
                    throw new Error('추출 실패');
                }
            } catch (error) {
                showMessage('페이지 추출 중 오류가 발생했습니다.', 'error');
            }

            setLoading('extract-loading', 'extract-btn', false);
        }
    </script>
</body>
</html>
"""

# === Flask Routes ===

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/image-to-pdf', methods=['POST'])
def image_to_pdf_route():
    try:
        if 'files' not in request.files:
            return "No files selected", 400

        files = request.files.getlist('files')
        if not files or all(file.filename == '' for file in files):
            return "No files selected", 400

        uploaded_paths = []
        for file in files:
            if file and allowed_image_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = str(int(time.time() * 1000))
                unique_filename = f"{timestamp}_{filename}"
                file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
                file.save(file_path)
                uploaded_paths.append(file_path)

        if not uploaded_paths:
            return "No valid image files", 400

        pdf_data = images_to_pdf(uploaded_paths)
        cleanup_files(uploaded_paths)

        if pdf_data:
            pdf_buffer = io.BytesIO(pdf_data)
            pdf_filename = f"images_to_pdf_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            return send_file(pdf_buffer, as_attachment=True, download_name=pdf_filename, mimetype='application/pdf')
        else:
            return "Conversion failed", 500

    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route('/pdf-to-images', methods=['POST'])
def pdf_to_images_route():
    try:
        if 'file' not in request.files:
            return "No file selected", 400

        file = request.files['file']
        image_format = request.form.get('format', 'JPEG')
        dpi = int(request.form.get('dpi', 200))

        if not file or not allowed_pdf_file(file.filename):
            return "Invalid PDF file", 400

        filename = secure_filename(file.filename)
        timestamp = str(int(time.time() * 1000))
        unique_filename = f"{timestamp}_{filename}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        file.save(file_path)

        images_data = pdf_to_images(file_path, image_format, dpi)
        cleanup_files([file_path])

        if images_data:
            # Create ZIP file with all images
            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for img_name, img_data in images_data:
                    zip_file.writestr(img_name, img_data)

            zip_buffer.seek(0)
            zip_filename = f"pdf_to_images_{filename.replace('.pdf', '')}.zip"
            return send_file(zip_buffer, as_attachment=True, download_name=zip_filename, mimetype='application/zip')
        else:
            return "Conversion failed", 500

    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route('/merge-pdf', methods=['POST'])
def merge_pdf_route():
    try:
        if 'files' not in request.files:
            return "No files selected", 400

        files = request.files.getlist('files')
        if len(files) < 2:
            return "Need at least 2 PDF files", 400

        uploaded_paths = []
        for file in files:
            if file and allowed_pdf_file(file.filename):
                filename = secure_filename(file.filename)
                timestamp = str(int(time.time() * 1000))
                unique_filename = f"{timestamp}_{filename}"
                file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
                file.save(file_path)
                uploaded_paths.append(file_path)

        if len(uploaded_paths) < 2:
            cleanup_files(uploaded_paths)
            return "Need at least 2 valid PDF files", 400

        merged_data = merge_pdfs(uploaded_paths)
        cleanup_files(uploaded_paths)

        if merged_data:
            pdf_buffer = io.BytesIO(merged_data)
            pdf_filename = f"merged_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            return send_file(pdf_buffer, as_attachment=True, download_name=pdf_filename, mimetype='application/pdf')
        else:
            return "Merge failed", 500

    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route('/compress-pdf', methods=['POST'])
def compress_pdf_route():
    try:
        if 'file' not in request.files:
            return "No file selected", 400

        file = request.files['file']
        level = request.form.get('level', 'medium')

        if not file or not allowed_pdf_file(file.filename):
            return "Invalid PDF file", 400

        filename = secure_filename(file.filename)
        timestamp = str(int(time.time() * 1000))
        unique_filename = f"{timestamp}_{filename}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        file.save(file_path)

        compressed_data = compress_pdf(file_path, level)
        cleanup_files([file_path])

        if compressed_data:
            pdf_buffer = io.BytesIO(compressed_data)
            pdf_filename = f"compressed_{filename}"
            return send_file(pdf_buffer, as_attachment=True, download_name=pdf_filename, mimetype='application/pdf')
        else:
            return "Compression failed", 500

    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route('/split-pdf', methods=['POST'])
def split_pdf_route():
    try:
        if 'file' not in request.files:
            return "No file selected", 400

        file = request.files['file']
        split_type = request.form.get('type', 'pages')
        split_value = request.form.get('value', '1')

        if not file or not allowed_pdf_file(file.filename):
            return "Invalid PDF file", 400

        filename = secure_filename(file.filename)
        timestamp = str(int(time.time() * 1000))
        unique_filename = f"{timestamp}_{filename}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        file.save(file_path)

        pdf_parts = split_pdf(file_path, split_type, split_value)
        cleanup_files([file_path])

        if pdf_parts:
            # Create ZIP file with all PDF parts
            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                for i, pdf_data in enumerate(pdf_parts, 1):
                    zip_file.writestr(f"part_{i}.pdf", pdf_data)

            zip_buffer.seek(0)
            zip_filename = f"split_{filename.replace('.pdf', '')}.zip"
            return send_file(zip_buffer, as_attachment=True, download_name=zip_filename, mimetype='application/zip')
        else:
            return "Split failed", 500

    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route('/extract-pages', methods=['POST'])
def extract_pages_route():
    try:
        if 'file' not in request.files:
            return "No file selected", 400

        file = request.files['file']
        pages_str = request.form.get('pages', '')

        if not file or not allowed_pdf_file(file.filename):
            return "Invalid PDF file", 400

        # Parse page numbers
        page_numbers = []
        for part in pages_str.split(','):
            part = part.strip()
            if '-' in part:
                start, end = map(int, part.split('-'))
                page_numbers.extend(range(start, end + 1))
            else:
                page_numbers.append(int(part))

        if not page_numbers:
            return "No valid page numbers", 400

        filename = secure_filename(file.filename)
        timestamp = str(int(time.time() * 1000))
        unique_filename = f"{timestamp}_{filename}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        file.save(file_path)

        extracted_data = extract_pdf_pages(file_path, page_numbers)
        cleanup_files([file_path])

        if extracted_data:
            pdf_buffer = io.BytesIO(extracted_data)
            pdf_filename = f"extracted_{filename}"
            return send_file(pdf_buffer, as_attachment=True, download_name=pdf_filename, mimetype='application/pdf')
        else:
            return "Extraction failed", 500

    except Exception as e:
        return f"Error: {str(e)}", 500

@app.errorhandler(413)
def too_large(e):
    return "File too large (max 100MB)", 413

if __name__ == '__main__':
    print("=" * 60)
    print("PDF Toolkit - All-in-One PDF Processor")
    print("=" * 60)
    print("Available Features:")
    print("   * Image to PDF Conversion (JPG/PNG -> PDF)")
    print("   * PDF to Image Conversion (PDF -> JPG/PNG)")
    print("   * PDF Merge (Multiple PDFs -> Single PDF)")
    print("   * PDF Compression (Reduce file size)")
    print("   * PDF Splitting (Single PDF -> Multiple PDFs)")
    print("   * PDF Page Extraction (Extract specific pages)")
    print("=" * 60)
    print("Server starting on http://127.0.0.1:8080")
    print("Press Ctrl+C to stop")
    print("=" * 60)

    app.run(debug=True, host='127.0.0.1', port=8080)